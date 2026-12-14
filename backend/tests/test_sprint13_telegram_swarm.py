"""
Sprint 13 (V13.0): Telegram-to-Swarm Concierge, Multimodal & HITL Test Suite.
Covers:
- TelegramBotClient Sprint 13 simulation methods & updated HELP_TEXT_HE
- /plan and natural-language Swarm routing via swarm_bridge.py (+ HTML escaping, truncation, fallback, callbacks)
- Photo upload -> Agent #28 Vision Lookbook card response (Simulation Mode)
- Voice & audio note -> transcription -> search & Swarm plan routing (Simulation Mode)
- HITL push -> hitl_ok: approval & hitl_no: rejection + double-tap idempotency & cross-chat ownership rejection
- /watch command + POST /api/telegram/hitl-push + GET /api/telegram/status API contracts
Runs 100% offline with zero external network calls.
"""
import asyncio
from typing import Any, Dict, List

import pytest
from fastapi.testclient import TestClient

from app.bot import media_handler, swarm_bridge, telegram_bot_service
from app.bot.subscriber_store import HELP_TEXT_HE, is_help_intent
from app.bot.swarm_bridge import (
    TELEGRAM_MAX_HTML_CHARS,
    _markdown_to_telegram_html,
    format_swarm_reply_html,
    get_last_swarm_reply,
    is_swarm_planning_intent,
)
from app.core.config import settings
from app.db.database import get_db_session
from app.db.models import PendingActionModel, TelegramSubscriberModel
from app.main import app
from app.services.email_service import email_service

client = TestClient(app)


@pytest.fixture(autouse=True)
def offline_sprint13_env(monkeypatch):
    """Isolate every test in offline Simulation Mode with clean SQLite tables."""
    monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", "")
    monkeypatch.setattr(settings, "TELEGRAM_WEBHOOK_SECRET", "")
    monkeypatch.setattr(settings, "TELEGRAM_DEFAULT_CHAT_ID", "")
    monkeypatch.setattr(settings, "TELEGRAM_DEFAULT_EMAIL", "")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")

    tg_client = telegram_bot_service.client
    tg_client._token_override = None
    tg_client.simulated_messages.clear()
    tg_client.simulated_callbacks.clear()
    tg_client.simulated_actions.clear()
    swarm_bridge._LAST_SWARM_REPLIES.clear()

    with get_db_session() as db:
        db.query(PendingActionModel).delete()
        db.query(TelegramSubscriberModel).delete()
        db.commit()

    yield


def test_telegram_client_sprint13_simulation_methods_and_help_text():
    """Verify Sprint 13 TelegramBotClient simulation methods and updated Hebrew help text."""
    tg = telegram_bot_service.client

    action_res = asyncio.run(tg.send_chat_action(12345, "typing"))
    assert action_res["ok"] is True
    assert action_res["mode"] == "simulated"
    assert tg.simulated_actions[-1] == {"chat_id": "12345", "action": "typing"}

    sent = asyncio.run(tg.send_message(12345, "Initial bubble"))
    msg_id = sent["result"]["message_id"]
    edited = asyncio.run(tg.edit_message_text(12345, msg_id, "Updated bubble"))
    assert edited["ok"] is True
    assert edited["result"]["text"] == "Updated bubble"
    assert any(m["message_id"] == msg_id and m["text"] == "Updated bubble" for m in tg.simulated_messages)

    draft_res = asyncio.run(tg.send_message_draft(12345, 77, "Draft chunk"))
    assert draft_res["ok"] is True
    assert draft_res["mode"] == "simulated"

    file_info = asyncio.run(tg.get_file("file_abc123"))
    assert file_info["ok"] is True
    assert file_info["result"]["file_path"] == "sim/file_abc123.bin"

    raw_bytes = asyncio.run(tg.download_file_bytes("sim/file_abc123.bin"))
    assert raw_bytes == b"SIMULATED_MEDIA_BYTES"

    assert "/plan" in HELP_TEXT_HE
    assert "/watch" in HELP_TEXT_HE
    assert "צילום מסך" in HELP_TEXT_HE
    assert "הודעה קולית" in HELP_TEXT_HE


def test_swarm_intent_classifier_and_html_formatter():
    """Verify Swarm planning intent classifier and safe HTML formatting + truncation."""
    assert is_swarm_planning_intent("/plan שבוע ברומא לזוג שומר שבת") is True
    assert is_swarm_planning_intent("תכנן לי טיול לרומא ל-5 ימים") is True
    assert is_swarm_planning_intent("בנה מסלול משפחתי ביוון") is True
    assert is_swarm_planning_intent("Please plan a 4-day itinerary for Lisbon") is True

    assert is_swarm_planning_intent("כרתים עד 3000") is False
    assert is_swarm_planning_intent("/deals") is False
    assert is_swarm_planning_intent("/search בודפשט") is False
    assert is_swarm_planning_intent("/watch רומא עד 3500") is False
    assert is_swarm_planning_intent("") is False

    html_text, kb = format_swarm_reply_html(
        {
            "reply": "Day 1: <Colosseum> & Trevi > Pantheon",
            "updated_plan": {"destination": "Rome <IT>", "total_estimated": 2150},
        },
        session_id="tg:42",
    )
    assert "&lt;Colosseum&gt; &amp; Trevi &gt; Pantheon" in html_text
    assert "Rome &lt;IT&gt;" in html_text
    assert "$2,150" in html_text
    buttons = kb["inline_keyboard"][0]
    assert buttons[0]["callback_data"] == "swarm_email:tg:42"
    assert buttons[1]["callback_data"] == "watch_session:tg:42"

    long_html, _ = format_swarm_reply_html({"reply": "A&" * 3000}, session_id="tg:42")
    assert len(long_html) <= TELEGRAM_MAX_HTML_CHARS
    assert long_html.endswith("…")


def test_swarm_plan_command_natural_language_fallback_and_session_callbacks(monkeypatch):
    """Verify /plan, natural-language Swarm routing, offline fallback, and swarm_email/watch_session callbacks."""
    chat_id = "200300400"
    calls: List[Dict[str, str]] = []

    async def fake_run_trip_chat(session_id: str, message: str):
        calls.append({"session_id": session_id, "message": message})
        return {
            "session_id": session_id,
            "reply": f"מסלול מוכן עבור: {message}",
            "updated_plan": {"destination": "Rome", "total_estimated": 1950},
        }

    monkeypatch.setattr(swarm_bridge, "run_trip_chat", fake_run_trip_chat)

    # 1. Empty /plan returns usage hint
    empty_res = asyncio.run(
        telegram_bot_service.handle_update({"message": {"chat": {"id": chat_id}, "text": "/plan"}})
    )
    assert empty_res["status"] == "empty_prompt"
    assert empty_res["action"] == "swarm_plan"

    # 2. /plan with prompt -> typing action + status bubble edited in-place with inline buttons
    plan_res = asyncio.run(
        telegram_bot_service.handle_update(
            {
                "message": {
                    "chat": {"id": chat_id},
                    "from": {"username": "yael"},
                    "text": "/plan שבוע ברומא באוקטובר לזוג שומר שבת עד ₪7,500",
                }
            }
        )
    )
    assert plan_res["status"] == "ok"
    assert plan_res["action"] == "swarm_plan"
    assert plan_res["session_id"] == f"tg:{chat_id}"
    assert plan_res["fallback"] is False
    assert calls[-1]["session_id"] == f"tg:{chat_id}"
    assert "שבוע ברומא" in calls[-1]["message"]
    assert any(a["action"] == "typing" for a in telegram_bot_service.client.simulated_actions)

    last_msg = telegram_bot_service.client.simulated_messages[-1]
    assert "מסלול מוכן עבור" in last_msg["text"]
    assert last_msg["reply_markup"]["inline_keyboard"][0][0]["callback_data"] == f"swarm_email:tg:{chat_id}"
    assert get_last_swarm_reply(f"tg:{chat_id}") is not None

    # 3. Natural-language planning intent (no /plan prefix)
    nl_res = asyncio.run(
        telegram_bot_service.handle_update(
            {"message": {"chat": {"id": chat_id}, "text": "תכנן לי מסלול 4 ימים באתונה"}}
        )
    )
    assert nl_res["status"] == "ok"
    assert nl_res["action"] == "swarm_plan"
    assert nl_res["fallback"] is False

    # 4. swarm_email:<session_id> without email -> missing_email; with email -> dispatched
    dispatched: List[Dict[str, Any]] = []

    async def fake_send_email(to_email: str, subject: str, html_content: str, **kwargs):
        dispatched.append({"to_email": to_email, "subject": subject, "html_content": html_content})
        return {"status": "simulated", "id": "sim_swarm_email_1"}

    monkeypatch.setattr(email_service, "send_email", fake_send_email)

    no_email_cb = asyncio.run(
        telegram_bot_service.handle_update(
            {
                "callback_query": {
                    "id": "cb_swarm_1",
                    "from": {"id": int(chat_id), "username": "yael"},
                    "message": {"chat": {"id": int(chat_id)}},
                    "data": f"swarm_email:tg:{chat_id}",
                }
            }
        )
    )
    assert no_email_cb["status"] == "missing_email"

    asyncio.run(
        telegram_bot_service.handle_update(
            {"message": {"chat": {"id": chat_id}, "text": "/setemail yael@wanderlust.ai"}}
        )
    )
    ok_email_cb = asyncio.run(
        telegram_bot_service.handle_update(
            {
                "callback_query": {
                    "id": "cb_swarm_2",
                    "from": {"id": int(chat_id), "username": "yael"},
                    "message": {"chat": {"id": int(chat_id)}},
                    "data": f"swarm_email:tg:{chat_id}",
                }
            }
        )
    )
    assert ok_email_cb["status"] == "ok"
    assert ok_email_cb["email"] == "yael@wanderlust.ai"
    assert len(dispatched) == 1

    # 5. watch_session:<session_id> creates an interest watcher
    watch_cb = asyncio.run(
        telegram_bot_service.handle_update(
            {
                "callback_query": {
                    "id": "cb_swarm_3",
                    "from": {"id": int(chat_id), "username": "yael"},
                    "message": {"chat": {"id": int(chat_id)}},
                    "data": f"watch_session:tg:{chat_id}",
                }
            }
        )
    )
    assert watch_cb["status"] == "ok"
    assert watch_cb["action"] == "watch_session"
    assert watch_cb["watcher"]["interest_id"]

    # 6. Offline fallback when orchestrator raises
    async def broken_trip_chat(session_id: str, message: str):
        raise RuntimeError("Simulated LLM outage")

    monkeypatch.setattr(swarm_bridge, "run_trip_chat", broken_trip_chat)
    fb_res = asyncio.run(
        telegram_bot_service.handle_update(
            {"message": {"chat": {"id": chat_id}, "text": "/plan טיול לליסבון"}}
        )
    )
    assert fb_res["status"] == "ok"
    assert fb_res["fallback"] is True
    assert "Offline Fallback" in fb_res["reply"]


def test_photo_upload_vision_lookbook_simulation():
    """Verify inbound photo update (no text) triggers Agent #28 Vision Lookbook + catalog match."""
    chat_id = "300400500"
    res = asyncio.run(
        telegram_bot_service.handle_update(
            {
                "message": {
                    "chat": {"id": chat_id},
                    "from": {"username": "maya"},
                    "caption": "Santorini cliffside sunset hotel",
                    "photo": [
                        {"file_id": "photo_small_1", "width": 90, "height": 90},
                        {"file_id": "photo_hd_999", "width": 1280, "height": 960},
                    ],
                }
            }
        )
    )
    assert res["status"] == "ok"
    assert res["action"] == "photo_vision"
    assert res["file_id"] == "photo_hd_999"
    assert res["destination"]
    assert res["fit_accuracy_pct"] >= 50
    assert res["hotspots_count"] >= 1
    assert len(res["packages"]) >= 1

    sent_msg = telegram_bot_service.client.simulated_messages[-1]["text"]
    assert "Agent #28" in sent_msg
    assert "Fit Accuracy" in sent_msg
    assert "חבילות תואמות מהקטלוג" in sent_msg


def test_voice_and_audio_note_transcription_and_routing(monkeypatch):
    """Verify voice note routes to search in Simulation Mode and audio note can route to Swarm."""
    chat_id = "400500600"

    # 1. Voice message -> offline stub ("חופשה ביוון עד 4000 שח שומר שבת") -> catalog search
    voice_res = asyncio.run(
        telegram_bot_service.handle_update(
            {
                "message": {
                    "chat": {"id": chat_id},
                    "from": {"username": "omer"},
                    "voice": {"file_id": "voice_ogg_01", "mime_type": "audio/ogg", "duration": 4},
                }
            }
        )
    )
    assert voice_res["status"] == "ok"
    assert voice_res["action"] == "voice_transcript"
    assert voice_res["file_id"] == "voice_ogg_01"
    assert voice_res["transcript"] == media_handler.OFFLINE_VOICE_STUB
    assert voice_res["routed_result"]["status"] == "ok"
    assert voice_res["routed_result"]["action"] == "search"
    assert any("שמעתי:" in m["text"] for m in telegram_bot_service.client.simulated_messages)

    # 2. Audio message with planning transcript -> routes to Swarm
    async def fake_run_trip_chat(session_id: str, message: str):
        return {"session_id": session_id, "reply": f"Swarm audio plan: {message}", "updated_plan": None}

    monkeypatch.setattr(swarm_bridge, "run_trip_chat", fake_run_trip_chat)
    monkeypatch.setattr(
        media_handler,
        "_transcribe_audio_sync",
        lambda audio_bytes, mime_type: "תכנן לי מסלול 5 ימים ברומא",
    )

    audio_res = asyncio.run(
        telegram_bot_service.handle_update(
            {
                "message": {
                    "chat": {"id": chat_id},
                    "audio": {"file_id": "audio_mp3_02", "mime_type": "audio/mpeg", "duration": 9},
                }
            }
        )
    )
    assert audio_res["status"] == "ok"
    assert audio_res["action"] == "voice_transcript"
    assert audio_res["transcript"] == "תכנן לי מסלול 5 ימים ברומא"
    assert audio_res["routed_result"]["status"] == "ok"
    assert audio_res["routed_result"]["action"] == "swarm_plan"


def test_hitl_approval_rejection_idempotency_and_cross_chat_security():
    """Verify HITL push, hitl_ok approval, double-tap idempotency, cross-chat rejection, and hitl_no rejection."""
    owner_chat = "600700800"
    attacker_chat = "999111222"

    # 1. Push HITL card for price_guard_claim
    push_ok = asyncio.run(
        telegram_bot_service.push_hitl_approval(
            chat_id=owner_chat,
            action_type="price_guard_claim",
            summary_he="זוהתה ירידת מחיר של ₪420 למלון ברומא — לאשר זיכוי אוטומטי?",
            payload={"destination": "Rome", "paid_amount_ils": 4200.0, "simulated_market_drop_pct": 10.0},
        )
    )
    action_id = push_ok["action_id"]
    msg_id = push_ok["message_id"]
    assert push_ok["status"] == "pending_approval"
    assert action_id.startswith("tg_")
    assert push_ok["user_id"] == f"tg:{owner_chat}"

    card_msg = telegram_bot_service.client.simulated_messages[-1]
    kb_buttons = card_msg["reply_markup"]["inline_keyboard"][0]
    assert kb_buttons[0]["callback_data"] == f"hitl_ok:{action_id}"
    assert kb_buttons[1]["callback_data"] == f"hitl_no:{action_id}"

    # 2. Cross-chat ownership rejection
    cross_res = asyncio.run(
        telegram_bot_service.handle_update(
            {
                "callback_query": {
                    "id": "cb_attack",
                    "from": {"id": int(attacker_chat)},
                    "message": {"chat": {"id": int(attacker_chat)}, "message_id": msg_id},
                    "data": f"hitl_ok:{action_id}",
                }
            }
        )
    )
    assert cross_res["status"] == "forbidden"
    with get_db_session() as db:
        row = db.query(PendingActionModel).filter_by(action_id=action_id).first()
        assert row is not None and row.status == "pending_approval"

    # 3. Legitimate owner approves (hitl_ok:)
    approve_res = asyncio.run(
        telegram_bot_service.handle_update(
            {
                "callback_query": {
                    "id": "cb_approve",
                    "from": {"id": int(owner_chat)},
                    "message": {"chat": {"id": int(owner_chat)}, "message_id": msg_id},
                    "data": f"hitl_ok:{action_id}",
                }
            }
        )
    )
    assert approve_res["status"] == "approved"
    assert approve_res["action_type"] == "price_guard_claim"
    assert "execution_result" in approve_res

    with get_db_session() as db:
        row = db.query(PendingActionModel).filter_by(action_id=action_id).first()
        assert row is not None
        assert row.status == "approved"
        assert row.resolved_at is not None

    edited = next(m for m in telegram_bot_service.client.simulated_messages if m["message_id"] == msg_id)
    assert "הפעולה אושרה ובוצעה" in edited["text"]
    assert edited["reply_markup"] is None

    # 4. Double-tap idempotency guard
    double_tap = asyncio.run(
        telegram_bot_service.handle_update(
            {
                "callback_query": {
                    "id": "cb_double",
                    "from": {"id": int(owner_chat)},
                    "message": {"chat": {"id": int(owner_chat)}, "message_id": msg_id},
                    "data": f"hitl_ok:{action_id}",
                }
            }
        )
    )
    assert double_tap["status"] == "already_resolved"
    assert double_tap["current_status"] == "approved"

    # 5. Rejection flow (hitl_no:) on replan_day
    push_rej = asyncio.run(
        telegram_bot_service.push_hitl_approval(
            chat_id=owner_chat,
            action_type="replan_day",
            summary_he="החלפת פעילות יום 2 עקב גשם כבד",
            payload={"destination": "Rome", "day_number": 2, "slot": "morning"},
        )
    )
    rej_id = push_rej["action_id"]
    rej_msg_id = push_rej["message_id"]

    reject_res = asyncio.run(
        telegram_bot_service.handle_update(
            {
                "callback_query": {
                    "id": "cb_reject",
                    "from": {"id": int(owner_chat)},
                    "message": {"chat": {"id": int(owner_chat)}, "message_id": rej_msg_id},
                    "data": f"hitl_no:{rej_id}",
                }
            }
        )
    )
    assert reject_res["status"] == "rejected"
    with get_db_session() as db:
        row = db.query(PendingActionModel).filter_by(action_id=rej_id).first()
        assert row is not None
        assert row.status == "rejected"
        assert row.resolved_at is not None

    # 6. Unknown action_id -> not_found
    missing_res = asyncio.run(
        telegram_bot_service.handle_update(
            {
                "callback_query": {
                    "id": "cb_missing",
                    "from": {"id": int(owner_chat)},
                    "message": {"chat": {"id": int(owner_chat)}, "message_id": 999},
                    "data": "hitl_ok:tg_nonexistent",
                }
            }
        )
    )
    assert missing_res["status"] == "not_found"


def test_watch_command_and_fastapi_sprint13_contracts():
    """Verify /watch command, POST /api/telegram/hitl-push, and GET /api/telegram/status contracts."""
    chat_id = "700800900"

    # 1. GET /api/telegram/status includes Sprint 13 capability flags
    status_resp = client.get("/api/telegram/status")
    assert status_resp.status_code == 200
    status_data = status_resp.json()
    assert status_data["status"] == "READY"
    assert status_data["mode"] == "simulated"
    assert status_data["swarm_bridge_ready"] is True
    assert status_data["multimodal_enabled"] is True

    # 2. /watch with missing argument -> invalid_arg
    bad_watch = client.post(
        "/api/telegram/webhook",
        json={"message": {"chat": {"id": chat_id}, "text": "/watch"}},
    )
    assert bad_watch.status_code == 200
    assert bad_watch.json()["status"] == "invalid_arg"

    # 3. /watch with valid Hebrew query -> creates Agent #27 watcher & updates subscriber
    ok_watch = client.post(
        "/api/telegram/webhook",
        json={
            "message": {
                "chat": {"id": chat_id},
                "from": {"username": "shira"},
                "text": "/watch רומא שומר שבת עד 3500",
            }
        },
    )
    assert ok_watch.status_code == 200
    watch_data = ok_watch.json()
    assert watch_data["status"] == "ok"
    assert watch_data["action"] == "watch"
    assert watch_data["watcher"]["interest_id"]
    assert watch_data["watcher"]["max_price_ils"] == 3500.0

    with get_db_session() as db:
        sub = db.query(TelegramSubscriberModel).filter_by(chat_id=chat_id).first()
        assert sub is not None
        assert sub.alerts_enabled is True
        assert sub.shabbat_only is True
        assert sub.max_price_ils == 3500.0

    # 4. POST /api/telegram/hitl-push valid & invalid payloads
    invalid_type = client.post(
        "/api/telegram/hitl-push",
        json={"chat_id": chat_id, "action_type": "delete_everything", "summary_he": "bad"},
    )
    assert invalid_type.status_code == 422

    empty_chat = client.post(
        "/api/telegram/hitl-push",
        json={"chat_id": "   ", "action_type": "acp_checkout", "summary_he": "bad chat"},
    )
    assert empty_chat.status_code == 422

    push_resp = client.post(
        "/api/telegram/hitl-push",
        json={
            "chat_id": chat_id,
            "action_type": "acp_checkout",
            "summary_he": "אישור רכישת חבילת רומא ב-₪4,800",
            "payload": {"destination": "Rome", "max_authorized_ils": 5000.0, "duration_days": 5},
        },
    )
    assert push_resp.status_code == 200
    push_body = push_resp.json()
    assert push_body["status"] == "pending_approval"
    assert push_body["action_type"] == "acp_checkout"
    assert push_body["action_id"].startswith("tg_")

    # Approve the pushed ACP checkout via webhook callback
    cb_resp = client.post(
        "/api/telegram/webhook",
        json={
            "callback_query": {
                "id": "cb_acp_1",
                "from": {"id": int(chat_id)},
                "message": {"chat": {"id": int(chat_id)}, "message_id": push_body["message_id"]},
                "data": f"hitl_ok:{push_body['action_id']}",
            }
        },
    )
    assert cb_resp.status_code == 200
    assert cb_resp.json()["status"] == "approved"
    assert cb_resp.json()["action_type"] == "acp_checkout"


def test_markdown_to_telegram_html_and_truncation_safety():
    """Verify _markdown_to_telegram_html escapes HTML first, converts headings/bold/code, and truncates safely."""
    raw = (
        "### יום 1: רומא <IT>\n"
        "ביקור ב-**קולוסיאום & פורום** עם קוד `ROM-01` ו-<script>alert(1)</script>"
    )
    converted = _markdown_to_telegram_html(raw)
    assert "<b>יום 1: רומא &lt;IT&gt;</b>" in converted
    assert "<b>קולוסיאום &amp; פורום</b>" in converted
    assert "<code>ROM-01</code>" in converted
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in converted
    assert "<script>" not in converted

    formatted, _ = format_swarm_reply_html({"reply": raw}, session_id="tg:77")
    assert "<b>יום 1: רומא &lt;IT&gt;</b>" in formatted
    assert "<code>ROM-01</code>" in formatted

    long_md = "**" + ("רומא " * 1200) + "**"
    trunc_html, _ = format_swarm_reply_html({"reply": long_md}, session_id="tg:77")
    assert len(trunc_html) <= TELEGRAM_MAX_HTML_CHARS
    assert trunc_html.count("<b>") == trunc_html.count("</b>")
    assert trunc_html.count("<code>") == trunc_html.count("</code>")


def test_help_intent_detection_and_routing():
    """Verify is_help_intent matches Hebrew/English help queries and routes to HELP_TEXT_HE before Swarm/Search."""
    for phrase in (
        "איזה משימות אתה יכול לבצע?",
        "מה אתה יודע לעשות",
        "מה אפשר לעשות כאן?",
        "איך משתמשים בבוט",
        "מה היכולות שלך",
        "הצג פקודות",
        "תפריט ראשי",
        "What can you do?",
        "Show me your capabilities",
    ):
        assert is_help_intent(phrase) is True, f"Expected help intent for: {phrase}"

    for non_help in ("כרתים עד 3000", "תכנן לי טיול לרומא", "/deals", ""):
        assert is_help_intent(non_help) is False, f"Did not expect help intent for: {non_help}"

    chat_id = "800900100"
    res = asyncio.run(
        telegram_bot_service.handle_update(
            {"message": {"chat": {"id": chat_id}, "from": {"username": "dan"}, "text": "איזה משימות אתה יודע?"}}
        )
    )
    assert res["status"] == "ok"
    assert res["action"] == "help"
    assert telegram_bot_service.client.simulated_messages[-1]["text"] == HELP_TEXT_HE


def test_swarm_plan_includes_calendar_maps_buttons_and_ics_callback(monkeypatch):
    """Verify /plan attaches Google Calendar, Google Maps, and swarm_cal .ics buttons and sends valid .ics."""
    async def _fake_trip_chat(session_id: str, message: str) -> Dict[str, Any]:
        return {
            "session_id": session_id,
            "reply": "### יום 1: רומא\nביקור בקולוסיאום.",
            "updated_plan": {
                "destination": "רומא",
                "start_date": "2026-10-15",
                "duration_days": 6,
                "total_estimated": 2100,
                "flight_info": {"flight_number": "LY-385"},
                "hotel_info": {"name": "Hotel Artemide Rome"},
            },
        }

    monkeypatch.setattr(swarm_bridge, "run_trip_chat", _fake_trip_chat)
    chat_id = "810200300"
    plan_res = asyncio.run(
        telegram_bot_service.handle_update(
            {"message": {"chat": {"id": chat_id}, "from": {"username": "dan"}, "text": "/plan שבוע ברומא 15/10/2026"}}
        )
    )
    assert plan_res["status"] == "ok"
    msg = telegram_bot_service.client.simulated_messages[-1]
    buttons = [btn for row in msg["reply_markup"]["inline_keyboard"] for btn in row]
    urls = [btn.get("url", "") for btn in buttons if "url" in btn]
    callbacks = [btn.get("callback_data", "") for btn in buttons if "callback_data" in btn]
    assert any("calendar.google.com" in u for u in urls)
    assert any("google.com/maps/search" in u for u in urls)
    assert f"swarm_cal:tg:{chat_id}" in callbacks

    cb_res = asyncio.run(
        telegram_bot_service.handle_update(
            {
                "callback_query": {
                    "id": "cb_swarm_cal_1",
                    "from": {"id": int(chat_id), "username": "dan"},
                    "message": {"chat": {"id": int(chat_id)}, "message_id": msg["message_id"]},
                    "data": f"swarm_cal:tg:{chat_id}",
                }
            }
        )
    )
    assert cb_res["status"] == "ok"
    assert cb_res["action"] == "swarm_calendar"
    doc_msg = telegram_bot_service.client.simulated_messages[-1]
    assert doc_msg.get("document") is True
    assert doc_msg["filename"].endswith(".ics")
    assert b"BEGIN:VCALENDAR" in doc_msg["content"]
    assert b"END:VCALENDAR" in doc_msg["content"]


def test_calendar_command_and_package_cal_callback():
    """Verify /calendar command and cal:<package_id> callback send Google Calendar, Maps, and .ics."""
    chat_id = "810200400"
    cmd_res = asyncio.run(
        telegram_bot_service.handle_update(
            {"message": {"chat": {"id": chat_id}, "from": {"username": "dan"}, "text": "/calendar רומא 15/10/2026 6"}}
        )
    )
    assert cmd_res["status"] == "ok"
    assert cmd_res["action"] == "calendar"
    assert cmd_res["start_date"] == "2026-10-15"
    assert cmd_res["duration_days"] == 6
    assert "calendar.google.com" in cmd_res["google_calendar_url"]
    assert "google.com/maps/search" in cmd_res["google_maps_url"]

    doc_msg = telegram_bot_service.client.simulated_messages[-1]
    summary_msg = telegram_bot_service.client.simulated_messages[-2]
    assert doc_msg.get("document") is True
    assert b"BEGIN:VCALENDAR" in doc_msg["content"]
    assert b"20261015" in doc_msg["content"]
    summary_urls = [b.get("url", "") for r in summary_msg["reply_markup"]["inline_keyboard"] for b in r if "url" in b]
    assert any("calendar.google.com" in u for u in summary_urls)
    assert any("google.com/maps/search" in u for u in summary_urls)

    # Catalog package card & cal:<package_id> callback
    deals_res = asyncio.run(
        telegram_bot_service.handle_update(
            {"message": {"chat": {"id": chat_id}, "from": {"username": "dan"}, "text": "/deals"}}
        )
    )
    assert deals_res["status"] == "ok" and deals_res["packages"]
    pid = deals_res["packages"][0]
    card_msg = telegram_bot_service.client.simulated_messages[-1]
    card_btns = [b for r in card_msg["reply_markup"]["inline_keyboard"] for b in r]
    assert any(b.get("callback_data") == f"cal:{pid}" for b in card_btns) or any(
        b.get("callback_data", "").startswith("cal:") for b in card_btns
    )
    assert any("google.com/maps/search" in b.get("url", "") for b in card_btns)

    pkg_cal_res = asyncio.run(
        telegram_bot_service.handle_update(
            {
                "callback_query": {
                    "id": "cb_pkg_cal_1",
                    "from": {"id": int(chat_id), "username": "dan"},
                    "message": {"chat": {"id": int(chat_id)}, "message_id": card_msg["message_id"]},
                    "data": f"cal:{pid}",
                }
            }
        )
    )
    assert pkg_cal_res["status"] == "ok"
    assert pkg_cal_res["action"] == "calendar"
    assert pkg_cal_res["package_id"] == pid
    pkg_doc = telegram_bot_service.client.simulated_messages[-1]
    assert pkg_doc.get("document") is True
    assert b"BEGIN:VCALENDAR" in pkg_doc["content"]


def test_hebrew_natural_language_date_days_and_auto_ics_fast_swarm(monkeypatch):
    """Verify Hebrew date ('15 באוקטובר'), days ('חמישה ימים'), Fast-Swarm, and auto-.ics delivery."""
    from app.bot.calendar_bridge import extract_swarm_trip_meta, wants_calendar_delivery

    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    prompt = 'תכנן לי חופשה של חמישה ימים ברומא שמתחילה ב-15 באוקטובר, ושלח לי את הלו"ז המלא ליומן'
    meta = extract_swarm_trip_meta(prompt, {})
    assert meta["destination"] == "רומא"
    assert meta["duration_days"] == 5
    assert meta["start_date"].endswith("-10-15")
    assert wants_calendar_delivery(prompt) is True

    chat_id = "810200500"
    res = asyncio.run(
        telegram_bot_service.handle_update(
            {"message": {"chat": {"id": chat_id}, "from": {"username": "dan"}, "text": prompt}}
        )
    )
    assert res["status"] == "ok"
    assert res["action"] == "swarm_plan"
    assert res["fallback"] is False
    doc_msg = telegram_bot_service.client.simulated_messages[-1]
    assert doc_msg.get("document") is True
    assert doc_msg["filename"].endswith(".ics")
    assert b"BEGIN:VCALENDAR" in doc_msg["content"]
