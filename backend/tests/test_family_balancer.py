"""Offline pytest suite for Family & Multi-Generational Accessibility Balancer (Agent #56)."""

from __future__ import annotations

import ast
import asyncio
import importlib.util
import json
import pathlib
import sys
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.family_balancer_routes import router as family_router
from app.api.family_balancer_schemas import (
    FAMILY_BALANCER_DISCLAIMER_HE,
    FamilyBalanceRequest,
)
from app.tools.family_accessibility_tools import balance_family_accessibility


def _load_family_handler():
    """Load handler module directly without triggering app.bot.__init__ DB imports."""
    path = BACKEND_DIR / "app" / "bot" / "handlers" / "family_balancer_handler.py"
    spec = importlib.util.spec_from_file_location("family_balancer_handler_offline", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_handler_mod = _load_family_handler()
handle_family_command = _handler_mod.handle_family_command
parse_family_args = _handler_mod.parse_family_args


class _FakeTelegramClient:
    def __init__(self) -> None:
        self.messages: list[dict[str, Any]] = []

    async def send_message(self, chat_id: Any, text: str, **_: Any) -> dict[str, Any]:
        rec = {"chat_id": str(chat_id), "text": text}
        self.messages.append(rec)
        return {"ok": True, **rec}


def _make_app() -> FastAPI:
    app = FastAPI()
    app.include_router(family_router, prefix="/api")
    return app


def test_athens_multigen_toddler_senior_stroller_spec_scenario():
    req = FamilyBalanceRequest(
        city="Athens",
        age_groups=["toddler_0_3", "adult", "senior_65_plus"],
        needs_stroller_or_step_free=True,
        planned_activities=["Acropolis Hill", "Acropolis Museum"],
        trip_date="15/10/2027",
    )
    resp = balance_family_accessibility(req)
    assert resp.recommended_max_walk_km <= 5.0
    assert resp.mandatory_rest_window == "13:30-15:30"
    flags = {f.activity: f for f in resp.activity_flags}
    assert flags["Acropolis Hill"].friction_level == "HIGH_FRICTION"
    assert flags["Acropolis Hill"].step_free_alternative_he is not None
    assert "מעלית" in flags["Acropolis Hill"].step_free_alternative_he
    assert flags["Acropolis Museum"].friction_level == "EASY"
    assert resp.disclaimer_he == FAMILY_BALANCER_DISCLAIMER_HE
    assert "לאמת נגישות" in resp.disclaimer_he


def test_senior_only_walk_cap_and_rest_window():
    req = FamilyBalanceRequest(
        city="Rome",
        age_groups=["senior_65_plus"],
        needs_stroller_or_step_free=False,
        planned_activities=["Vatican Museum", "Villa Borghese Park"],
    )
    resp = balance_family_accessibility(req)
    assert resp.recommended_max_walk_km <= 5.0
    assert resp.mandatory_rest_window == "13:30-15:00"
    assert any("הפסקת ישיבה" in item for item in resp.family_checklist_he)


def test_adults_only_pacing_and_no_vulnerable_cap():
    req = FamilyBalanceRequest(
        city="Paris",
        age_groups=["adult"],
        needs_stroller_or_step_free=False,
        planned_activities=["Louvre Museum", "Montmartre Hill"],
    )
    resp = balance_family_accessibility(req)
    assert resp.recommended_max_walk_km == 10.0
    assert resp.mandatory_rest_window == "14:30-15:00"
    flags = {f.activity: f for f in resp.activity_flags}
    assert flags["Montmartre Hill"].friction_level == "MODERATE"
    assert resp.pacing_score >= 90


def test_kids_only_and_stroller_buffer():
    req = FamilyBalanceRequest(
        city="London",
        age_groups=["kid_4_11"],
        needs_stroller_or_step_free=True,
        planned_activities=["Natural History Museum", "Hyde Park"],
    )
    resp = balance_family_accessibility(req)
    assert resp.recommended_max_walk_km == 6.0
    assert resp.mandatory_rest_window == "14:00-15:00"
    assert any("מעלית פעילה" in item for item in resp.family_checklist_he)


def test_pydantic_extra_forbid_and_date_validation():
    with pytest.raises(ValidationError):
        FamilyBalanceRequest(
            city="Athens",
            age_groups=["adult"],
            planned_activities=["Acropolis Museum"],
            unexpected_field="boom",  # type: ignore[call-arg]
        )
    with pytest.raises(ValidationError):
        FamilyBalanceRequest(
            city="Athens",
            age_groups=["adult"],
            planned_activities=["Acropolis Museum"],
            trip_date="32/13/2027",
        )
    with pytest.raises(ValidationError):
        FamilyBalanceRequest(
            city="Athens",
            age_groups=["adult"],
            planned_activities=["Acropolis Museum"],
            trip_date="2027-05-01",
        )
    with pytest.raises(ValidationError):
        FamilyBalanceRequest(
            city="   ",
            age_groups=["adult"],
            planned_activities=["Acropolis Museum"],
        )


def test_overcrowded_itinerary_lowers_pacing_score():
    req = FamilyBalanceRequest(
        city="Athens",
        age_groups=["toddler_0_3", "senior_65_plus"],
        needs_stroller_or_step_free=True,
        planned_activities=[
            "Acropolis Hill",
            "Montmartre Stairs",
            "Old Citadel",
            "Fortress Climb",
            "Steep Tower",
            "Cliff Trail",
        ],
    )
    resp = balance_family_accessibility(req)
    assert 0 <= resp.pacing_score <= 30


def test_fastapi_json_and_sse_stage_family_balancer():
    client = TestClient(_make_app())
    payload = {
        "city": "Athens",
        "age_groups": ["toddler_0_3", "adult", "senior_65_plus"],
        "needs_stroller_or_step_free": True,
        "planned_activities": ["Acropolis Hill", "Acropolis Museum"],
    }
    res = client.post("/api/v1/trips/family-balance", json=payload)
    assert res.status_code == 200
    body = res.json()
    assert body["recommended_max_walk_km"] <= 5.0
    assert body["activity_flags"][0]["friction_level"] == "HIGH_FRICTION"

    sse_res = client.post("/api/v1/trips/family-balance?stream=true", json=payload)
    assert sse_res.status_code == 200
    assert "text/event-stream" in sse_res.headers["content-type"]
    text = sse_res.text
    assert "[STAGE: FAMILY_BALANCER]" in text
    assert '"stage": "FAMILY_BALANCER"' in text
    assert '"recommended_max_walk_km":' in text
    assert '"pacing_score":' in text


def test_mcp_tool_and_agents_json_registration():
    agents_data = json.loads((REPO_ROOT / ".agents" / "agents.json").read_text(encoding="utf-8"))
    matched = [a for a in agents_data["agents"] if a["name"] == "family-accessibility-specialist"]
    assert len(matched) == 1
    assert matched[0]["stage"] == "[STAGE: FAMILY_BALANCER]"

    mcp_src = (BACKEND_DIR / "app" / "mcp" / "travel_mcp_server.py").read_text(encoding="utf-8")
    tree = ast.parse(mcp_src)
    tool_names = [
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and any(isinstance(d, ast.Call) and ast.unparse(d.func) == "mcp.tool" for d in node.decorator_list)
    ]
    assert "balance_family_accessibility_trip" in tool_names

    from app.mcp.travel_mcp_server import balance_family_accessibility_trip

    raw = balance_family_accessibility_trip(
        city="Athens",
        age_groups=["toddler_0_3", "senior_65_plus"],
        planned_activities=["Acropolis Hill", "Acropolis Museum"],
        needs_stroller_or_step_free=True,
    )
    parsed = json.loads(raw)
    assert parsed["recommended_max_walk_km"] <= 5.0


def test_telegram_family_handler_and_service_wiring():
    assert parse_family_args("") is None
    city, ages, step_free = parse_family_args("אתונה פעוט סבא עגלה")  # type: ignore[misc]
    assert city == "אתונה"
    assert "toddler_0_3" in ages and "senior_65_plus" in ages
    assert step_free is True

    client = _FakeTelegramClient()
    usage = asyncio.run(handle_family_command(client, "123", ""))
    assert usage["status"] == "usage"

    ok = asyncio.run(handle_family_command(client, "123", "Athens toddler senior stroller"))
    assert ok["status"] == "ok"
    assert ok["recommended_max_walk_km"] <= 5.0
    assert "Acropolis Hill" in client.messages[-1]["text"]
    assert "לאמת נגישות" in client.messages[-1]["text"]

    tg_src = (BACKEND_DIR / "app" / "bot" / "telegram_service.py").read_text(encoding="utf-8")
    assert '"/family"' in tg_src and "handle_family_command" in tg_src
    sub_src = (BACKEND_DIR / "app" / "bot" / "subscriber_store.py").read_text(encoding="utf-8")
    assert "/family" in sub_src


def test_loc_budgets_strict():
    limits = {
        BACKEND_DIR / "app" / "api" / "family_balancer_schemas.py": 95,
        BACKEND_DIR / "app" / "tools" / "family_accessibility_tools.py": 200,
        BACKEND_DIR / "app" / "api" / "family_balancer_routes.py": 140,
        BACKEND_DIR / "app" / "bot" / "handlers" / "family_balancer_handler.py": 140,
        REPO_ROOT / "frontend" / "lib" / "schemas" / "familyBalancerSchemas.ts": 200,
        REPO_ROOT / "frontend" / "app" / "api" / "trips" / "family-balance" / "route.ts": 200,
        REPO_ROOT / "frontend" / "components" / "track-h" / "FamilyBalancerCard.tsx": 195,
    }
    for path, max_loc in limits.items():
        loc = len(path.read_text(encoding="utf-8").splitlines())
        assert loc <= max_loc, f"{path} is {loc} LOC (max {max_loc})"
