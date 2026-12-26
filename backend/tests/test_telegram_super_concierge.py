"""
Telegram Super-Concierge Test Suite (OpenSpec: telegram-super-concierge).
Covers live location (no GPS persistence), PDF magic-byte/size guards + import,
/poll & /split (₪/$/€), WebApp HMAC-SHA256 initData verify, /sos Rome,
/morning on|off + preview digest, and POST /api/v1/telegram/send-morning-briefings.
Runs 100% offline in Simulation Mode.
"""
import asyncio
import json
import logging
import time
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

from app.bot import document_handler, sos_briefing_handler, telegram_bot_service
from app.bot.subscriber_store import HELP_TEXT_HE
from app.bot.telegram_webapp_bridge import compute_webapp_data_hash
from app.core.config import settings
from app.db.database import get_db_session
from app.db.models import TelegramSubscriberModel
from app.main import app

client = TestClient(app)
_TEST_TOKEN = "123456:TEST_BOT_TOKEN_SUPER_CONCIERGE"


def _sign_init_data(bot_token: str, auth_date: int, user: dict | None = None, **extra: str) -> str:
    params = {"auth_date": str(auth_date), "query_id": "AAHdF6IQAAAAAN0XohDhrOrc", **extra}
    if user is not None:
        params["user"] = json.dumps(user, separators=(",", ":"))
    check = "\n".join(f"{k}={params[k]}" for k in sorted(params))
    params["hash"] = compute_webapp_data_hash(check, bot_token)
    return urlencode(params)


@pytest.fixture(autouse=True)
def isolated_super_concierge(monkeypatch):
    monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", "")
    monkeypatch.setattr(settings, "TELEGRAM_WEBHOOK_SECRET", "")
    tg = telegram_bot_service.client
    tg._token_override = None
    tg.simulated_messages.clear()
    tg.simulated_callbacks.clear()
    tg.simulated_actions.clear()
    sos_briefing_handler._MORNING_SUBS.clear()
    with get_db_session() as db:
        db.query(TelegramSubscriberModel).delete()
        db.commit()
    yield


def test_live_location_tokyo_rome_no_gps_persistence(caplog):
    caplog.set_level(logging.INFO)
    for lat, lon, expected in ((35.6895, 139.6917, "טוקיו"), (41.9028, 12.4964, "רומא")):
        res = asyncio.run(
            telegram_bot_service.handle_update(
                {"message": {"chat": {"id": "55501"}, "location": {"latitude": lat, "longitude": lon}}}
            )
        )
        assert res["status"] == "ok" and res["action"] == "location"
        assert expected in res["destination"]
        last = telegram_bot_service.client.simulated_messages[-1]
        assert expected in last["text"]
        urls = [b.get("url", "") for row in last["reply_markup"]["inline_keyboard"] for b in row]
        assert any("google.com/maps" in u for u in urls) and any("waze.com" in u for u in urls)
        assert str(lat) not in caplog.text and str(lon) not in caplog.text
    with get_db_session() as db:
        row = db.query(TelegramSubscriberModel).filter_by(chat_id="55501").first()
        assert row is not None and not hasattr(row, "latitude")


def test_document_pdf_guards_and_valid_import(monkeypatch):
    parser_calls = []
    real_extract = document_handler.extract_reservations_from_content

    def spy_extract(*args, **kwargs):
        parser_calls.append(args[1])
        return real_extract(*args, **kwargs)

    monkeypatch.setattr(document_handler, "extract_reservations_from_content", spy_extract)
    tg = telegram_bot_service.client

    # Spoofed magic bytes -> rejected before parser
    async def spoofed_bytes(_path: str) -> bytes:
        return b"MZ\x90\x00NOT_A_REAL_PDF"

    def _doc_msg(fid: str, fname: str, size: int) -> dict:
        return {"message": {"chat": {"id": "55502"}, "document": {
            "file_id": fid, "file_name": fname, "mime_type": "application/pdf", "file_size": size}}}

    monkeypatch.setattr(tg, "download_file_bytes", spoofed_bytes)
    spoof = asyncio.run(telegram_bot_service.handle_update(_doc_msg("f_spoof", "ticket.pdf", 100)))
    assert spoof["status"] == "rejected" and spoof["action"] == "invalid_pdf_magic" and not parser_calls

    oversized = asyncio.run(telegram_bot_service.handle_update(_doc_msg("f_big", "huge.pdf", 6 * 1024 * 1024)))
    assert oversized["status"] == "rejected" and oversized["action"] == "document_too_large" and not parser_calls

    async def valid_pdf_bytes(_path: str) -> bytes:
        return document_handler._SIM_PDF_BYTES

    monkeypatch.setattr(tg, "download_file_bytes", valid_pdf_bytes)
    ok = asyncio.run(telegram_bot_service.handle_update(_doc_msg("f_ok", "booking.pdf", 250)))
    assert ok["status"] == "ok" and ok["action"] == "document_pdf_import" and ok["ics_sent"] is True
    assert parser_calls == ["booking.pdf"]
    assert any(m.get("document") and str(m.get("filename", "")).endswith(".ics") for m in tg.simulated_messages)


def test_poll_and_split_group_commands():
    poll_res = asyncio.run(telegram_bot_service.handle_update({
        "message": {"chat": {"id": "-100999", "type": "supergroup"}, "text": "/poll ארוחת ערב בטוקיו"}
    }))
    assert poll_res["status"] == "ok" and poll_res["action"] == "poll"
    assert len(poll_res["options"]) == 4 and poll_res["is_anonymous"] is False
    assert any(m.get("poll") for m in telegram_bot_service.client.simulated_messages)

    msg = {"message": {"chat": {"id": "-100999", "type": "supergroup"}, "text": "/split"}}
    split_res = asyncio.run(telegram_bot_service.handle_update(msg))
    assert split_res["status"] == "ok" and split_res["action"] == "split"
    text = telegram_bot_service.client.simulated_messages[-1]["text"]
    assert "₪" in text and "$" in text and "€" in text
    for token in ("/poll", "/split", "/sos", "/morning"):
        assert token in HELP_TEXT_HE


def test_webapp_init_data_verify_and_card_button(monkeypatch):
    monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", _TEST_TOKEN)
    now = int(time.time())
    valid_raw = _sign_init_data(_TEST_TOKEN, now, user={"id": 42, "first_name": "Dana", "username": "dana_il"})
    r_ok = client.post("/api/v1/telegram/webapp/verify", json={"init_data": valid_raw})
    assert r_ok.status_code == 200
    body = r_ok.json()
    assert body["verified"] is True and body["user"]["id"] == 42 and "/" in body["auth_date_formatted"]

    tampered = valid_raw.replace("Dana", "Evil")
    assert client.post("/api/v1/telegram/webapp/verify", json={"init_data": tampered}).status_code == 401
    assert client.post("/api/v1/telegram/webapp/verify", json={"init_data": ""}).status_code == 401
    expired = _sign_init_data(_TEST_TOKEN, now - 86401, user={"id": 42})
    assert client.post("/api/v1/telegram/webapp/verify", json={"init_data": expired}).status_code == 401

    monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", "")
    assert asyncio.run(telegram_bot_service.send_vacation(chat_id="55503", query="רומא"))["status"] == "ok"
    assert any(
        "web_app" in btn
        for m in telegram_bot_service.client.simulated_messages
        for row in (m.get("reply_markup") or {}).get("inline_keyboard", [])
        for btn in row
    )


def test_sos_rome_morning_toggle_and_broadcast_endpoint(monkeypatch):
    sos_res = asyncio.run(
        telegram_bot_service.handle_update({"message": {"chat": {"id": "55504"}, "text": "/sos Rome"}})
    )
    assert sos_res["status"] == "ok" and sos_res["action"] == "sos"
    sos_text = telegram_bot_service.client.simulated_messages[-1]["text"]
    for snippet in ("112", "118", "שגרירות", "חב״ד", "Aiuto!"):
        assert snippet in sos_text

    on_res = asyncio.run(
        telegram_bot_service.handle_update({"message": {"chat": {"id": "55504"}, "text": "/morning on Rome"}})
    )
    assert on_res["status"] == "ok" and on_res["enabled"] is True and "/" in on_res["date"]
    assert "תדריך בוקר" in telegram_bot_service.client.simulated_messages[-1]["text"]

    bcast = client.post("/api/v1/telegram/send-morning-briefings", json={"destination": "רומא"})
    assert bcast.status_code == 200 and bcast.json()["sent"] == 1

    monkeypatch.setattr(settings, "TELEGRAM_WEBHOOK_SECRET", "top-secret")
    assert client.post("/api/v1/telegram/send-morning-briefings", json={}).status_code == 403

    off_res = asyncio.run(
        telegram_bot_service.handle_update({"message": {"chat": {"id": "55504"}, "text": "/morning off"}})
    )
    assert off_res["status"] == "ok" and off_res["enabled"] is False
