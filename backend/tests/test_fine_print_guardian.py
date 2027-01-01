"""Offline pytest suite for Booking Fine-Print & Free-Cancellation Guardian (Agent #53)."""

from __future__ import annotations

import ast
import asyncio
import importlib
import importlib.util
import json
import pathlib
import sys
import types
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.fine_print_routes import router as fine_print_router
from app.api.fine_print_schemas import DISCLAIMER_HE, FinePrintAuditRequest
from app.tools.fine_print_guardian_tools import audit_booking_fine_print, scrub_pii, validate_upload_bytes
from app.tools.vat_rules_data import OFFLINE_FX_PER_USD

HAS_SQLALCHEMY = importlib.util.find_spec("sqlalchemy") is not None


class _FakeTelegramClient:
    def __init__(self) -> None:
        self.messages: list[dict[str, Any]] = []
        self.callbacks: list[dict[str, Any]] = []

    async def send_message(self, chat_id: Any, text: str, reply_markup: Any = None, **_: Any) -> dict[str, Any]:
        rec = {"chat_id": str(chat_id), "text": text, "reply_markup": reply_markup}
        self.messages.append(rec)
        return {"ok": True, **rec}

    async def answer_callback_query(self, cb_id: str, text: str = "", show_alert: bool = False) -> dict[str, Any]:
        rec = {"cb_id": cb_id, "text": text, "show_alert": show_alert}
        self.callbacks.append(rec)
        return {"ok": True, **rec}


def _load_handler(monkeypatch: pytest.MonkeyPatch):
    if HAS_SQLALCHEMY:
        mod = importlib.import_module("app.bot.handlers.fine_print_handler")
        mod._REMINDERS.clear()
        return mod
    bot_pkg = types.ModuleType("app.bot")
    bot_pkg.__path__ = [str(BACKEND_DIR / "app" / "bot")]
    handlers_pkg = types.ModuleType("app.bot.handlers")
    handlers_pkg.__path__ = [str(BACKEND_DIR / "app" / "bot" / "handlers")]
    monkeypatch.setitem(sys.modules, "app.bot", bot_pkg)
    monkeypatch.setitem(sys.modules, "app.bot.handlers", handlers_pkg)
    sys.modules.pop("app.bot.handlers.fine_print_handler", None)
    mod = importlib.import_module("app.bot.handlers.fine_print_handler")
    mod._REMINDERS.clear()
    return mod


def test_rome_city_tax_and_t48_deadline_offline():
    req = FinePrintAuditRequest(
        booking_type="hotel",
        raw_text="City tax EUR 6 per person per night. Free cancellation until 10/06/2027 23:59.",
        nights_or_days=3,
        travelers=2,
        currency="EUR",
    )
    resp = audit_booking_fine_print(req, allow_live_ai=False)
    expected_ils = round((36.0 / OFFLINE_FX_PER_USD["EUR"]) * OFFLINE_FX_PER_USD["ILS"], 2)
    assert resp.fallback_used is True and resp.is_non_refundable is False
    assert resp.free_cancellation_deadline == "10/06/2027 23:59"
    assert resp.reminder_t48_date == "08/06/2027 23:59"
    assert len(resp.hidden_fees) == 1 and resp.hidden_fees[0].amount_local == 36.0
    assert resp.hidden_fees[0].amount_ils == expected_ils
    assert resp.total_hidden_fees_ils == expected_ils
    assert resp.disclaimer_he == DISCLAIMER_HE


def test_non_refundable_booking_and_risk_score():
    req = FinePrintAuditRequest(
        booking_type="hotel",
        raw_text="This reservation is Non-Refundable. Resort fee $40 per night paid at property desk.",
        nights_or_days=4,
        travelers=2,
        currency="USD",
    )
    resp = audit_booking_fine_print(req, allow_live_ai=False)
    assert resp.is_non_refundable is True
    assert resp.free_cancellation_deadline is None and resp.reminder_t48_date is None
    assert resp.risk_score >= 60
    assert any("Non-Refundable" in t for t in resp.traps_he)
    assert any(f.amount_local == 160.0 and f.currency == "USD" for f in resp.hidden_fees)


def test_car_rental_deposit_fuel_and_ztl_traps():
    req = FinePrintAuditRequest(
        booking_type="car_rental",
        raw_text="Security deposit EUR 800 pre-authorization. Excess EUR 1200 applies. Prepaid fuel policy. ZTL restrictions apply.",
        nights_or_days=5,
        travelers=2,
        currency="EUR",
    )
    resp = audit_booking_fine_print(req, allow_live_ai=False)
    assert any(f.paid_at == "card_hold" and f.amount_local == 800.0 for f in resp.hidden_fees)
    assert any(f.paid_at == "rental_counter" and f.amount_local == 1200.0 for f in resp.hidden_fees)
    assert any("Prepaid" in t for t in resp.traps_he)
    assert any("ZTL" in t for t in resp.traps_he)
    assert resp.risk_score >= 60


def test_pii_redaction_strips_card_passport_email_phone():
    dirty = (
        "Card 4580-1234-5678-9012, raw 4111111111111111, passport AB1234567, "
        "email guest@example.com, phone +972-50-123-4567. "
        "City tax EUR 5 per night. Free cancellation until 15/08/2027 18:00."
    )
    clean = scrub_pii(dirty)
    for leak in ("4580", "5678", "4111111111111111", "AB1234567", "guest@example.com", "123-4567"):
        assert leak not in clean
    assert "15/08/2027 18:00" in clean
    dumped = str(audit_booking_fine_print(FinePrintAuditRequest(raw_text=dirty), allow_live_ai=False).model_dump())
    for leak in ("4580", "4111111111111111", "AB1234567", "guest@example.com"):
        assert leak not in dumped


def test_request_schema_forbids_extra_fields():
    with pytest.raises(ValidationError):
        FinePrintAuditRequest(raw_text="Free cancellation until 10/06/2027 23:59", unexpected_field="x")  # type: ignore[call-arg]


def test_upload_magic_byte_and_size_validation():
    assert validate_upload_bytes(b"", "empty.pdf")[0] is False
    assert validate_upload_bytes(b"%PDF-1.4\nhello", "ok.pdf")[0] is True
    assert validate_upload_bytes(b"\xff\xd8\xff\xe0img", "ok.jpg")[3] == "image/jpeg"
    assert validate_upload_bytes(b"\x89PNG\r\n\x1a\nimg", "ok.png")[3] == "image/png"
    assert validate_upload_bytes(b"RIFF\x00\x00\x00\x00WEBP", "ok.webp")[3] == "image/webp"
    assert validate_upload_bytes(b"MZ\x00\x00spoof", "bad.pdf")[0] is False
    ok, code, _, _ = validate_upload_bytes(b"%PDF-" + b"x" * (5 * 1024 * 1024), "big.pdf")
    assert ok is False and code == 413


def test_fastapi_router_json_sse_and_main_mount():
    mini_app = FastAPI()
    mini_app.include_router(fine_print_router, prefix="/api")
    client = TestClient(mini_app)
    payload = {
        "booking_type": "hotel",
        "raw_text": "City tax EUR 6 per person per night. Free cancellation until 10/06/2027 23:59.",
        "nights_or_days": 3,
        "travelers": 2,
        "currency": "EUR",
    }
    res = client.post("/api/v1/bookings/fine-print-audit", json=payload)
    assert res.status_code == 200
    assert res.json()["free_cancellation_deadline"] == "10/06/2027 23:59"
    assert res.json()["reminder_t48_date"] == "08/06/2027 23:59"
    assert client.post("/api/v1/bookings/fine-print-audit", json={**payload, "extra_bad": 1}).status_code == 422

    sse = client.post("/api/v1/bookings/fine-print-audit?stream=true", json=payload)
    assert sse.status_code == 200 and "text/event-stream" in sse.headers["content-type"]
    assert '"stage": "FINE_PRINT_GUARDIAN"' in sse.text

    main_src = (BACKEND_DIR / "app" / "main.py").read_text(encoding="utf-8")
    assert "fine_print_router" in main_src and 'prefix="/api"' in main_src


def test_mcp_tool_33_registered_and_executes():
    mcp_src = (BACKEND_DIR / "app" / "mcp" / "travel_mcp_server.py").read_text(encoding="utf-8")
    tree = ast.parse(mcp_src)
    fn_node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "audit_booking_fine_print")
    ns: dict[str, Any] = {"mcp": types.SimpleNamespace(tool=lambda: (lambda f: f))}
    exec(compile(ast.Module(body=[fn_node], type_ignores=[]), "travel_mcp_server.py", "exec"), ns)
    raw = ns["audit_booking_fine_print"](
        raw_text="City tax EUR 6 per person per night. Free cancellation until 10/06/2027 23:59.",
        booking_type="hotel", nights_or_days=3, travelers=2, currency="EUR",
    )
    data = json.loads(raw)
    assert data["free_cancellation_deadline"] == "10/06/2027 23:59"
    assert data["reminder_t48_date"] == "08/06/2027 23:59" and data["total_hidden_fees_ils"] > 0


def test_telegram_fineprint_command_and_fp_rem_callback(monkeypatch: pytest.MonkeyPatch):
    handler = _load_handler(monkeypatch)
    client = _FakeTelegramClient()
    assert asyncio.run(handler.handle_fine_print_command(client, "5001", ""))["status"] == "usage"
    res = asyncio.run(handler.handle_fine_print_command(
        client, "5001", "City tax EUR 6 per person per night. Free cancellation until 10/06/2027 23:59.",
    ))
    token = res["reminder_token"]
    assert res["status"] == "ok" and token is not None
    assert client.messages[-1]["reply_markup"]["inline_keyboard"][0][0]["callback_data"] == f"fp_rem:{token}"
    assert asyncio.run(handler.handle_fine_print_callback(client, "cb1", "9999", f"fp_rem:{token}"))["status"] == "forbidden"
    ok1 = asyncio.run(handler.handle_fine_print_callback(client, "cb2", "5001", f"fp_rem:{token}"))
    ok2 = asyncio.run(handler.handle_fine_print_callback(client, "cb3", "5001", f"fp_rem:{token}"))
    assert ok1["status"] == "ok" and ok1["idempotent"] is False
    assert ok2["status"] == "ok" and ok2["idempotent"] is True
    assert handler.get_reminder_record(token)["confirmed"] is True
    for sent in client.messages:
        assert "<span" not in sent["text"] and "dir=" not in sent["text"]


def test_new_modules_loc_cap_and_no_disk_writes():
    for path in (
        BACKEND_DIR / "app" / "api" / "fine_print_schemas.py",
        BACKEND_DIR / "app" / "tools" / "fine_print_guardian_tools.py",
        BACKEND_DIR / "app" / "api" / "fine_print_routes.py",
        BACKEND_DIR / "app" / "bot" / "handlers" / "fine_print_handler.py",
    ):
        src = path.read_text(encoding="utf-8")
        assert len(src.splitlines()) <= 200, f"{path.name} exceeds 200 LOC"
        for node in ast.walk(ast.parse(src)):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "open":
                pytest.fail(f"{path.name} must not open files on disk")
