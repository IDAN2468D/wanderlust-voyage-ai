"""Deterministic offline pytest suite for Drag-and-Drop Trip Studio (Agent #59).

Covers:
1. Cross-day activity move cost recalculation & exact delta math.
2. Shabbat cutoff BLOCKER on Friday afternoon/evening and Saturday morning/afternoon.
3. Shabbat-safe activities (free walk / Shabbat-friendly) stay valid.
4. Budget overrun WARNING and exact budget_delta_ils sign.
5. Pacing overload WARNING when > 4 activities are placed on one day.
6. Haversine walking (<=2km) vs urban transit (>2km) minute estimation and missing-coords resilience.
7. Strict Pydantic v2 extra="forbid" and DD/MM/YYYY real calendar date validation.
8. FastAPI POST /api/v1/trips/studio/recalculate (JSON + SSE [STAGE: TRIP_STUDIO_RECALC]).
9. MCP Tool #39 registration & invocation (recalculate_drag_drop_itinerary).
10. Performance check (< 50ms recalculation latency for a 10-day itinerary).
"""

from __future__ import annotations

import ast
import json
import pathlib
import sys
import time

import pytest
from pydantic import ValidationError

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.trip_studio_schemas import (
    StudioActivityItem,
    StudioDayPlan,
    TripStudioRecalcRequest,
)
from app.tools.trip_studio_recalc_tools import (
    MAX_ACTIVITIES_PER_DAY,
    build_studio_sse_stage_payload,
    estimate_day_transit_minutes,
    estimate_leg_minutes,
    recalculate_drag_drop_itinerary,
)


def _sample_days() -> list[StudioDayPlan]:
    return [
        StudioDayPlan(
            day_number=1,
            date_str="14/05/2027",
            weekday="Fri",
            activities=[
                StudioActivityItem(
                    id="a1",
                    title="סיור בוקר בשוק",
                    slot="morning",
                    cost_ils=150.0,
                    requires_transport_or_ticket=True,
                    lat=41.8902,
                    lon=12.4922,
                ),
                StudioActivityItem(
                    id="a2",
                    title="טיול רגלי בפארק",
                    slot="afternoon",
                    cost_ils=0.0,
                    requires_transport_or_ticket=False,
                    lat=41.8950,
                    lon=12.4960,
                ),
            ],
        ),
        StudioDayPlan(
            day_number=2,
            date_str="15/05/2027",
            weekday="Sat",
            activities=[
                StudioActivityItem(
                    id="a3",
                    title="תפילה וסיור רגלי ברובע",
                    slot="morning",
                    cost_ils=0.0,
                    requires_transport_or_ticket=False,
                ),
            ],
        ),
    ]


def test_cross_day_move_budget_recalculation():
    days = _sample_days()
    before = recalculate_drag_drop_itinerary(
        TripStudioRecalcRequest(shabbat_observant=False, budget_cap_ils=500.0, days=days)
    )
    assert before.daily_totals_ils == {1: 150.0, 2: 0.0}
    assert before.total_cost_ils == 150.0
    assert before.budget_delta_ils == -350.0
    assert before.is_valid is True

    moved = days[0].activities.pop(0)
    days[1].activities.append(moved)
    after = recalculate_drag_drop_itinerary(
        TripStudioRecalcRequest(shabbat_observant=False, budget_cap_ils=500.0, days=days)
    )
    assert after.daily_totals_ils == {1: 0.0, 2: 150.0}
    assert after.total_cost_ils == 150.0
    assert after.is_valid is True


def test_shabbat_cutoff_blocker_saturday_and_friday_afternoon():
    req = TripStudioRecalcRequest(
        shabbat_observant=True,
        budget_cap_ils=2000.0,
        days=[
            StudioDayPlan(
                day_number=1,
                date_str="14/05/2027",
                weekday="Fri",
                activities=[
                    StudioActivityItem(
                        id="fri_ok",
                        title="מוזיאון בבוקר",
                        slot="morning",
                        cost_ils=120.0,
                        requires_transport_or_ticket=True,
                    ),
                    StudioActivityItem(
                        id="fri_bad",
                        title="סיור אוטובוס שישי",
                        slot="afternoon",
                        cost_ils=200.0,
                        requires_transport_or_ticket=True,
                    ),
                ],
            ),
            StudioDayPlan(
                day_number=2,
                date_str="15/05/2027",
                weekday="Sat",
                activities=[
                    StudioActivityItem(
                        id="sat_bad",
                        title="מוזיאון הוותיקן",
                        slot="morning",
                        cost_ils=320.0,
                        requires_transport_or_ticket=True,
                    ),
                    StudioActivityItem(
                        id="sat_eve_ok",
                        title="מופע מוצאי שבת",
                        slot="evening",
                        cost_ils=180.0,
                        requires_transport_or_ticket=True,
                    ),
                ],
            ),
        ],
    )
    resp = recalculate_drag_drop_itinerary(req)
    assert resp.is_valid is False
    shabbat_alerts = [c for c in resp.conflicts if c.code == "SHABBAT_CUTOFF"]
    assert len(shabbat_alerts) == 2
    assert all(c.severity == "BLOCKER" for c in shabbat_alerts)
    assert {c.day_number for c in shabbat_alerts} == {1, 2}
    assert all(c.message_he for c in shabbat_alerts)
    assert resp.daily_totals_ils == {1: 320.0, 2: 500.0}


def test_shabbat_observant_allows_free_walking_activities():
    resp = recalculate_drag_drop_itinerary(
        TripStudioRecalcRequest(shabbat_observant=True, budget_cap_ils=1000.0, days=_sample_days())
    )
    assert resp.is_valid is True
    assert not any(c.code == "SHABBAT_CUTOFF" for c in resp.conflicts)


def test_budget_overrun_warning_and_delta():
    resp = recalculate_drag_drop_itinerary(
        TripStudioRecalcRequest(
            shabbat_observant=False,
            budget_cap_ils=400.0,
            days=[
                StudioDayPlan(
                    day_number=1,
                    date_str="16/05/2027",
                    weekday="Sun",
                    activities=[
                        StudioActivityItem(id="b1", title="מסעדה", slot="evening", cost_ils=650.0),
                    ],
                )
            ],
        )
    )
    assert resp.total_cost_ils == 650.0
    assert resp.budget_delta_ils == 250.0
    overrun = [c for c in resp.conflicts if c.code == "BUDGET_OVERRUN"]
    assert len(overrun) == 1
    assert overrun[0].severity == "WARNING"
    assert resp.is_valid is True


def test_day_overloaded_warning_above_four_activities():
    activities = [
        StudioActivityItem(id=f"s{i}", title=f"תחנה {i}", slot="morning", cost_ils=20.0)
        for i in range(MAX_ACTIVITIES_PER_DAY + 1)
    ]
    resp = recalculate_drag_drop_itinerary(
        TripStudioRecalcRequest(
            budget_cap_ils=1000.0,
            days=[StudioDayPlan(day_number=3, date_str="18/05/2027", weekday="Tue", activities=activities)],
        )
    )
    overload = [c for c in resp.conflicts if c.code == "DAY_OVERLOADED"]
    assert len(overload) == 1
    assert overload[0].day_number == 3
    assert overload[0].severity == "WARNING"


def test_haversine_transit_walking_vs_motorized_and_missing_coords():
    assert estimate_leg_minutes(0.01) == 0
    assert estimate_leg_minutes(1.5) == 20
    assert estimate_leg_minutes(10.0) == 41

    # Rome Colosseum -> Vatican (~3.6 km -> urban transit) and missing-coords stop skipped
    mins = estimate_day_transit_minutes(
        [
            StudioActivityItem(id="r1", title="קולוסיאום", slot="morning", lat=41.8902, lon=12.4922),
            StudioActivityItem(id="r2", title="עצירה ללא קואורדינטות", slot="afternoon"),
            StudioActivityItem(id="r3", title="ותיקן", slot="evening", lat=41.9029, lon=12.4534),
        ]
    )
    assert mins > 10
    assert estimate_day_transit_minutes([StudioActivityItem(id="solo", title="יחיד")]) == 0


def test_schema_forbids_extra_fields_and_rejects_bad_calendar_date():
    with pytest.raises(ValidationError):
        StudioActivityItem(id="x1", title="בדיקה", unexpected_field="nope")  # type: ignore[call-arg]

    with pytest.raises(ValidationError):
        TripStudioRecalcRequest(days=_sample_days(), extra_key=123)  # type: ignore[call-arg]

    with pytest.raises(ValidationError):
        StudioDayPlan(day_number=1, date_str="31/02/2027", weekday="Sun", activities=[])

    with pytest.raises(ValidationError):
        StudioDayPlan(day_number=1, date_str="2027-05-14", weekday="Sun", activities=[])


def test_sse_stage_payload_and_latency_under_50ms():
    days = [
        StudioDayPlan(
            day_number=d,
            date_str=f"{d:02d}/05/2027",
            weekday="Sun",
            activities=[
                StudioActivityItem(
                    id=f"d{d}a{j}",
                    title=f"פעילות {j}",
                    slot="morning" if j < 2 else "afternoon",
                    cost_ils=100.0,
                    lat=41.89 + j * 0.005,
                    lon=12.49 + j * 0.005,
                )
                for j in range(4)
            ],
        )
        for d in range(1, 11)
    ]
    req = TripStudioRecalcRequest(shabbat_observant=True, budget_cap_ils=10000.0, days=days)
    t0 = time.perf_counter()
    resp = recalculate_drag_drop_itinerary(req)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert elapsed_ms < 50.0, f"Recalc took {elapsed_ms:.2f}ms (expected < 50ms)"

    stage = build_studio_sse_stage_payload(resp)
    assert stage["stage"] == "TRIP_STUDIO_RECALC"
    assert "[STAGE: TRIP_STUDIO_RECALC]" in str(stage["title"])
    assert stage["total_cost_ils"] == resp.total_cost_ils


def test_fastapi_studio_route_json_and_sse():
    pytest.importorskip("fastapi")
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.api.trip_studio_routes import router as trip_studio_router

    main_src = (BACKEND_DIR / "app" / "main.py").read_text(encoding="utf-8")
    assert "trip_studio_router" in main_src and 'prefix="/api"' in main_src

    mini_app = FastAPI()
    mini_app.include_router(trip_studio_router, prefix="/api")
    client = TestClient(mini_app)
    payload = {
        "shabbat_observant": True,
        "budget_cap_ils": 1000.0,
        "days": [
            {
                "day_number": 1,
                "date_str": "15/05/2027",
                "weekday": "Sat",
                "activities": [
                    {
                        "id": "m1",
                        "title": "מוזיאון בשבת",
                        "slot": "morning",
                        "cost_ils": 250.0,
                        "requires_transport_or_ticket": True,
                    }
                ],
            }
        ],
    }
    res = client.post("/api/v1/trips/studio/recalculate", json=payload)
    assert res.status_code == 200
    body = res.json()
    assert body["is_valid"] is False
    assert body["daily_totals_ils"] == {"1": 250.0}
    assert body["conflicts"][0]["code"] == "SHABBAT_CUTOFF"

    sse_res = client.post("/api/v1/trips/studio/recalculate?stream=true", json=payload)
    assert sse_res.status_code == 200
    assert "text/event-stream" in sse_res.headers["content-type"]
    assert "TRIP_STUDIO_RECALC" in sse_res.text
    assert "[STAGE: TRIP_STUDIO_RECALC]" in sse_res.text


def test_mcp_tool_39_registered_and_runs_offline():
    mcp_src = (BACKEND_DIR / "app" / "mcp" / "travel_mcp_server.py").read_text(encoding="utf-8")
    tree = ast.parse(mcp_src)
    tools = [
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and any(isinstance(d, ast.Call) and ast.unparse(d.func) == "mcp.tool" for d in node.decorator_list)
    ]
    assert "recalculate_drag_drop_itinerary" in tools

    agents_cfg = json.loads((REPO_ROOT / ".agents" / "agents.json").read_text(encoding="utf-8"))
    assert any(a["name"] == "trip-studio-recalc-specialist" for a in agents_cfg["agents"])

    from app.mcp.travel_mcp_server import recalculate_drag_drop_itinerary as mcp_recalc

    raw = mcp_recalc(
        days=[
            {
                "day_number": 1,
                "date_str": "15/05/2027",
                "weekday": "Sat",
                "activities": [
                    {
                        "id": "m1",
                        "title": "שייט בנהר",
                        "slot": "afternoon",
                        "cost_ils": 180.0,
                        "requires_transport_or_ticket": True,
                    }
                ],
            }
        ],
        shabbat_observant=True,
        budget_cap_ils=1000.0,
    )
    parsed = json.loads(raw)
    assert parsed["is_valid"] is False
    assert parsed["total_cost_ils"] == 180.0
    assert parsed["conflicts"][0]["code"] == "SHABBAT_CUTOFF"
