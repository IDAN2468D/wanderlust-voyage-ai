"""Offline tests for Agent #51: Live Disruption Proactive Auto-Swapper (HITL + K8s)."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.agents.orchestrator import disruption_swap_agent
from app.api.disruption_swap_schemas import DisruptionCheckRequest
from app.bot import telegram_bot_service
from app.core.config import settings
from app.db.database import get_db_session
from app.db.pending_swap_model import PendingSwapModel
from app.main import app
from app.mcp.travel_mcp_server import evaluate_live_disruption_swap as mcp_eval_swap
from app.tools.disruption_swap_tools import (
    confirm_disruption_swap, evaluate_live_disruption_swap,
    get_disruption_swap, scan_active_trips_for_disruptions,
)

client = TestClient(app)
REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def clean_swaps(monkeypatch):
    monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", "")
    tg = telegram_bot_service.client
    tg._token_override = None
    tg.simulated_messages.clear()
    tg.simulated_callbacks.clear()
    with get_db_session() as db:
        try:
            db.query(PendingSwapModel).delete()
            db.commit()
        except Exception:
            db.rollback()
    yield


def test_heavy_rain_creates_pending_hitl_indoor_proposal():
    prop = evaluate_live_disruption_swap(DisruptionCheckRequest(
        trip_id="trip_rome_1", city="Rome", target_date="15/10/2027",
        planned_activity="Colosseum morning outdoor tour", is_outdoor=True,
        max_delta_ils=150.0, owner_id="user_42", rain_probability_override=85.0,
    ))
    assert prop.trigger_type == "HEAVY_RAIN" and prop.severity == "HIGH"
    assert prop.status == "pending_hitl" and prop.proposed_indoor is True
    assert prop.cost_delta_ils <= 150.0 and prop.fallback_used is True


def test_extreme_heat_and_transit_strike_triggers():
    heat = evaluate_live_disruption_swap(DisruptionCheckRequest(
        trip_id="t_heat", city="Athens", target_date="20/07/2027",
        planned_activity="Acropolis hike", is_outdoor=True,
        temp_c_override=42.0, rain_probability_override=0.0, strike_override=False,
    ))
    assert heat.trigger_type == "EXTREME_HEAT" and heat.status == "pending_hitl"

    strike = evaluate_live_disruption_swap(DisruptionCheckRequest(
        trip_id="t_strike", city="Paris", target_date="05/05/2027",
        planned_activity="Versailles rail trip", is_outdoor=False,
        rain_probability_override=10.0, temp_c_override=20.0, strike_override=True,
    ))
    assert strike.trigger_type == "TRANSIT_STRIKE" and strike.proposed_indoor is True


def test_mild_weather_or_indoor_returns_no_action_needed():
    prop = evaluate_live_disruption_swap(DisruptionCheckRequest(
        trip_id="t_mild", city="London", target_date="10/06/2027",
        planned_activity="British Museum", is_outdoor=False,
        rain_probability_override=90.0, strike_override=False,
    ))
    assert prop.trigger_type == "NONE" and prop.status == "no_action_needed"


def test_shabbat_observant_selects_shabbat_safe_alternative():
    prop = evaluate_live_disruption_swap(DisruptionCheckRequest(
        trip_id="t_shabbat", city="Rome", target_date="12/06/2027",
        planned_activity="Villa Borghese walk", is_outdoor=True,
        shabbat_observant=True, max_delta_ils=150.0, rain_probability_override=80.0,
    ))
    assert prop.status == "pending_hitl" and prop.shabbat_safe is True and prop.cost_delta_ils <= 150.0


def test_hitl_ownership_enforcement_and_double_tap_idempotency():
    prop = evaluate_live_disruption_swap(DisruptionCheckRequest(
        trip_id="t_hitl", city="Tokyo", target_date="01/11/2027",
        planned_activity="Ueno park stroll", is_outdoor=True, owner_id="owner_1", rain_probability_override=75.0,
    ))
    assert get_disruption_swap(prop.swap_id).status == "pending_hitl"
    with pytest.raises(PermissionError):
        confirm_disruption_swap(prop.swap_id, decision="approve", actor_id="intruder_99")
    first = confirm_disruption_swap(prop.swap_id, decision="approve", actor_id="owner_1")
    second = confirm_disruption_swap(prop.swap_id, decision="approve", actor_id="owner_1")
    assert first.status == "approved" and first.applied_to_itinerary is True and first.idempotent_replay is False
    assert second.status == "approved" and second.applied_to_itinerary is False and second.idempotent_replay is True


def test_api_evaluate_sse_confirm_and_cron_scan():
    with client.stream(
        "POST", "/api/v1/disruptions/evaluate-swap?stream=true",
        json={"trip_id": "t_api", "city": "Rome", "target_date": "18/10/2027",
              "planned_activity": "Forum walk", "owner_id": "u_api", "rain_probability_override": 88.0},
    ) as resp:
        assert resp.status_code == 200
        body = "".join(resp.iter_text())
    assert "[STAGE: DISRUPTION_SWAP]" in body and "HEAVY_RAIN" in body
    swap_line = next(ln for ln in body.splitlines() if ln.startswith("data:") and '"proposed_activity"' in ln)
    swap_id = json.loads(swap_line.split("data:", 1)[1].strip())["swap_id"]

    assert client.post(f"/api/v1/disruptions/confirm-swap/{swap_id}", json={"decision": "approve", "actor_id": "wrong"}).status_code == 403
    ok = client.post(f"/api/v1/disruptions/confirm-swap/{swap_id}", json={"decision": "dismiss", "actor_id": "u_api"})
    assert ok.status_code == 200 and ok.json()["status"] == "dismissed" and ok.json()["idempotent_replay"] is False
    replay = client.post(f"/api/v1/disruptions/confirm-swap/{swap_id}", json={"decision": "approve", "actor_id": "u_api"})
    assert replay.status_code == 200 and replay.json()["status"] == "dismissed" and replay.json()["idempotent_replay"] is True
    assert client.post("/api/v1/disruptions/scan-active").status_code == 200
    assert scan_active_trips_for_disruptions()["fallback_used"] is True


def test_telegram_autoswap_and_callbacks_with_ownership_and_idempotency(monkeypatch):
    tg = telegram_bot_service.client
    monkeypatch.setattr("app.tools.disruption_swap_tools._check_strike_risk", lambda _city: True)
    res = asyncio.run(telegram_bot_service.handle_update({
        "message": {"chat": {"id": "8801"}, "text": "/autoswap Rome 15/10/2027 <Colosseum>"}
    }))
    assert res["status"] == "ok" and res["swap_status"] == "pending_hitl"
    assert "&lt;Colosseum&gt;" in tg.simulated_messages[-1]["text"]
    sw_id = res["swap_id"]

    hijack = asyncio.run(telegram_bot_service.handle_update({
        "callback_query": {"id": "cb_bad", "from": {"id": 9999}, "message": {"chat": {"id": "9999"}}, "data": f"sw_ok:{sw_id}"}
    }))
    assert hijack["status"] == "forbidden"
    ok1 = asyncio.run(telegram_bot_service.handle_update({
        "callback_query": {"id": "cb_1", "from": {"id": 8801}, "message": {"chat": {"id": "8801"}}, "data": f"sw_ok:{sw_id}"}
    }))
    ok2 = asyncio.run(telegram_bot_service.handle_update({
        "callback_query": {"id": "cb_2", "from": {"id": 8801}, "message": {"chat": {"id": "8801"}}, "data": f"sw_ok:{sw_id}"}
    }))
    assert ok1["applied_to_itinerary"] is True and ok1["idempotent_replay"] is False
    assert ok2["applied_to_itinerary"] is False and ok2["idempotent_replay"] is True


def test_mcp_tool_orchestrator_hook_and_k8s_cronjob_manifest():
    mcp_data = json.loads(mcp_eval_swap(
        trip_id="t_mcp", city="Paris", target_date="22/10/2027", planned_activity="Seine boat", is_outdoor=True
    ))
    assert mcp_data["trip_id"] == "t_mcp" and mcp_data["fallback_used"] is True
    assert disruption_swap_agent(
        trip_id="t_hook", city="Berlin", target_date="25/10/2027", planned_activity="Tiergarten walk"
    )["city"] == "Berlin"
    cron_txt = (REPO_ROOT / "k8s" / "08-disruption-swap-cronjob.yaml").read_text(encoding="utf-8")
    assert 'schedule: "0 */6 * * *"' in cron_txt and "/api/v1/disruptions/scan-active" in cron_txt
