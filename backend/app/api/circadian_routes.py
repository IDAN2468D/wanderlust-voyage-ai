"""FastAPI routes for Jet-Lag, Circadian & Chronotype Pacing (Agent #50)."""

from __future__ import annotations

import re

from fastapi import APIRouter
from fastapi.responses import Response

from app.api.circadian_schemas import CircadianPlanRequest, CircadianPlanResponse
from app.tools.circadian_pacer_tools import build_circadian_ics, build_circadian_plan

router = APIRouter(prefix="/v1/wellness", tags=["Circadian Wellness"])


def _safe_filename(city: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", city.strip().lower()).strip("-") or "trip"
    return f"jet-lag-plan-{slug[:40]}.ics"


@router.post("/jet-lag-plan", response_model=CircadianPlanResponse, status_code=200)
async def create_jet_lag_plan(payload: CircadianPlanRequest) -> CircadianPlanResponse:
    """Compute a DST-safe circadian schedule and Day 1-2 pacing rules (zero PII)."""
    return build_circadian_plan(payload)


@router.post("/jet-lag-plan/ics", status_code=200)
async def export_jet_lag_plan_ics(payload: CircadianPlanRequest) -> Response:
    """Export light-exposure and caffeine-cutoff reminders as an RFC 5545 .ics file."""
    plan = build_circadian_plan(payload)
    ics_content = build_circadian_ics(plan)
    return Response(
        content=ics_content.encode("utf-8"),
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{_safe_filename(plan.destination_city)}"'},
    )
