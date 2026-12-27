"""
Telegram Live Voice Concierge & Real-Time Voice Translator Test Suite.
Covers send_voice simulation, TTS sanitization & offline OGG fallback, /translate +
bidirectional tr_swap flow, /translate off, /voice on|off, /phrasebook + voice_play:,
HTML injection escaping, and incoming voice note size guard. Runs 100% offline.
"""
import asyncio

import pytest

from app.bot import live_translator_handler, media_handler, subscriber_store, telegram_bot_service
from app.bot.subscriber_store import HELP_TEXT_HE
from app.bot.voice_tts_engine import MAX_SPEECH_CHARS, MAX_VOICE_BYTES, sanitize_for_speech, synthesize_speech_ogg
from app.core.config import settings
from app.db.database import get_db_session
from app.db.models import TelegramSubscriberModel


@pytest.fixture(autouse=True)
def isolated_voice_tests(monkeypatch):
    monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", "")
    monkeypatch.setattr(settings, "TELEGRAM_WEBHOOK_SECRET", "")
    tg = telegram_bot_service.client
    tg._token_override = None
    tg.simulated_messages.clear()
    tg.simulated_callbacks.clear()
    tg.simulated_actions.clear()
    tg.simulated_voices.clear()
    subscriber_store._VOICE_PREFS.clear()
    with get_db_session() as db:
        db.query(TelegramSubscriberModel).delete()
        db.commit()
    yield


def test_send_voice_simulation_and_size_guard():
    tg = telegram_bot_service.client
    tts = synthesize_speech_ogg("<b>שלום</b> עולם! ✈️ https://example.com " + ("מילה " * 120), "he-IL")
    assert tts["audio_bytes"].startswith(b"OggS")
    assert tts["fallback_used"] is True
    assert tts["mime_type"] == "audio/ogg"
    assert 1 <= tts["duration_sec"] <= 60
    assert len(tts["audio_bytes"]) <= MAX_VOICE_BYTES

    cleaned = sanitize_for_speech("<b>בדיקה</b> *חשובה* [קישור](https://a.com) 🌍 " + ("א" * 500))
    assert "<" not in cleaned and "*" not in cleaned and "https://" not in cleaned and "🌍" not in cleaned
    assert len(cleaned) <= MAX_SPEECH_CHARS

    res = asyncio.run(tg.send_voice("7001", tts["audio_bytes"], caption="בדיקה קולית", duration=tts["duration_sec"]))
    assert res["ok"] is True and res["mode"] == "simulated"
    assert len(tg.simulated_voices) == 1
    assert tg.simulated_voices[0]["size_bytes"] == len(tts["audio_bytes"])

    too_big = asyncio.run(tg.send_voice("7001", b"x" * (MAX_VOICE_BYTES + 1)))
    assert too_big["ok"] is False


def test_translate_bidirectional_voice_flow_and_html_escaping(monkeypatch):
    tg = telegram_bot_service.client
    chat_id = "7002"

    # Activate Japanese translator mode
    on_res = asyncio.run(telegram_bot_service.handle_update({"message": {"chat": {"id": chat_id}, "text": "/translate יפנית"}}))
    assert on_res["status"] == "ok" and on_res["action"] == "translate_on"
    assert on_res["source_lang"] == "he" and on_res["target_lang"] == "ja"

    # Send voice note with HTML chars to verify escaping in caption
    monkeypatch.setattr(media_handler, "_transcribe_audio_sync", lambda _b, _m: "יש בזה <אגוזים>? אני אלרגי")
    tr_res = asyncio.run(telegram_bot_service.handle_update({
        "message": {"chat": {"id": chat_id}, "voice": {"file_id": "v_ja_1", "mime_type": "audio/ogg"}}
    }))
    assert tr_res["status"] == "ok" and tr_res["action"] == "translator_voice"
    assert tr_res["target_bcp47"] == "ja-JP"
    assert any(a.get("action") == "record_voice" for a in tg.simulated_actions)
    assert len(tg.simulated_voices) == 1
    cap = tg.simulated_voices[-1]["caption"]
    assert "&lt;אגוזים&gt;" in cap and "<אגוזים>" not in cap
    assert "ナッツ" in cap and "קריאה בעברית" in cap

    buttons = [b["callback_data"] for row in tg.simulated_voices[-1]["reply_markup"]["inline_keyboard"] for b in row]
    assert "tr_swap:ja:he" in buttons and "tr_off" in buttons

    # Tap 1-tap swap (ja -> he) and simulate waiter replying in Japanese
    swap_res = asyncio.run(telegram_bot_service.handle_update({
        "callback_query": {"id": "cb_swap_1", "from": {"id": int(chat_id)}, "message": {"chat": {"id": chat_id}}, "data": "tr_swap:ja:he"}
    }))
    assert swap_res["status"] == "ok" and swap_res["source_lang"] == "ja" and swap_res["target_lang"] == "he"

    monkeypatch.setattr(media_handler, "_transcribe_audio_sync", lambda _b, _m: "ナッツは入っていません")
    back_res = asyncio.run(telegram_bot_service.handle_update({
        "message": {"chat": {"id": chat_id}, "voice": {"file_id": "v_ja_2", "mime_type": "audio/ogg"}}
    }))
    assert back_res["target_bcp47"] == "he-IL" and "אגוזים" in back_res["translated_text"]

    # Exit translator mode via /translate off
    off_res = asyncio.run(telegram_bot_service.handle_update({"message": {"chat": {"id": chat_id}, "text": "/translate off"}}))
    assert off_res["status"] == "ok" and off_res["action"] == "translate_off"
    assert subscriber_store.get_voice_prefs(chat_id)["translator_target_lang"] is None

    # Test /tr inline shortcut + tr_off callback
    inline_res = asyncio.run(telegram_bot_service.handle_update({"message": {"chat": {"id": chat_id}, "text": "/tr it יש כשר?"}}))
    assert inline_res["action"] == "translator_voice" and inline_res["target_bcp47"] == "it-IT"
    tr_off_cb = asyncio.run(telegram_bot_service.handle_update({
        "callback_query": {"id": "cb_off_1", "from": {"id": int(chat_id)}, "message": {"chat": {"id": chat_id}}, "data": "tr_off"}
    }))
    assert tr_off_cb["action"] == "tr_off"
    assert subscriber_store.get_voice_prefs(chat_id)["translator_target_lang"] is None

    # Auto-detect foreign script pasted directly after /tr (no target lang prefix)
    auto_ja = asyncio.run(telegram_bot_service.handle_update({
        "message": {"chat": {"id": chat_id}, "text": "/tr ナッツは入っていますか？アレルギーがあります。"}
    }))
    assert auto_ja["action"] == "translator_voice" and auto_ja["source_lang"] == "ja" and auto_ja["target_lang"] == "he"
    assert "אגוזים" in auto_ja["translated_text"]


def test_voice_mode_toggle_concierge_reply_and_size_cap():
    tg = telegram_bot_service.client
    chat_id = "7003"

    # Default concierge voice note sends spoken Hebrew sendVoice summary
    res_default = asyncio.run(telegram_bot_service.handle_update({
        "message": {"chat": {"id": chat_id}, "voice": {"file_id": "v_conc_1", "mime_type": "audio/ogg"}}
    }))
    assert res_default["action"] == "voice_transcript" and res_default["voice_reply_sent"] is True
    assert len(tg.simulated_voices) == 1

    # Turn off /voice -> no sendVoice on voice note
    assert asyncio.run(telegram_bot_service.handle_update({"message": {"chat": {"id": chat_id}, "text": "/voice off"}}))["voice_reply_enabled"] is False
    res_off = asyncio.run(telegram_bot_service.handle_update({
        "message": {"chat": {"id": chat_id}, "voice": {"file_id": "v_conc_2", "mime_type": "audio/ogg"}}
    }))
    assert res_off["voice_reply_sent"] is False and len(tg.simulated_voices) == 1

    # Turn on /voice -> text query also receives spoken sendVoice reply
    assert asyncio.run(telegram_bot_service.handle_update({"message": {"chat": {"id": chat_id}, "text": "/voice on"}}))["voice_reply_enabled"] is True
    asyncio.run(telegram_bot_service.handle_update({"message": {"chat": {"id": chat_id}, "text": "/deals"}}))
    assert len(tg.simulated_voices) == 2

    # Oversized incoming voice (> 5 MB) rejected
    big_res = asyncio.run(telegram_bot_service.handle_update({
        "message": {"chat": {"id": chat_id}, "voice": {"file_id": "v_big", "file_size": 6 * 1024 * 1024}}
    }))
    assert big_res["status"] == "rejected" and big_res["action"] == "voice_too_large"


def test_phrasebook_and_voice_play_callback_plus_help_text():
    tg = telegram_bot_service.client
    chat_id = "7004"

    pb_res = asyncio.run(telegram_bot_service.handle_update({"message": {"chat": {"id": chat_id}, "text": "/phrasebook טוקיו allergy"}}))
    assert pb_res["status"] == "ok" and pb_res["lang"] == "ja" and pb_res["category"] == "allergy"
    assert pb_res["count"] >= 1

    btn_data = tg.simulated_messages[-1]["reply_markup"]["inline_keyboard"][0][0]["callback_data"]
    assert btn_data.startswith("voice_play:ja:allergy:") and len(btn_data.encode("utf-8")) <= 64

    play_res = asyncio.run(telegram_bot_service.handle_update({
        "callback_query": {"id": "cb_play_1", "from": {"id": int(chat_id)}, "message": {"chat": {"id": chat_id}}, "data": btn_data}
    }))
    assert play_res["status"] == "ok" and play_res["action"] == "voice_play"
    assert len(tg.simulated_voices) == 1
    assert "ナッツ" in tg.simulated_voices[-1]["caption"]
    assert any(c.get("callback_query_id") == "cb_play_1" for c in tg.simulated_callbacks)

    # Confirm all 10 languages resolve properly and have native phrasebooks for all 6 categories
    expected_langs = ("he", "en", "ja", "it", "fr", "es", "el", "th", "de", "ar")
    for code in expected_langs:
        assert live_translator_handler.resolve_language(code) == code
        for cat in ("allergy", "kosher", "taxi", "hotel", "medical", "emergency"):
            entries = live_translator_handler._get_phrasebook_entries(code, cat)
            assert entries and entries[0][0] and entries[0][1] and entries[0][2]
            if code != "en":
                assert "Does this contain nuts" not in entries[0][0]

    # Destination / country / native aliases and single-word /tr auto-detect
    assert live_translator_handler.resolve_language("tokyo") == "ja"
    assert live_translator_handler.resolve_language("rome") == "it"
    assert live_translator_handler.resolve_language("paris") == "fr"
    assert live_translator_handler.resolve_language("barcelona") == "es"
    assert live_translator_handler.resolve_language("athens") == "el"
    assert live_translator_handler.resolve_language("bangkok") == "th"
    assert live_translator_handler.resolve_language("berlin") == "de"
    assert live_translator_handler.resolve_language("dubai") == "ar"
    assert live_translator_handler.resolve_language("日本語") == "ja"
    assert live_translator_handler.resolve_language("Español") == "es"

    # Negative Japanese reply must NOT flip into an allergy question
    neg_ja = live_translator_handler._offline_translate("ナッツは入っていません", "ja", "he")
    assert "אין" in neg_ja["translated_text"] and "?" not in neg_ja["translated_text"]

    # Unknown offline sentence must NOT fabricate nut-free text
    unk_it = live_translator_handler._offline_translate("Il conto, per favore", "it", "he")
    assert "אגוזים" not in unk_it["translated_text"]

    # Single-word /tr should auto-detect instead of rejecting as invalid language
    single_en = asyncio.run(telegram_bot_service.handle_update({"message": {"chat": {"id": chat_id}, "text": "/tr hello"}}))
    assert single_en["action"] == "translator_voice" and single_en["source_lang"] == "en" and single_en["target_lang"] == "he"

    # Invalid /phrasebook language/category should warn explicitly instead of silently defaulting
    bad_lang = asyncio.run(telegram_bot_service.handle_update({"message": {"chat": {"id": chat_id}, "text": "/phrasebook klingon allergy"}}))
    assert bad_lang["status"] == "invalid_lang"
    bad_cat = asyncio.run(telegram_bot_service.handle_update({"message": {"chat": {"id": chat_id}, "text": "/phrasebook es unknowncat"}}))
    assert bad_cat["status"] == "invalid_category"

    for token in ("/translate", "/voice", "/phrasebook"):
        assert token in HELP_TEXT_HE
