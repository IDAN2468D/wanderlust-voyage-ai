"""Live Voice Translator & Spoken Travel Phrasebook Handler (Agent #37 -> Telegram)."""
import asyncio
import html
import importlib
import json
import logging
import os
import re
from typing import Any, Dict, List, Optional, Tuple

from app.bot.subscriber_store import get_voice_prefs, set_translator_session, set_voice_reply_enabled
from app.bot.translator_phrasebook import (
    CAT_ALIASES,
    COMMON_REVERSE_REPLIES,
    KW_TO_CAT,
    PHRASEBOOK,
    SUPPORTED_LANGUAGES,
    VALID_CATEGORIES,
)
from app.bot.voice_tts_engine import synthesize_speech_ogg
from app.core.config import settings

logger = logging.getLogger("live_translator_handler")

_LANG_FULL_NAMES = {
    "he": "Hebrew", "en": "English", "ja": "Japanese", "it": "Italian", "fr": "French",
    "es": "Spanish", "el": "Greek", "th": "Thai", "de": "German", "ar": "Arabic",
}
_STRIP_PUNCT_RE = re.compile(r"^[\s,.;:!?\"'()\[\]{}¿¡。？！、]+|[\s,.;:!?\"'()\[\]{}¿¡。？！、]+$")
_HE_PREFIXES = ("ב", "ל", "מ", "ה", "ו")


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=False)


def resolve_language(token: str) -> Optional[str]:
    """Resolve Hebrew name, destination/country alias, native name, or ISO/BCP-47 code."""
    low = _STRIP_PUNCT_RE.sub("", (token or "").strip().lower())
    if not low:
        return None
    for code, (_, _, _, aliases) in SUPPORTED_LANGUAGES.items():
        if low == code or low in aliases:
            return code
    if len(low) >= 4 and low[0] in _HE_PREFIXES:
        stripped = low[1:]
        for code, (_, _, _, aliases) in SUPPORTED_LANGUAGES.items():
            if stripped in aliases:
                return code
    return next(
        (c for c, (_, _, _, al) in SUPPORTED_LANGUAGES.items() if any(len(a) >= 4 and a in low for a in al)),
        None,
    )


def _translator_keyboard(src: str, tgt: str) -> Dict[str, Any]:
    s_lbl, t_lbl = SUPPORTED_LANGUAGES[src][1], SUPPORTED_LANGUAGES[tgt][1]
    return {"inline_keyboard": [[{"text": f"🔄 החלף כיוון ({t_lbl} ← {s_lbl})", "callback_data": f"tr_swap:{tgt}:{src}"}], [{"text": "⏹️ סיים תרגום", "callback_data": "tr_off"}]]}


def _detect_script_lang(text: str) -> Optional[str]:
    if not text:
        return None
    for code, (lo, hi) in (("ja", ("\u3040", "\u30ff")), ("ja", ("\u4e00", "\u9fff")), ("th", ("\u0e00", "\u0e7f")), ("el", ("\u0370", "\u03ff")), ("ar", ("\u0600", "\u06ff")), ("he", ("\u0590", "\u05ff"))):
        if any(lo <= ch <= hi for ch in text):
            return code
    low = text.lower()
    if any(ch in low for ch in ("ñ", "¿", "¡")):
        return "es"
    if any(ch in low for ch in ("ß", "ä", "ö", "ü")):
        return "de"
    if any(ch in low for ch in ("ç", "œ", "à", "è", "ê", "ë", "î", "ï", "ô", "ù", "û")):
        return "fr"
    return None


def _offline_translate(text: str, src: str, tgt: str) -> Dict[str, str]:
    bcp47, cleaned = SUPPORTED_LANGUAGES[tgt][0], (text or "").strip()
    low = cleaned.lower()
    if src == tgt:
        return {"translated_text": cleaned, "hebrew_phonetic": cleaned[:80], "cultural_note_he": "", "target_bcp47": bcp47}
    if tgt == "he":
        exact = sorted(
            [(lt, he_t) for pd in PHRASEBOOK.values() for items in pd.values() for lt, he_t, _ in items]
            + list(COMMON_REVERSE_REPLIES),
            key=lambda pair: len(pair[0]),
            reverse=True,
        )
        for foreign, he_t in exact:
            if foreign.lower() in low or (len(cleaned) >= 6 and cleaned.lower() in foreign.lower()):
                return {"translated_text": he_t, "hebrew_phonetic": he_t, "cultural_note_he": "תרגום מקומי מהיר (מצב אופליין).", "target_bcp47": bcp47}
        return {"translated_text": cleaned, "hebrew_phonetic": "", "cultural_note_he": "תרגום חופשי אינו זמין כרגע במצב אופליין — נדרש חיבור Gemini פעיל.", "target_bcp47": bcp47}
    cat = next((c for kw, c in KW_TO_CAT if kw in low), None)
    if cat:
        local_txt, _, phon = PHRASEBOOK[tgt][cat][0]
        return {"translated_text": local_txt, "hebrew_phonetic": phon, "cultural_note_he": "נוסח מנומס המותאם לנוסע הישראלי.", "target_bcp47": bcp47}
    return {"translated_text": cleaned, "hebrew_phonetic": "", "cultural_note_he": f"תרגום חופשי ל{SUPPORTED_LANGUAGES[tgt][1]} אינו זמין כרגע במצב אופליין — נדרש חיבור Gemini פעיל.", "target_bcp47": bcp47}


def _extract_json_dict(raw: str) -> Optional[Dict[str, Any]]:
    match = re.search(r"\{.*\}", (raw or "").strip(), re.S)
    if not match:
        return None
    try:
        parsed = json.loads(match.group(0))
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        return None


def translate_travel_utterance(text: str, source_lang: str = "he", target_lang: str = "en") -> Dict[str, str]:
    """Translate utterance via Gemini structured JSON with multi-model fallback and safe offline mode."""
    src = source_lang if source_lang in SUPPORTED_LANGUAGES else "he"
    tgt = target_lang if target_lang in SUPPORTED_LANGUAGES else "en"
    bcp47 = SUPPORTED_LANGUAGES[tgt][0]
    cleaned = (text or "").strip()
    if src == tgt or not cleaned:
        return {"translated_text": cleaned, "hebrew_phonetic": cleaned[:80], "cultural_note_he": "", "target_bcp47": bcp47}
    api_key = (getattr(settings, "GEMINI_API_KEY", "") or os.getenv("GEMINI_API_KEY", "") or os.getenv("GOOGLE_API_KEY", "")).strip()
    if not api_key or (os.getenv("PYTEST_CURRENT_TEST") and not os.getenv("ALLOW_PYTEST_GEMINI_TRANSLATE")):
        return _offline_translate(cleaned, src, tgt)
    src_name, tgt_name = _LANG_FULL_NAMES[src], _LANG_FULL_NAMES[tgt]
    if tgt == "he":
        prompt = (
            f"You are an expert travel interpreter. Translate the JSON input from {src_name} ({src}) to natural Israeli Hebrew (he).\n"
            "Return strict JSON ONLY with keys: translated_text, hebrew_phonetic, cultural_note_he.\n"
            "- translated_text: natural, accurate Hebrew translation of the input.\n"
            "- hebrew_phonetic: the same Hebrew translation written with clean, accurate nikud (empty string if unnecessary).\n"
            "- cultural_note_he: short helpful tip in Hebrew (empty string if unnecessary).\n"
            "Do not use unescaped double quotes inside JSON string values.\n"
            f"Input: {json.dumps(cleaned, ensure_ascii=False)}"
        )
    else:
        prompt = (
            f"You are an expert travel interpreter and phoneticist. Translate the JSON input from {src_name} ({src}) to {tgt_name} ({tgt}).\n"
            "Return strict JSON ONLY with keys: translated_text, hebrew_phonetic, cultural_note_he.\n"
            f"- translated_text: natural, polite translation in {tgt_name}.\n"
            "- hebrew_phonetic: syllable-by-syllable PHONETIC transliteration of the SOUNDS of translated_text in Hebrew letters so an Israeli can read it aloud.\n"
            "  CRITICAL: NEVER translate the meaning into Hebrew inside hebrew_phonetic! Write how the foreign sentence SOUNDS.\n"
            "  Use clean apostrophe (') instead of double quotes for sounds like צ'/ג'/ז' and do not include unescaped quotes.\n"
            "  Examples:\n"
            "  * English: Where is the exit? -> וֶור אִיז דה אֶקְזִיט?\n"
            "  * Japanese: ありがとうございます -> אָרִיגָאטוֹ גוֹזָאִימָאסוּ\n"
            "  * Thai: ขอบคุณครับ -> קוֹפּ קוּן קְרָאפּ\n"
            "  * German: Wo ist der Bahnhof? -> וּוֹ אִיסט דֶר בָּאהְנהוֹף?\n"
            "- cultural_note_he: short helpful cultural tip in Hebrew (empty string if unnecessary).\n"
            f"Input: {json.dumps(cleaned, ensure_ascii=False)}"
        )
    models = list(dict.fromkeys([
        m for m in (
            getattr(settings, "GEMINI_REASONING_MODEL", ""),
            getattr(settings, "GEMINI_MODEL", ""),
            "gemini-2.5-flash",
            "gemini-2.0-flash",
        ) if m
    ]))
    try:
        from google import genai
        from google.genai import types
        gclient = genai.Client(api_key=api_key)
        cfg = types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema={
                "type": "OBJECT",
                "properties": {
                    "translated_text": {"type": "STRING"},
                    "hebrew_phonetic": {"type": "STRING"},
                    "cultural_note_he": {"type": "STRING"},
                },
                "required": ["translated_text", "hebrew_phonetic", "cultural_note_he"],
            },
            temperature=0.1,
        )
        for model in models:
            for use_cfg in (True, False):
                try:
                    kw = {"config": cfg} if use_cfg else {}
                    resp = gclient.models.generate_content(model=model, contents=prompt, **kw)
                    data = _extract_json_dict(getattr(resp, "text", None) or "")
                    if data and data.get("translated_text"):
                        return {
                            "translated_text": str(data["translated_text"]).strip(),
                            "hebrew_phonetic": str(data.get("hebrew_phonetic") or "").strip(),
                            "cultural_note_he": str(data.get("cultural_note_he") or "").strip(),
                            "target_bcp47": bcp47,
                        }
                except Exception as exc:
                    logger.warning("Gemini translation failed on %s (cfg=%s): %s", model, use_cfg, exc)
    except Exception as exc:
        logger.warning("Gemini translation init failed, using offline fallback: %s", exc)
    return _offline_translate(cleaned, src, tgt)


def _get_phrasebook_entries(lang_code: str, category: str) -> List[Tuple[str, str, str]]:
    """Bridge Agent #37 (`app.tools.voice_concierge_tools`) when present, else full 10-language built-in."""
    try:
        builder = getattr(importlib.import_module("app.tools.voice_concierge_tools"), "get_phrasebook_cards", None)
        if callable(builder):
            parsed = [(str(c.get("local_text") or ""), str(c.get("meaning_he") or ""), str(c.get("hebrew_phonetic") or "")) for c in (builder(destination=lang_code, category=category) or []) if isinstance(c, dict) and c.get("local_text")]
            if parsed:
                return parsed[:5]
    except Exception:
        pass
    table = PHRASEBOOK.get(lang_code) or PHRASEBOOK["en"]
    return list(table.get(category) or table["allergy"])[:5]


async def handle_translator_voice_note(client: Any, chat_id: str | int, transcript: str, state: Dict[str, Any]) -> Dict[str, Any]:
    """Translate transcribed voice note and send playable target-language sendVoice bubble."""
    cid = str(chat_id)
    src = state.get("translator_source_lang") if state.get("translator_source_lang") in SUPPORTED_LANGUAGES else "he"
    tgt = state.get("translator_target_lang") if state.get("translator_target_lang") in SUPPORTED_LANGUAGES else "en"
    tr = await asyncio.to_thread(translate_travel_utterance, transcript, src, tgt)
    if hasattr(client, "send_chat_action"):
        await client.send_chat_action(cid, "record_voice")
    tts = await asyncio.to_thread(synthesize_speech_ogg, tr["translated_text"], tr["target_bcp47"])
    s_bcp, s_lbl, s_fl, _ = SUPPORTED_LANGUAGES[src]
    t_bcp, t_lbl, t_fl, _ = SUPPORTED_LANGUAGES[tgt]
    phon_line = f"\n🔊 <b>קריאה בעברית:</b> <i>{_esc(tr['hebrew_phonetic'])}</i>" if tr.get("hebrew_phonetic") else ""
    note_line = f"\n💡 {_esc(tr['cultural_note_he'])}" if tr.get("cultural_note_he") else ""
    cap = f"🌐 <b>תרגום חי: {s_fl} {s_lbl} ← {t_fl} {t_lbl}</b>\n🗣️ <b>מקור:</b> {_esc(transcript)}\n💬 <b>תרגום ({_esc(t_bcp)}):</b> <code>{_esc(tr['translated_text'])}</code>{phon_line}{note_line}"
    v_res = await client.send_voice(cid, tts["audio_bytes"], filename=tts["filename"], caption=cap, duration=tts["duration_sec"], reply_markup=_translator_keyboard(src, tgt))
    return {"status": "ok", "action": "translator_voice", "chat_id": cid, "source_lang": src, "target_lang": tgt, "source_bcp47": s_bcp, "target_bcp47": t_bcp, "transcript": transcript, "translated_text": tr["translated_text"], "hebrew_phonetic": tr["hebrew_phonetic"], "fallback_used": tts["fallback_used"], "voice_result": v_res}


async def handle_translate_command(client: Any, chat_id: str | int, args_text: str = "") -> Dict[str, Any]:
    """Handle /translate <lang> [text] | /tr <lang> | /tr <text> | /translate off."""
    cid, raw = str(chat_id), (args_text or "").strip()
    if raw.lower() in ("off", "stop", "סיום", "כבה"):
        set_translator_session(cid, None, None)
        await client.send_message(cid, "⏹️ מצב המתרגם הקולי כובה. חזרנו למצב סוכן הנסיעות הרגיל.")
        return {"status": "ok", "action": "translate_off", "chat_id": cid}
    if not raw:
        langs = " · ".join(f"{fl} {lbl} (<code>{c}</code>)" for c, (_, lbl, fl, _) in SUPPORTED_LANGUAGES.items() if c != "he")
        await client.send_message(cid, f"🌐 <b>מתרגם קולי חי:</b>\nשימוש: <code>/translate יפנית</code> או <code>/tr it יש בזה אגוזים?</code>\nכיבוי: <code>/translate off</code>\nשפות נתמכות: {langs}")
        return {"status": "usage", "action": "translate_usage", "chat_id": cid}
    parts = raw.split(maxsplit=1)
    tgt = resolve_language(parts[0])
    if not tgt:
        det = _detect_script_lang(raw)
        if det or any(ch.isalpha() for ch in raw):
            src = det or "en"
            return await handle_translator_voice_note(client, cid, raw, {"translator_source_lang": src, "translator_target_lang": "en" if src == "he" else "he"})
        await client.send_message(cid, f"⚠️ שפה לא מזוהה: <code>{_esc(parts[0])}</code>. נסו למשל: <code>/translate יפנית</code> או <code>/tr it</code>.")
        return {"status": "invalid_lang", "action": "translate_invalid", "chat_id": cid}
    src = "en" if tgt == "he" else "he"
    state = set_translator_session(cid, src, tgt)
    if len(parts) > 1 and parts[1].strip():
        return await handle_translator_voice_note(client, cid, parts[1].strip(), state)
    _, t_lbl, t_fl, _ = SUPPORTED_LANGUAGES[tgt]
    await client.send_message(cid, f"🎙️ <b>מתרגם קולי הופעל:</b> 🇮🇱 עברית ← {t_fl} {t_lbl}\nשלחו הודעה קולית ותקבלו הקלטה מוכנה להשמעה עם קריאה בעברית!", reply_markup=_translator_keyboard(src, tgt))
    return {"status": "ok", "action": "translate_on", "chat_id": cid, "source_lang": src, "target_lang": tgt}


async def handle_voice_mode_command(client: Any, chat_id: str | int, args_text: str = "") -> Dict[str, Any]:
    """Handle /voice on|off to toggle automatic sendVoice concierge replies."""
    cid, mode = str(chat_id), (args_text or "").strip().lower()
    if mode not in ("on", "off"):
        cur = "פעיל" if get_voice_prefs(cid)["voice_reply_enabled"] else "כבוי"
        await client.send_message(cid, f"🔊 שימוש: <code>/voice on</code> או <code>/voice off</code> (מצב נוכחי: {cur}).")
        return {"status": "invalid_arg", "action": "voice_mode", "chat_id": cid}
    enabled = mode == "on"
    set_voice_reply_enabled(cid, enabled)
    await client.send_message(cid, f"🔊 תשובות קוליות אוטומטיות {'הופעלו!' if enabled else 'כובו.'}")
    return {"status": "ok", "action": "voice_mode", "chat_id": cid, "voice_reply_enabled": enabled}


async def handle_phrasebook_command(client: Any, chat_id: str | int, args_text: str = "") -> Dict[str, Any]:
    """Handle /phrasebook <destination> [category] with [🔊 השמע] inline buttons."""
    cid, parts = str(chat_id), (args_text or "").strip().split()
    if parts:
        lang = resolve_language(parts[0])
        if not lang:
            langs = " · ".join(f"{fl} {lbl}" for _, lbl, fl, _ in SUPPORTED_LANGUAGES.values())
            await client.send_message(cid, f"⚠️ שפה או יעד לא מזוהים: <code>{_esc(parts[0])}</code>\nשפות נתמכות: {langs}")
            return {"status": "invalid_lang", "action": "phrasebook_invalid_lang", "chat_id": cid}
    else:
        lang = "ja"
    if len(parts) > 1:
        cat = CAT_ALIASES.get(parts[1].lower())
        if not cat:
            valid = ", ".join(f"<code>{c}</code>" for c in VALID_CATEGORIES)
            await client.send_message(cid, f"⚠️ קטגוריה לא מזוהה: <code>{_esc(parts[1])}</code>\nקטגוריות נתמכות: {valid}")
            return {"status": "invalid_category", "action": "phrasebook_invalid_category", "chat_id": cid}
    else:
        cat = "allergy"
    entries = _get_phrasebook_entries(lang, cat)
    _, lbl, fl, _ = SUPPORTED_LANGUAGES[lang]
    lines, btns = [f"📖 <b>שיחון קולי — {fl} {lbl} ({_esc(cat)})</b>", ""], []
    for idx, (local_txt, meaning_he, phon) in enumerate(entries):
        lines.append(f"{idx + 1}. <b>{_esc(meaning_he)}</b>\n<code>{_esc(local_txt)}</code>\n<i>🔊 {_esc(phon)}</i>")
        btns.append([{"text": f"🔊 השמע: {meaning_he[:22]}", "callback_data": f"voice_play:{lang}:{cat}:{idx}"}])
    await client.send_message(cid, "\n".join(lines), reply_markup={"inline_keyboard": btns})
    return {"status": "ok", "action": "phrasebook", "chat_id": cid, "lang": lang, "category": cat, "count": len(entries)}


async def handle_voice_callback(client: Any, cb_id: str, chat_id: str | int, data: str) -> Dict[str, Any]:
    """Handle voice_play:, tr_swap:, and tr_off inline button callbacks."""
    cid = str(chat_id)
    if data == "tr_off":
        set_translator_session(cid, None, None)
        await client.answer_callback_query(cb_id, "מצב תרגום כובה ⏹️")
        await client.send_message(cid, "⏹️ יצאת ממצב המתרגם הקולי. חזרנו לתכנון חופשות.")
        return {"status": "ok", "action": "tr_off", "chat_id": cid}
    if data.startswith("tr_swap:"):
        parts = data.split(":")
        new_src, new_tgt = (parts[1] if len(parts) > 1 else ""), (parts[2] if len(parts) > 2 else "")
        if new_src not in SUPPORTED_LANGUAGES or new_tgt not in SUPPORTED_LANGUAGES:
            await client.answer_callback_query(cb_id, "שפה לא תקינה.")
            return {"status": "invalid", "action": "tr_swap", "chat_id": cid}
        set_translator_session(cid, new_src, new_tgt)
        _, s_lbl, s_fl, _ = SUPPORTED_LANGUAGES[new_src]
        _, t_lbl, t_fl, _ = SUPPORTED_LANGUAGES[new_tgt]
        await client.answer_callback_query(cb_id, f"כיוון הוחלף: {s_lbl} ← {t_lbl}")
        await client.send_message(cid, f"🔄 <b>כיוון התרגום הוחלף:</b> {s_fl} {s_lbl} ← {t_fl} {t_lbl}", reply_markup=_translator_keyboard(new_src, new_tgt))
        return {"status": "ok", "action": "tr_swap", "chat_id": cid, "source_lang": new_src, "target_lang": new_tgt}
    if data.startswith("voice_play:"):
        parts = data.split(":")
        lang = parts[1] if len(parts) > 1 and parts[1] in SUPPORTED_LANGUAGES else "ja"
        cat, idx = (parts[2] if len(parts) > 2 else "allergy"), (int(parts[3]) if len(parts) > 3 and parts[3].isdigit() else 0)
        entries = _get_phrasebook_entries(lang, cat)
        local_txt, meaning_he, phon = entries[idx if idx < len(entries) else 0]
        await client.answer_callback_query(cb_id, "מייצר השמעה קולית... 🔊")
        if hasattr(client, "send_chat_action"):
            await client.send_chat_action(cid, "record_voice")
        tts = await asyncio.to_thread(synthesize_speech_ogg, local_txt, SUPPORTED_LANGUAGES[lang][0])
        v_res = await client.send_voice(cid, tts["audio_bytes"], filename=tts["filename"], caption=f"🔊 <b>{_esc(meaning_he)}</b>\n<code>{_esc(local_txt)}</code>\n<i>{_esc(phon)}</i>", duration=tts["duration_sec"])
        return {"status": "ok", "action": "voice_play", "chat_id": cid, "lang": lang, "category": cat, "idx": idx, "voice_result": v_res}
    await client.answer_callback_query(cb_id, "פעולה לא מוכרת.")
    return {"status": "ignored", "action": "unknown_voice_callback", "data": data}
