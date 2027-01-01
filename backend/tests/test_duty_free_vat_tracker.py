"""Offline test suite for Agent #52 — Smart Duty-Free, VAT Refund & Customs Tracker."""

from __future__ import annotations

import asyncio
import importlib.util
import json
import pathlib
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.vat_tracker_routes import router as vat_router
from app.api.vat_tracker_schemas import ShoppingReceiptItem, VatTrackerRequest
from app.mcp.travel_mcp_server import calculate_duty_free_vat_refund
from app.tools.duty_free_vat_tools import (
    calculate_vat_and_customs, clear_trip_ledger,
    fetch_fx_rates_sync, summarize_vat_for_orchestrator,
)
from app.tools.vat_rules_data import DISCLAIMER_HE, OFFLINE_FX_PER_USD, VAT_RULES_BY_COUNTRY

# Load handler directly so tests run even when optional sqlalchemy is absent (app.bot.__init__).
_HANDLER_PATH = pathlib.Path(__file__).resolve().parents[1] / "app" / "bot" / "handlers" / "vat_tracker_handler.py"
_SPEC = importlib.util.spec_from_file_location("vat_tracker_handler_mod", _HANDLER_PATH)
assert _SPEC and _SPEC.loader
vat_handler = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(vat_handler)


class _StubBotClient:
    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []
        self.callbacks: list[dict[str, Any]] = []

    async def send_message(self, chat_id: Any, text: str, reply_markup: Any = None) -> dict[str, Any]:
        self.sent.append({"chat_id": str(chat_id), "text": text, "reply_markup": reply_markup})
        return {"ok": True}

    async def answer_callback_query(self, cb_id: str, text: str = "", show_alert: bool = False) -> dict[str, Any]:
        self.callbacks.append({"cb_id": cb_id, "text": text, "show_alert": show_alert})
        return {"ok": True}


def _make_client() -> TestClient:
    app = FastAPI()
    app.include_router(vat_router, prefix="/api")
    return TestClient(app)


def test_top_20_country_vat_rules_present() -> None:
    assert len(VAT_RULES_BY_COUNTRY) >= 20
    for cc in ("IT", "FR", "DE", "ES", "JP", "GB", "AE", "TH", "US", "GR", "NL"):
        assert cc in VAT_RULES_BY_COUNTRY
    assert VAT_RULES_BY_COUNTRY["IT"].min_threshold_local == 70.01
    assert VAT_RULES_BY_COUNTRY["FR"].min_threshold_local == 100.01
    assert VAT_RULES_BY_COUNTRY["JP"].min_threshold_local == 5000.0
    assert VAT_RULES_BY_COUNTRY["GB"].vat_refund_available is False


def test_italy_two_receipts_red_channel_and_refund() -> None:
    req = VatTrackerRequest(
        trip_id="it-demo-1", travelers_count=1,
        receipts=[
            ShoppingReceiptItem(merchant="Gucci", country_code="it", amount_local=160, currency="EUR", purchase_date="15/10/2026"),
            ShoppingReceiptItem(merchant="Zara", country_code="IT", amount_local=80, currency="EUR", purchase_date="16/10/2026"),
        ],
    )
    resp = calculate_vat_and_customs(req, allow_live_fx=False)
    assert all(r.vat_eligible for r in resp.receipt_results)
    assert resp.total_estimated_vat_refund_ils > 0
    assert resp.customs_allowance_usd == 200.0 and resp.total_spend_usd > 200.0
    assert resp.customs_status == "RED_CHANNEL_DECLARE"
    assert resp.disclaimer_he == DISCLAIMER_HE and resp.fallback_used is True


def test_japan_and_uk_vat_eligibility() -> None:
    req = VatTrackerRequest(
        trip_id="jp-gb-test", travelers_count=2,
        receipts=[
            ShoppingReceiptItem(merchant="Uniqlo", country_code="JP", amount_local=6000, currency="JPY", purchase_date="10/11/2026"),
            ShoppingReceiptItem(merchant="Lawson", country_code="JP", amount_local=2000, currency="JPY", purchase_date="10/11/2026"),
            ShoppingReceiptItem(merchant="Harrods", country_code="GB", amount_local=100, currency="GBP", purchase_date="12/11/2026"),
        ],
    )
    resp = calculate_vat_and_customs(req, allow_live_fx=False)
    assert resp.receipt_results[0].vat_eligible is True
    assert resp.receipt_results[1].vat_eligible is False
    assert resp.receipt_results[2].vat_eligible is False and resp.receipt_results[2].estimated_net_refund_ils == 0.0
    assert resp.customs_allowance_usd == 400.0 and resp.customs_status == "GREEN_CHANNEL_SAFE"


def test_customs_status_approaching_limit_boundary() -> None:
    req = VatTrackerRequest(
        trip_id="approaching-test", travelers_count=1,
        receipts=[ShoppingReceiptItem(merchant="DutyFree", country_code="US", amount_local=170.0, currency="USD", purchase_date="01/05/2026")],
    )
    assert calculate_vat_and_customs(req, allow_live_fx=False).customs_status == "APPROACHING_LIMIT"


def test_privacy_rejects_extra_pii_fields() -> None:
    with pytest.raises(ValidationError):
        ShoppingReceiptItem.model_validate({
            "merchant": "Shop", "country_code": "IT", "amount_local": 100.0,
            "currency": "EUR", "purchase_date": "15/10/2026", "card_number": "4580-1234-5678-9012",
        })


def test_offline_fx_fallback_on_network_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.setattr(httpx.Client, "get", lambda *a, **kw: (_ for _ in ()).throw(httpx.ConnectError("offline")))
    rates, fallback = fetch_fx_rates_sync(allow_live=True, timeout_sec=0.2)
    assert fallback is True and rates == OFFLINE_FX_PER_USD


def test_api_calculate_get_and_append_receipt() -> None:
    trip_id = "api-vat-trip-1"
    clear_trip_ledger(trip_id)
    client = _make_client()
    payload = {
        "trip_id": trip_id, "travelers_count": 1,
        "receipts": [{"merchant": "Prada", "country_code": "IT", "amount_local": 160, "currency": "EUR", "purchase_date": "15/10/2026"}],
    }
    res_post = client.post("/api/v1/shopping/vat-tracker/calculate", json=payload)
    assert res_post.status_code == 200
    body = res_post.json()
    assert body["trip_id"] == trip_id and body["total_estimated_vat_refund_ils"] > 0 and body["disclaimer_he"]
    assert client.get(f"/api/v1/shopping/vat-tracker/{trip_id}").json()["total_spend_usd"] == body["total_spend_usd"]
    res_add = client.post(
        f"/api/v1/shopping/vat-tracker/{trip_id}/receipt",
        json={"merchant": "Furla", "country_code": "IT", "amount_local": 80, "currency": "EUR", "purchase_date": "16/10/2026"},
    )
    assert res_add.status_code == 200 and res_add.json()["customs_status"] == "RED_CHANNEL_DECLARE"
    assert client.get("/api/v1/shopping/vat-tracker/missing-trip-xyz").status_code == 404
    clear_trip_ledger(trip_id)


def test_mcp_tool_and_orchestrator_telemetry() -> None:
    data = json.loads(calculate_duty_free_vat_refund(
        trip_id="mcp-trip",
        receipts=[{"merchant": "Galeries Lafayette", "country_code": "FR", "amount_local": 150, "currency": "EUR", "purchase_date": "20/08/2026"}],
        travelers_count=1,
    ))
    assert data["receipt_results"][0]["vat_eligible"] is True and data["fallback_used"] is True and data["disclaimer_he"]
    stage = summarize_vat_for_orchestrator("Rome, Italy", estimated_spend_usd=320.0, travelers=1)
    assert stage["stage"] == "VAT_CUSTOMS_TRACKER" and stage["customs_status"] == "RED_CHANNEL_DECLARE"


def test_telegram_vat_command_and_receipt_hook() -> None:
    bot, chat_id = _StubBotClient(), "998877"
    clear_trip_ledger(f"tg-{chat_id}")

    async def _run() -> None:
        assert (await vat_handler.handle_vat_command(bot, chat_id, ""))["status"] == "empty"
        add_res = await vat_handler.handle_vat_command(bot, chat_id, "IT 160 EUR Zara")
        assert add_res["status"] == "ok" and add_res["action"] == "vat_add" and "⚠️" in bot.sent[-1]["text"]

        markup = vat_handler.build_receipt_vat_markup(
            {"merchant_name": "Rinascente", "total": 90.0, "original_currency": "EUR", "receipt_date": "15/10/2026"}, chat_id
        )
        assert markup is not None
        cb_data = markup["inline_keyboard"][0][0]["callback_data"]
        assert cb_data.startswith("add_vat:")
        hook_res = await vat_handler.handle_add_vat_callback(bot, "cb-1", chat_id, cb_data)
        assert hook_res["status"] == "ok" and hook_res["customs_status"] == "RED_CHANNEL_DECLARE"
        assert (await vat_handler.handle_vat_command(bot, chat_id, "reset"))["action"] == "vat_reset"

    asyncio.run(_run())
    clear_trip_ledger(f"tg-{chat_id}")
