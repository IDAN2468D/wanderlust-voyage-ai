"""Offline tests for Agent #47 — Multi-City Open-Jaw & Rail-vs-Flight Optimizer."""

import asyncio
import importlib.util
import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
import httpx
import pytest
from pydantic import ValidationError

from app.api.multi_city_routes import router as multi_city_router
from app.api.multi_city_schemas import MultiCityRequest
from app.mcp.travel_mcp_server import optimize_multi_city_open_jaw_route as mcp_optimize
from app.tools.multi_city_route_tools import (
    allocate_nights, multi_city_route_agent, optimize_city_order_2opt, optimize_multi_city_open_jaw_route,
)

BACKEND_DIR = Path(__file__).resolve().parent.parent


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(multi_city_router, prefix="/api")
    return TestClient(app)


class _FakeBotClient:
    def __init__(self):
        self.messages = []

    async def send_message(self, chat_id, text, reply_markup=None):
        self.messages.append((chat_id, text))
        return {"ok": True}


def test_italy_open_jaw_rail_corridor():
    res = optimize_multi_city_open_jaw_route({
        "origin_iata": "TLV", "cities": ["Rome", "Florence", "Venice"], "start_date": "15/06/2027",
        "total_days": 9, "travelers": 2, "checked_bags": 1, "currency": "ILS", "prefer_rail": True,
    })
    assert res.ordered_cities == ["Rome", "Florence", "Venice"]
    assert res.open_jaw_inbound_iata == "FCO"
    assert res.open_jaw_outbound_iata == "VCE"
    assert res.recommended_strategy == "open_jaw_rail"
    assert res.savings_ils > 0
    assert res.end_date == "24/06/2027"
    assert res.fallback_used is True
    rec_legs = [lg for lg in res.legs if lg.recommended]
    assert len(rec_legs) == 2
    assert all(lg.mode == "high_speed_rail" for lg in rec_legs)
    assert all("Trenitalia" in lg.operator for lg in rec_legs)
    assert all(lg.rationale_he for lg in rec_legs)


def test_japan_shinkansen_and_2opt_ordering():
    # Pass scrambled order; 2-opt should eliminate Tokyo<->Osaka<->Kyoto backtracking
    ordered = optimize_city_order_2opt("TLV", ["Osaka", "Tokyo", "Kyoto"])
    assert ordered == ["Osaka", "Kyoto", "Tokyo"]
    res = optimize_multi_city_open_jaw_route({
        "origin_iata": "TLV", "cities": ["Tokyo", "Osaka", "Kyoto"], "start_date": "10/10/2027",
        "total_days": 10, "travelers": 2, "checked_bags": 2,
    })
    assert res.ordered_cities == ["Osaka", "Kyoto", "Tokyo"]
    assert res.open_jaw_inbound_iata == "KIX"
    assert res.open_jaw_outbound_iata == "HND"
    assert res.recommended_strategy == "open_jaw_rail"
    assert any("Shinkansen" in lg.operator for lg in res.legs if lg.recommended)


def test_door_to_door_buffer_invariant():
    res = optimize_multi_city_open_jaw_route({
        "cities": ["London", "Paris", "Amsterdam"],
        "start_date": "01/07/2027",
        "total_days": 8,
    })
    for leg in res.legs:
        if leg.mode == "internal_flight":
            assert leg.door_to_door_minutes == leg.transit_minutes + 150
        else:
            assert leg.door_to_door_minutes == leg.transit_minutes + 25


def test_checked_bags_fee_increases_flight_not_rail():
    no_bags = optimize_multi_city_open_jaw_route({
        "cities": ["Madrid", "Barcelona"],
        "start_date": "05/09/2027",
        "total_days": 6,
        "checked_bags": 0,
    })
    three_bags = optimize_multi_city_open_jaw_route({
        "cities": ["Madrid", "Barcelona"],
        "start_date": "05/09/2027",
        "total_days": 6,
        "checked_bags": 3,
    })
    f0 = next(lg for lg in no_bags.legs if lg.mode == "internal_flight")
    f3 = next(lg for lg in three_bags.legs if lg.mode == "internal_flight")
    r3 = next(lg for lg in three_bags.legs if lg.mode == "high_speed_rail")
    assert f3.baggage_fee_ils > f0.baggage_fee_ils
    assert r3.baggage_fee_ils == 0.0


def test_nights_allocation_sums_to_total_days():
    for total in (5, 7, 10, 14):
        nights = allocate_nights(["Rome", "Florence", "Venice"], total)
        assert sum(nights.values()) == total
        assert max(nights.values()) - min(nights.values()) <= 1


def test_validation_rejects_bad_inputs():
    with pytest.raises(ValidationError):
        MultiCityRequest(cities=["Rome"], start_date="15/06/2027", total_days=5)
    with pytest.raises(ValidationError):
        MultiCityRequest(cities=["Rome", "Paris"], start_date="2027-06-15", total_days=5)
    with pytest.raises(ValidationError):
        MultiCityRequest(origin_iata="TL", cities=["Rome", "Paris"], start_date="15/06/2027", total_days=5)


def test_unknown_corridor_and_live_fx_timeout_fallback(monkeypatch):
    monkeypatch.setenv("MULTI_CITY_LIVE_FX", "1")

    class _TimeoutClient:
        def __init__(self, *args, **kwargs):
            assert kwargs.get("timeout") == 5.0

        def __enter__(self): return self
        def __exit__(self, *args): return False
        def get(self, url): raise httpx.TimeoutException("timeout")

    monkeypatch.setattr(httpx, "Client", _TimeoutClient)
    res = optimize_multi_city_open_jaw_route({
        "cities": ["Lisbon", "Porto", "Bologna"],
        "start_date": "12/08/2027",
        "total_days": 8,
    })
    assert res.fallback_used is True
    assert len(res.ordered_cities) == 3
    assert len(res.legs) == 4


def test_fastapi_endpoints():
    client = _client()
    r = client.post("/api/v1/routes/multi-city/optimize", json={
        "origin_iata": "TLV",
        "cities": ["רומא", "פירנצה", "ונציה"],
        "start_date": "15/06/2027",
        "total_days": 9,
    })
    assert r.status_code == 200
    assert r.json()["recommended_strategy"] == "open_jaw_rail"

    meta = client.get("/api/v1/routes/multi-city/corridors")
    assert meta.status_code == 200
    assert meta.json()["corridors_count"] >= 20
    assert meta.json()["flight_buffer_minutes"] == 150
    assert meta.json()["rail_buffer_minutes"] == 25


def test_mcp_tool_and_orchestrator_hook():
    parsed = json.loads(mcp_optimize(cities=["Rome", "Florence", "Venice"]))
    assert parsed["open_jaw_inbound_iata"] == "FCO"
    assert parsed["open_jaw_outbound_iata"] == "VCE"
    agent_out = multi_city_route_agent(["Tokyo", "Kyoto"])
    assert agent_out["recommended_strategy"] == "open_jaw_rail"
    orch_src = (BACKEND_DIR / "app" / "agents" / "orchestrator.py").read_text(encoding="utf-8")
    assert "[STAGE: MULTI_CITY_ROUTE]" in orch_src
    assert "def multi_city_route_agent(" in orch_src


def _load_handler():
    spec = importlib.util.spec_from_file_location(
        "multi_city_handler_direct",
        BACKEND_DIR / "app" / "bot" / "handlers" / "multi_city_handler.py",
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.handle_multicity_command


def test_telegram_multicity_handler_and_escaping():
    handle_cmd = _load_handler()
    bot = _FakeBotClient()
    bad = asyncio.run(handle_cmd(bot, "101", "Rome"))
    assert bad["status"] == "invalid_arg"

    ok = asyncio.run(handle_cmd(bot, "101", "רומא, פירנצה, ונציה"))
    assert ok["status"] == "ok"
    assert "Open-Jaw" in bot.messages[-1][1]
    assert "FCO" in bot.messages[-1][1] and "VCE" in bot.messages[-1][1]

    xss = asyncio.run(handle_cmd(bot, "101", "<script>x</script>, Paris"))
    assert xss["status"] == "ok"
    assert "<script>" not in bot.messages[-1][1].lower()
    assert "&lt;script&gt;" in bot.messages[-1][1].lower()
