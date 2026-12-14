"""
Sprint 12 (V12.0): Telegram-to-Email Vacation Bot (Agent #33) Test Suite.
Covers bilingual HE/EN query parsing, Telegram commands & free-text search,
inline callbacks (email/watch), SQLite subscriber persistence, and all 4 FastAPI endpoints.
Runs 100% offline with zero external network calls.
"""
import asyncio
from typing import Any, Dict, List

import pytest
from fastapi.testclient import TestClient

from app.bot import (
    build_package_inline_keyboard,
    parse_vacation_query,
    render_package_email_html,
    render_telegram_package_card,
    telegram_bot_service,
)
from app.core.config import settings
from app.db.database import get_db_session
from app.db.models import TelegramSubscriberModel
from app.main import app
from app.services.email_service import email_service

client = TestClient(app)


@pytest.fixture(autouse=True)
def offline_telegram_and_clean_db(monkeypatch):
    """Ensure every test runs offline in simulation mode with a clean telegram_subscribers table."""
    monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", "")
    monkeypatch.setattr(settings, "TELEGRAM_WEBHOOK_SECRET", "")
    monkeypatch.setattr(settings, "TELEGRAM_DEFAULT_CHAT_ID", "")
    monkeypatch.setattr(settings, "TELEGRAM_DEFAULT_EMAIL", "")
    telegram_bot_service.client._token_override = None
    telegram_bot_service.client.simulated_messages.clear()
    telegram_bot_service.client.simulated_callbacks.clear()

    with get_db_session() as db:
        db.query(TelegramSubscriberModel).delete()
        db.commit()

    yield


def test_query_parser_hebrew_and_english():
    """Verify Hebrew & English query parsing: budget cap, kosher/shabbat, vibes, and cleaned query."""
    he_parsed = parse_vacation_query("בודפשט עד 4000 כשר")
    assert he_parsed.max_price_ils == 4000.0
    assert he_parsed.kosher_requested is True
    assert he_parsed.shabbat_only is True
    assert "KOSHER_FRIENDLY" in he_parsed.vibe_tags
    assert "בודפשט" in he_parsed.cleaned_query
    assert "4000" not in he_parsed.cleaned_query

    en_parsed = parse_vacation_query("Romantic alpine spa under 4,500 shabbat")
    assert en_parsed.max_price_ils == 4500.0
    assert en_parsed.shabbat_only is True
    assert en_parsed.kosher_requested is False
    assert {"ROMANTIC", "WELLNESS_SPA", "SNOW_ALPINE", "KOSHER_FRIENDLY"}.issubset(set(en_parsed.vibe_tags))
    assert "4,500" not in en_parsed.cleaned_query

    lt_parsed = parse_vacation_query("Athens beach <= 3200")
    assert lt_parsed.max_price_ils == 3200.0
    assert "BEACH_LUXURY" in lt_parsed.vibe_tags


def test_renderers_telegram_card_keyboard_and_rtl_email():
    """Verify Telegram RTL card, 3-button inline keyboard, and RTL HTML email rendering."""
    pkg = {
        "package_id": "PKG-BUD-SPA-WINTER",
        "destination_he": "בודפשט",
        "country_he": "הונגריה",
        "title_he": "ספא תרמי וחורף רומנטי",
        "hotel_name": "Four Seasons Gresham",
        "description_he": "חבילת חורף מפנקת עם מרחצאות.",
        "star_rating": 5,
        "duration_nights": 4,
        "flight_hours_from_tlv": 3.5,
        "price_ils": 3890,
        "shabbat_friendly": True,
    }
    card = render_telegram_package_card(pkg)
    assert "בודפשט" in card
    assert "PKG-BUD-SPA-WINTER" in card
    assert "₪3,890" in card
    assert "כשר וידידותי לשבת" in card

    kb = build_package_inline_keyboard(pkg, "https://wanderlust.example.com")
    buttons = [btn for row in kb["inline_keyboard"] for btn in row]
    assert len(buttons) == 5
    assert buttons[0]["callback_data"] == "email:PKG-BUD-SPA-WINTER"
    assert buttons[1]["callback_data"] == "watch:PKG-BUD-SPA-WINTER"
    assert buttons[2]["callback_data"] == "cal:PKG-BUD-SPA-WINTER"
    assert "google.com/maps/search" in buttons[3]["url"]
    assert buttons[4]["url"] == "https://wanderlust.example.com/discover?package=PKG-BUD-SPA-WINTER"

    email_html = render_package_email_html(pkg, "https://wanderlust.example.com")
    assert "dir='rtl'" in email_html
    assert "בודפשט" in email_html
    assert "₪3,890" in email_html
    assert "https://wanderlust.example.com/discover?package=PKG-BUD-SPA-WINTER" in email_html


def test_telegram_commands_and_free_text_search():
    """Verify /start, /help, /setemail, /alerts on|off, /search, /deals, and free-text search."""
    chat_id = "100200300"

    # /start & /help
    start_res = asyncio.run(
        telegram_bot_service.handle_update(
            {"message": {"chat": {"id": chat_id}, "from": {"username": "dani"}, "text": "/start"}}
        )
    )
    assert start_res["status"] == "ok"
    assert start_res["action"] == "help"
    assert "/search" in telegram_bot_service.client.simulated_messages[-1]["text"]

    help_res = asyncio.run(
        telegram_bot_service.handle_update(
            {"message": {"chat": {"id": chat_id}, "from": {"username": "dani"}, "text": "/help"}}
        )
    )
    assert help_res["status"] == "ok"
    assert help_res["action"] == "help"

    # /setemail invalid + valid
    bad_email = asyncio.run(
        telegram_bot_service.handle_update(
            {"message": {"chat": {"id": chat_id}, "text": "/setemail not-an-email"}}
        )
    )
    assert bad_email["status"] == "invalid_email"

    good_email = asyncio.run(
        telegram_bot_service.handle_update(
            {"message": {"chat": {"id": chat_id}, "text": "/setemail traveler@example.com"}}
        )
    )
    assert good_email["status"] == "ok"
    assert good_email["email"] == "traveler@example.com"

    # /alerts off & /alerts on & invalid arg
    alerts_bad = asyncio.run(
        telegram_bot_service.handle_update(
            {"message": {"chat": {"id": chat_id}, "text": "/alerts maybe"}}
        )
    )
    assert alerts_bad["status"] == "invalid_arg"

    alerts_off = asyncio.run(
        telegram_bot_service.handle_update(
            {"message": {"chat": {"id": chat_id}, "text": "/alerts off"}}
        )
    )
    assert alerts_off["status"] == "ok"
    assert alerts_off["alerts_enabled"] is False

    alerts_on = asyncio.run(
        telegram_bot_service.handle_update(
            {"message": {"chat": {"id": chat_id}, "text": "/alerts on"}}
        )
    )
    assert alerts_on["status"] == "ok"
    assert alerts_on["alerts_enabled"] is True

    # Verify DB persistence
    with get_db_session() as db:
        sub = db.query(TelegramSubscriberModel).filter_by(chat_id=chat_id).first()
        assert sub is not None
        assert sub.email == "traveler@example.com"
        assert sub.alerts_enabled is True

    # /search Hebrew query with budget + kosher
    search_res = asyncio.run(
        telegram_bot_service.handle_update(
            {"message": {"chat": {"id": chat_id}, "text": "/search בודפשט עד 4500 כשר"}}
        )
    )
    assert search_res["status"] == "ok"
    assert search_res["action"] == "search"
    assert search_res["parsed"]["max_price_ils"] == 4500.0
    assert search_res["parsed"]["shabbat_only"] is True
    assert 1 <= search_res["sent_count"] <= 3
    last_card = telegram_bot_service.client.simulated_messages[-1]
    assert last_card["reply_markup"] is not None

    # /deals
    deals_res = asyncio.run(
        telegram_bot_service.handle_update(
            {"message": {"chat": {"id": chat_id}, "text": "/deals"}}
        )
    )
    assert deals_res["status"] == "ok"
    assert deals_res["action"] == "deals"
    assert deals_res["sent_count"] == 3

    # Free-text search without /search prefix
    free_res = asyncio.run(
        telegram_bot_service.handle_update(
            {"message": {"chat": {"id": chat_id}, "text": "ספא רומנטי עד 5000"}}
        )
    )
    assert free_res["status"] == "ok"
    assert free_res["action"] == "search"
    assert free_res["sent_count"] >= 1


def test_inline_callbacks_email_and_watch(monkeypatch):
    """Verify email:<package_id> dispatches RTL HTML email safely and watch:<package_id> enables alerts."""
    chat_id = "555666777"
    pkg_id = "PKG-BUD-SPA-WINTER"
    dispatched: List[Dict[str, Any]] = []

    async def fake_send_email(to_email: str, subject: str, html_content: str, **kwargs):
        dispatched.append({"to_email": to_email, "subject": subject, "html_content": html_content})
        return {"status": "simulated", "id": "sim_tg_email_001", "to": to_email}

    monkeypatch.setattr(email_service, "send_email", fake_send_email)

    # 1. Callback email:<id> without saved email -> missing_email
    missing_res = asyncio.run(
        telegram_bot_service.handle_update(
            {
                "callback_query": {
                    "id": "cb_1",
                    "from": {"id": int(chat_id), "username": "noa"},
                    "message": {"chat": {"id": int(chat_id)}},
                    "data": f"email:{pkg_id}",
                }
            }
        )
    )
    assert missing_res["status"] == "missing_email"
    assert len(dispatched) == 0

    # 2. Save email via /setemail, disable alerts via /alerts off
    asyncio.run(
        telegram_bot_service.handle_update(
            {"message": {"chat": {"id": chat_id}, "text": "/setemail noa@wanderlust.ai"}}
        )
    )
    asyncio.run(
        telegram_bot_service.handle_update(
            {"message": {"chat": {"id": chat_id}, "text": "/alerts off"}}
        )
    )

    # 3. Callback email:<id> now dispatches RTL HTML email
    ok_email_res = asyncio.run(
        telegram_bot_service.handle_update(
            {
                "callback_query": {
                    "id": "cb_2",
                    "from": {"id": int(chat_id), "username": "noa"},
                    "message": {"chat": {"id": int(chat_id)}},
                    "data": f"email:{pkg_id}",
                }
            }
        )
    )
    assert ok_email_res["status"] == "ok"
    assert ok_email_res["email"] == "noa@wanderlust.ai"
    assert len(dispatched) == 1
    assert dispatched[0]["to_email"] == "noa@wanderlust.ai"
    assert "dir='rtl'" in dispatched[0]["html_content"]
    assert pkg_id in dispatched[0]["html_content"]
    assert len(telegram_bot_service.client.simulated_callbacks) >= 2

    # 4. Callback watch:<id> re-enables alerts in DB
    watch_res = asyncio.run(
        telegram_bot_service.handle_update(
            {
                "callback_query": {
                    "id": "cb_3",
                    "from": {"id": int(chat_id), "username": "noa"},
                    "message": {"chat": {"id": int(chat_id)}},
                    "data": f"watch:{pkg_id}",
                }
            }
        )
    )
    assert watch_res["status"] == "ok"
    assert watch_res["alerts_enabled"] is True
    with get_db_session() as db:
        sub = db.query(TelegramSubscriberModel).filter_by(chat_id=chat_id).first()
        assert sub is not None
        assert sub.alerts_enabled is True


def test_fastapi_telegram_endpoints(monkeypatch):
    """Verify all 4 FastAPI Telegram endpoints: status, webhook (with/without secret), send-vacation, broadcast-deals."""
    dispatched: List[Dict[str, Any]] = []

    async def fake_send_email(to_email: str, subject: str, html_content: str, **kwargs):
        dispatched.append({"to_email": to_email, "subject": subject, "html_content": html_content})
        return {"status": "simulated", "id": "sim_api_email_001", "to": to_email}

    monkeypatch.setattr(email_service, "send_email", fake_send_email)

    # 1. GET /api/telegram/status
    status_resp = client.get("/api/telegram/status")
    assert status_resp.status_code == 200
    status_data = status_resp.json()
    assert status_data["status"] == "READY"
    assert status_data["agent"] == "TelegramVacationRelayAgent (#33)"
    assert status_data["mode"] == "simulated"
    assert status_data["subscribers_total"] == 0

    # 2. POST /api/telegram/webhook with secret validation (403 on missing/wrong, 200 on valid)
    monkeypatch.setattr(settings, "TELEGRAM_WEBHOOK_SECRET", "super-secret-token-123")
    update_payload = {
        "message": {
            "chat": {"id": 888999},
            "from": {"username": "avi"},
            "text": "/setemail avi@example.com",
        }
    }

    no_hdr = client.post("/api/telegram/webhook", json=update_payload)
    assert no_hdr.status_code == 403

    bad_hdr = client.post(
        "/api/telegram/webhook",
        json=update_payload,
        headers={"X-Telegram-Bot-Api-Secret-Token": "wrong-secret"},
    )
    assert bad_hdr.status_code == 403

    good_hdr = client.post(
        "/api/telegram/webhook",
        json=update_payload,
        headers={"X-Telegram-Bot-Api-Secret-Token": "super-secret-token-123"},
    )
    assert good_hdr.status_code == 200
    assert good_hdr.json()["status"] == "ok"
    assert good_hdr.json()["email"] == "avi@example.com"

    # 3. POST /api/telegram/send-vacation (error when chat_id missing, success with also_send_email=True)
    missing_chat_resp = client.post("/api/telegram/send-vacation", json={"query": "בודפשט"})
    assert missing_chat_resp.status_code == 400

    send_resp = client.post(
        "/api/telegram/send-vacation",
        json={
            "chat_id": "888999",
            "package_id": "PKG-BUD-SPA-WINTER",
            "also_send_email": True,
            "email": "vip@wanderlust.ai",
        },
    )
    assert send_resp.status_code == 200
    send_data = send_resp.json()
    assert send_data["status"] == "ok"
    assert send_data["sent_count"] == 1
    assert send_data["packages"] == ["PKG-BUD-SPA-WINTER"]
    assert send_data["email_result"]["status"] == "simulated"
    assert len(dispatched) == 1
    assert dispatched[0]["to_email"] == "vip@wanderlust.ai"

    # 4. POST /api/telegram/broadcast-deals (targets only subscribers with alerts_enabled=True)
    # Add a second subscriber with alerts OFF
    client.post(
        "/api/telegram/webhook",
        json={"message": {"chat": {"id": 777111}, "text": "/alerts off"}},
        headers={"X-Telegram-Bot-Api-Secret-Token": "super-secret-token-123"},
    )

    bc_resp = client.post("/api/telegram/broadcast-deals", json={"limit": 2})
    assert bc_resp.status_code == 200
    bc_data = bc_resp.json()
    assert bc_data["status"] == "ok"
    assert bc_data["subscribers_targeted"] == 1
    assert bc_data["messages_sent"] == 2
    assert bc_data["packages_per_subscriber"] == 2

    with get_db_session() as db:
        active_sub = db.query(TelegramSubscriberModel).filter_by(chat_id="888999").first()
        inactive_sub = db.query(TelegramSubscriberModel).filter_by(chat_id="777111").first()
        assert active_sub is not None and active_sub.last_digest_at is not None
        assert inactive_sub is not None and inactive_sub.last_digest_at is None
