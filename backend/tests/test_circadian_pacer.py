"""Offline tests for Jet-Lag, Circadian & Chronotype Pacing Engine (Agent #50)."""

from __future__ import annotations

import asyncio, importlib.util, json, sys
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfoNotFoundError
from fastapi import FastAPI
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.circadian_routes import router as circadian_router  # noqa: E402
from app.api.circadian_schemas import CircadianPlanRequest, CircadianPlanResponse  # noqa: E402
from app.tools import circadian_tz_data  # noqa: E402
from app.tools.circadian_pacer_tools import (  # noqa: E402
    WELLNESS_DISCLAIMER_HE, build_circadian_ics, build_circadian_plan, plan_jet_lag_for_orchestrator,
)


def _load_circadian_handler():
    """Load circadian_handler directly to avoid app.bot.__init__ pulling sqlalchemy."""
    path = BACKEND_DIR / "app" / "bot" / "handlers" / "circadian_handler.py"
    spec = importlib.util.spec_from_file_location("circadian_handler_isolated", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _FakeTelegramClient:
    def __init__(self) -> None:
        self.simulated_messages: list[dict[str, Any]] = []

    async def send_message(self, chat_id: str, text: str, **_: Any) -> dict[str, Any]:
        self.simulated_messages.append({"chat_id": str(chat_id), "text": text})
        return {"ok": True}

    async def send_document(
        self, chat_id: str, filename: str, content: bytes, caption: str | None = None, **_: Any
    ) -> dict[str, Any]:
        self.simulated_messages.append({
            "chat_id": str(chat_id), "document": True, "filename": filename, "content": content, "caption": caption,
        })
        return {"ok": True}


def _make_test_app() -> FastAPI:
    app = FastAPI()
    app.include_router(circadian_router, prefix="/api")
    return app


def test_tokyo_eastward_plan_scenario():
    plan = build_circadian_plan(CircadianPlanRequest(
        destination_city="Tokyo", departure_date="10/04/2027", chronotype="balanced",
    ))
    assert plan.direction == "eastward" and plan.tz_delta_hours == 6.0
    assert plan.estimated_adaptation_days >= 4 and plan.destination_tz == "Asia/Tokyo"
    assert [w.date_str for w in plan.windows] == ["08/04/2027", "09/04/2027", "10/04/2027", "11/04/2027"]
    assert plan.wellness_disclaimer_he == WELLNESS_DISCLAIMER_HE and plan.fallback_used is False


def test_new_york_westward_differs_from_eastward():
    tokyo = build_circadian_plan(CircadianPlanRequest(destination_city="Tokyo", departure_date="10/04/2027"))
    nyc = build_circadian_plan(CircadianPlanRequest(destination_city="New York", departure_date="15/06/2027"))
    assert nyc.direction == "westward" and nyc.tz_delta_hours == -7.0
    assert nyc.windows[2].seek_light_window != tokyo.windows[2].seek_light_window
    assert nyc.windows[2].avoid_light_window != tokyo.windows[2].avoid_light_window


def test_rome_minimal_shift():
    plan = build_circadian_plan(CircadianPlanRequest(destination_city="Rome", departure_date="05/05/2027"))
    assert plan.direction == "minimal" and abs(plan.tz_delta_hours) < 3.0 and plan.estimated_adaptation_days <= 1


def test_dst_winter_vs_summer_tokyo():
    winter = build_circadian_plan(CircadianPlanRequest(destination_city="Tokyo", departure_date="15/01/2027"))
    summer = build_circadian_plan(CircadianPlanRequest(destination_city="Tokyo", departure_date="15/07/2027"))
    assert winter.tz_delta_hours == 7.0 and summer.tz_delta_hours == 6.0


def test_chronotype_shifts_target_sleep():
    early = build_circadian_plan(CircadianPlanRequest(
        destination_city="Tokyo", departure_date="10/04/2027", chronotype="early_bird",
    ))
    owl = build_circadian_plan(CircadianPlanRequest(
        destination_city="Tokyo", departure_date="10/04/2027", chronotype="night_owl",
    ))
    assert early.windows[2].target_sleep_local < owl.windows[2].target_sleep_local


def test_missing_tzdata_uses_deterministic_fallback(monkeypatch):
    def _boom(_name: str):
        raise ZoneInfoNotFoundError("tzdata unavailable")

    monkeypatch.setattr(circadian_tz_data, "ZoneInfo", _boom)
    plan = build_circadian_plan(CircadianPlanRequest(destination_city="Tokyo", departure_date="10/04/2027"))
    assert plan.fallback_used is True and plan.tz_delta_hours == 6.0 and plan.direction == "eastward"


def test_ics_export_rfc5545_valid():
    plan = build_circadian_plan(CircadianPlanRequest(destination_city="Tokyo", departure_date="10/04/2027"))
    ics = build_circadian_ics(plan)
    assert "\r\n" in ics and ics.startswith("BEGIN:VCALENDAR\r\n") and ics.strip().endswith("END:VCALENDAR")
    assert "VERSION:2.0" in ics and ics.count("BEGIN:VEVENT") == 8 and ics.count("END:VEVENT") == 8
    assert "DTSTART:" in ics and "DTEND:" in ics and "UID:" in ics
    assert "חשיפה לאור יום" in ics and "עצירת קפאין" in ics


def test_fastapi_endpoints_and_validation():
    client = TestClient(_make_test_app())
    payload = {"destination_city": "Tokyo", "departure_date": "10/04/2027", "chronotype": "balanced"}
    resp = client.post("/api/v1/wellness/jet-lag-plan", json=payload)
    assert resp.status_code == 200
    parsed = CircadianPlanResponse.model_validate(resp.json())
    assert parsed.direction == "eastward" and parsed.estimated_adaptation_days >= 4
    ics_resp = client.post("/api/v1/wellness/jet-lag-plan/ics", json=payload)
    assert ics_resp.status_code == 200 and "text/calendar" in ics_resp.headers["content-type"]
    assert "BEGIN:VCALENDAR" in ics_resp.text and "END:VCALENDAR" in ics_resp.text
    bad = client.post("/api/v1/wellness/jet-lag-plan", json={"destination_city": "Tokyo", "departure_date": "2027-04-10"})
    assert bad.status_code == 422


def test_mcp_tool_build_jet_lag_circadian_plan():
    from app.mcp.travel_mcp_server import build_jet_lag_circadian_plan
    data = json.loads(build_jet_lag_circadian_plan(
        destination_city="Tokyo", departure_date="10/04/2027", chronotype="balanced",
    ))
    assert data["direction"] == "eastward" and data["tz_delta_hours"] == 6.0 and "wellness_disclaimer_he" in data


def test_telegram_jetlag_command_sends_card_and_ics():
    handler, client = _load_circadian_handler(), _FakeTelegramClient()
    res = asyncio.run(handler.handle_jetlag_command(client, "12345", "Tokyo 10/04/2027 early_bird"))
    assert res["status"] == "ok" and res["action"] == "jetlag" and res["direction"] == "eastward"
    assert len(client.simulated_messages) == 2
    assert "ג'ט-לג" in client.simulated_messages[0]["text"] and "לא ייעוץ רפואי" in client.simulated_messages[0]["text"]
    doc_msg = client.simulated_messages[1]
    assert doc_msg["document"] is True and doc_msg["filename"].endswith(".ics")
    assert b"BEGIN:VCALENDAR" in doc_msg["content"]
    assert asyncio.run(handler.handle_jetlag_command(client, "12345", ""))["status"] == "usage"


def test_orchestrator_hook_and_sse_wiring():
    src = (BACKEND_DIR / "app" / "agents" / "orchestrator.py").read_text(encoding="utf-8")
    assert "[STAGE: CIRCADIAN_PACER]" in src and "def circadian_pacer_agent(" in src and ">= 4.0" in src
    tokyo = plan_jet_lag_for_orchestrator(destination="Tokyo", departure_date="10/04/2027")
    rome = plan_jet_lag_for_orchestrator(destination="Rome", departure_date="05/05/2027")
    assert abs(tokyo["tz_delta_hours"]) >= 4.0 and abs(rome["tz_delta_hours"]) < 4.0


def test_zero_pii_and_non_medical_disclaimer():
    forbidden = {"email", "phone", "passport_number", "card_number", "user_id", "chat_id"}
    assert set(CircadianPlanResponse.model_fields.keys()).isdisjoint(forbidden)
    assert "לא ייעוץ רפואי" in WELLNESS_DISCLAIMER_HE and "מלטונין" in WELLNESS_DISCLAIMER_HE
