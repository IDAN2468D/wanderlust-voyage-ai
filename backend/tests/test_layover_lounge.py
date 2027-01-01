"""Offline unit, API, MCP, privacy, and Telegram tests for Agent #38 (layover-lounge-optimizer)."""
from __future__ import annotations

import ast
import asyncio
import importlib.util
import json
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.layover_routes import router as layover_router
from app.api.layover_schemas import LayoverOptimizeRequest
from app.mcp.travel_mcp_server import optimize_airport_layover_and_lounges
from app.tools.airport_lounge_data import AIRPORT_HUBS
from app.tools.layover_lounge_tools import (
    convert_guest_fee, format_lounge_telegram_message, optimize_layover_and_lounges,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
HAS_SQLALCHEMY = importlib.util.find_spec("sqlalchemy") is not None


def _load_layover_handler():
    """Load layover_handler.py directly without triggering app.bot.__init__ DB imports."""
    path = REPO_ROOT / "backend" / "app" / "bot" / "layover_handler.py"
    spec = importlib.util.spec_from_file_location("_layover_handler_mod", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _StubTelegramClient:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []
        self.simulated_messages: list[dict] = []
        self.is_configured = False

    async def send_message(self, chat_id: str, text: str, reply_markup=None):
        self.sent.append((str(chat_id), text))
        self.simulated_messages.append({"chat_id": str(chat_id), "text": text})
        return {"ok": True}


def _make_client() -> TestClient:
    app = FastAPI()
    app.include_router(layover_router, prefix="/api")
    return TestClient(app)


def test_dataset_covers_tlv_plus_20_global_hubs():
    expected = {
        "TLV", "DXB", "ATH", "FCO", "FRA", "LHR", "CDG", "AMS", "IST", "MAD",
        "ZRH", "VIE", "MUC", "JFK", "EWR", "BKK", "HND", "NRT", "SIN", "AUH", "LCA",
    }
    assert len(AIRPORT_HUBS) == 21 and expected.issubset(AIRPORT_HUBS.keys())


def test_tlv_t3_israeli_credit_card_matching_and_kosher():
    res = optimize_layover_and_lounges({
        "airport_code": "TLV", "layover_hours": 3.0,
        "card_programs": ["amex_platinum", "priority_pass", "max_executive"], "currency": "ILS",
    })
    assert res.airport_code == "TLV" and res.fallback_used is False and res.eligible_lounges_count >= 3
    names = [l.name for l in res.lounges if l.eligible]
    assert any("Dan Lounge B" in n for n in names) and any("Dan Lounge C" in n for n in names)
    assert all(l.guest_fee.ils > 0 and "₪" in l.guest_fee.display_formatted for l in res.lounges)
    assert any(l.kosher_friendly for l in res.lounges)


def test_privacy_rejects_raw_credit_card_numbers():
    assert not ({"card_number", "pan", "cvv", "expiry"} & set(LayoverOptimizeRequest.model_fields))
    with pytest.raises(ValidationError):
        LayoverOptimizeRequest(airport_code="TLV", layover_hours=3.0, card_programs=["4580 1234 5678 9012"])


def test_short_fra_layover_stay_in_airport():
    res = optimize_layover_and_lounges({"airport_code": "FRA", "layover_hours": 3.0, "card_programs": ["priority_pass"]})
    assert res.verdict == "stay_in_airport" and res.net_city_minutes == 0
    assert any(s.category == "lounge" for s in res.micro_itinerary)
    assert "אל תצאו" in res.micro_itinerary[0].detail_he


def test_borderline_under_4_5h_stays_in_airport():
    res = optimize_layover_and_lounges({"airport_code": "LCA", "layover_hours": 4.2, "card_programs": ["diners_club"]})
    assert res.verdict == "stay_in_airport"


@pytest.mark.parametrize("hub_code", ["DXB", "ATH"])
def test_long_8h_layover_safe_city_excursion(hub_code: str):
    res = optimize_layover_and_lounges({
        "airport_code": hub_code, "layover_hours": 8.0, "arrival_time_hhmm": "09:00",
        "travel_date": "2026-10-15", "card_programs": ["priority_pass", "amex_platinum"], "currency": "USD",
    })
    assert res.verdict == "safe_city_excursion" and res.net_city_minutes >= 90
    assert res.date_formatted == "15/10/2026" and len(res.micro_itinerary) >= 5
    assert any(s.category == "city" for s in res.micro_itinerary)
    assert any(s.category == "luggage" for s in res.micro_itinerary)
    assert ":" in res.return_cutoff_hhmm and res.luggage_storage_he and res.duty_free_tips


def test_unknown_iata_graceful_offline_fallback():
    res = optimize_layover_and_lounges({"airport_code": "ZZZ", "layover_hours": 6.0, "card_programs": ["priority_pass"]})
    assert res.fallback_used is True and res.source_mode == "fallback_default"
    assert res.eligible_lounges_count >= 1


def test_multi_currency_guest_fee_conversion():
    ils, usd, eur = convert_guest_fee(40.0, "ILS"), convert_guest_fee(40.0, "USD"), convert_guest_fee(40.0, "EUR")
    assert ils.ils == 148.0 and "₪" in ils.display_formatted
    assert usd.usd == 40.0 and "$" in usd.display_formatted
    assert eur.eur == 36.8 and "€" in eur.display_formatted


def test_fastapi_layover_endpoints():
    client = _make_client()
    r = client.post("/api/v1/layover/optimize", json={
        "airport_code": "LHR", "layover_hours": 7.5,
        "card_programs": ["amex_platinum", "priority_pass"], "currency": "EUR",
    })
    assert r.status_code == 200 and r.json()["verdict"] == "safe_city_excursion"
    assert "€" in r.json()["lounges"][0]["guest_fee"]["display_formatted"]
    bad = client.post("/api/v1/layover/optimize", json={
        "airport_code": "TLV", "layover_hours": 3.0, "card_programs": ["4580123456789012"],
    })
    assert bad.status_code == 422
    meta = client.get("/api/v1/layover/meta")
    assert meta.status_code == 200 and meta.json()["hubs_count"] == 21 and meta.json()["privacy_first"] is True


def test_mcp_tool_registered_and_returns_valid_json():
    data = json.loads(optimize_airport_layover_and_lounges(
        airport_code="DXB", layover_hours=8.0, card_programs=["priority_pass"], currency="ILS",
    ))
    assert data["airport_code"] == "DXB" and data["verdict"] == "safe_city_excursion" and data["eligible_lounges_count"] >= 1


def test_telegram_lounge_command_handler_and_wiring():
    handler = _load_layover_handler()
    stub = _StubTelegramClient()
    res = asyncio.run(handler.handle_lounge_command(stub, "42", "LHR"))
    assert res["status"] == "ok" and res["airport_code"] == "LHR" and "לונדון הית׳רו" in stub.sent[0][1]
    res_dxb = asyncio.run(handler.handle_lounge_command(stub, "42", "DXB 8"))
    assert res_dxb["verdict"] == "safe_city_excursion"
    assert asyncio.run(handler.handle_lounge_command(stub, "42", ""))["status"] == "invalid_arg"
    tg_src = (REPO_ROOT / "backend" / "app" / "bot" / "telegram_service.py").read_text(encoding="utf-8")
    assert 'cmd == "/lounge"' in tg_src and "handle_lounge_command" in tg_src
    if HAS_SQLALCHEMY:
        from app.bot.telegram_service import TelegramVacationBotService
        routed = asyncio.run(TelegramVacationBotService(client=stub)._route_text_query("99", "/lounge DXB 8"))
        assert routed["status"] == "ok" and routed["action"] == "lounge"


def test_orchestrator_sse_stage_and_agent_hook():
    orch_src = (REPO_ROOT / "backend" / "app" / "agents" / "orchestrator.py").read_text(encoding="utf-8")
    assert "[STAGE: LAYOVER_LOUNGE]" in orch_src and "def layover_lounge_agent(" in orch_src
    main_src = (REPO_ROOT / "backend" / "app" / "main.py").read_text(encoding="utf-8")
    assert "layover_router" in main_src
    tree = ast.parse((REPO_ROOT / "backend" / "app" / "mcp" / "travel_mcp_server.py").read_text(encoding="utf-8"))
    assert "optimize_airport_layover_and_lounges" in [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    msg = format_lounge_telegram_message(optimize_layover_and_lounges({"airport_code": "TLV", "layover_hours": 3.0}))
    assert "TLV" in msg and "טרקלינים" in msg
