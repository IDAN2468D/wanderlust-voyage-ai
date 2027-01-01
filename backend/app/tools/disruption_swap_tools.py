"""Agent #51: Live Rain, Heat & Strike Proactive Auto-Swapper with mandatory HITL."""

from __future__ import annotations

import json
import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple

import httpx

from app.api.disruption_swap_schemas import (
    DisruptionCheckRequest,
    SwapConfirmationResponse,
    SwapProposal,
)
from app.db.database import Base, get_db_session
from app.db.pending_swap_model import PendingSwapModel
from app.tools.disruption_swap_data import CITY_ALIASES, CITY_COORDS, INDOOR_ALTERNATIVES, TRIGGER_REASONS_HE

logger = logging.getLogger("disruption_swap_tools")


def _ensure_table() -> None:
    try:
        from app.db.database import get_engine

        Base.metadata.create_all(bind=get_engine(), tables=[PendingSwapModel.__table__])
    except Exception:
        with get_db_session() as db:
            Base.metadata.create_all(bind=db.get_bind(), tables=[PendingSwapModel.__table__])


def _normalize_city(city: str) -> str:
    low = (city or "").strip().lower()
    return CITY_ALIASES.get(low, low)


def _fetch_live_weather_risk(city_key: str, target_date: str) -> Tuple[Optional[float], Optional[float], bool]:
    """Query Open-Meteo (5s timeout); returns (rain_prob_pct, max_temp_c, fallback_used)."""
    if os.getenv("PYTEST_CURRENT_TEST") or city_key not in CITY_COORDS:
        return None, None, True
    try:
        dt = datetime.strptime(target_date, "%d/%m/%Y").strftime("%Y-%m-%d")
        lat, lon = CITY_COORDS[city_key]
        url = (
            f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
            f"&daily=precipitation_probability_max,temperature_2m_max&start_date={dt}&end_date={dt}&timezone=auto"
        )
        with httpx.Client(timeout=5.0) as client:
            resp = client.get(url)
            if resp.status_code == 200:
                daily = resp.json().get("daily") or {}
                probs, temps = daily.get("precipitation_probability_max") or [], daily.get("temperature_2m_max") or []
                return (
                    float(probs[0]) if probs and probs[0] is not None else 0.0,
                    float(temps[0]) if temps and temps[0] is not None else 22.0,
                    False,
                )
    except Exception as exc:
        logger.warning("Open-Meteo timeout/fallback (%s)", type(exc).__name__)
    return None, None, True


def _check_strike_risk(city: str) -> bool:
    try:
        from app.tools.sentinel_tools import get_ground_sentinel_alerts

        idx = str(json.loads(get_ground_sentinel_alerts(city)).get("strike_risk_index") or "").lower()
        return any(k in idx for k in ("high", "גבוה", "active", "פעיל", "strike"))
    except Exception:
        return False


def _pick_alternative(city_key: str, shabbat: bool, max_delta: float, strike: bool) -> Tuple[str, float, bool]:
    pool = INDOOR_ALTERNATIVES.get(city_key) or INDOOR_ALTERNATIVES["default"]
    filtered = [i for i in pool if i[1] <= max_delta and (not shabbat or i[2]) and (not strike or i[3])]
    if filtered:
        return filtered[0][0], filtered[0][1], filtered[0][2]
    best = min([i for i in pool if (not shabbat or i[2])] or INDOOR_ALTERNATIVES["default"], key=lambda x: x[1])
    return best[0], min(best[1], max_delta), best[2]


def _row_to_proposal(row: PendingSwapModel, replay: bool = False) -> SwapProposal:
    return SwapProposal(
        swap_id=row.swap_id, trip_id=row.trip_id, city=row.city, target_date=row.target_date,
        trigger_type=row.trigger_type, severity=row.severity, reason_he=row.reason_he,
        original_activity=row.original_activity, proposed_activity=row.proposed_activity,
        proposed_indoor=bool(row.proposed_indoor), cost_delta_ils=float(row.cost_delta_ils),
        shabbat_safe=bool(row.shabbat_safe), status=row.status, fallback_used=bool(row.fallback_used),
        owner_id=row.owner_id, idempotent_replay=replay,
    )


def evaluate_live_disruption_swap(req: DisruptionCheckRequest) -> SwapProposal:
    """Evaluate rain/heat/strike triggers and persist pending_hitl proposal (never mutates trip)."""
    _ensure_table()
    city_key = _normalize_city(req.city)
    live_rain, live_temp, fallback_used = _fetch_live_weather_risk(city_key, req.target_date)
    rain = req.rain_probability_override if req.rain_probability_override is not None else (live_rain or 20.0)
    temp = req.temp_c_override if req.temp_c_override is not None else (live_temp or 23.0)
    strike = req.strike_override if req.strike_override is not None else _check_strike_risk(req.city)
    if req.rain_probability_override is not None or req.temp_c_override is not None:
        fallback_used = fallback_used and live_rain is None

    trigger, severity = "NONE", "LOW"
    if req.is_outdoor and rain >= 70.0:
        trigger, severity = "HEAVY_RAIN", ("HIGH" if rain >= 85.0 else "MEDIUM")
    elif req.is_outdoor and temp >= 38.0:
        trigger, severity = "EXTREME_HEAT", ("HIGH" if temp >= 41.0 else "MEDIUM")
    elif strike:
        trigger, severity = "TRANSIT_STRIKE", "HIGH"

    swap_id = f"sw_{uuid.uuid4().hex[:10]}"
    reason_he = TRIGGER_REASONS_HE[trigger].format(rain=rain, temp=temp, city=req.city, date=req.target_date)
    if trigger == "NONE":
        status_val, proposed, delta, shabbat_ok, indoor = "no_action_needed", req.planned_activity, 0.0, True, not req.is_outdoor
    else:
        proposed, delta, shabbat_ok = _pick_alternative(city_key, req.shabbat_observant, req.max_delta_ils, trigger == "TRANSIT_STRIKE")
        status_val, indoor = "pending_hitl", True

    row = PendingSwapModel(
        swap_id=swap_id, trip_id=req.trip_id, owner_id=req.owner_id, city=req.city,
        target_date=req.target_date, trigger_type=trigger, severity=severity, reason_he=reason_he,
        original_activity=req.planned_activity, proposed_activity=proposed, proposed_indoor=indoor,
        cost_delta_ils=round(delta, 2), shabbat_safe=shabbat_ok, status=status_val, fallback_used=fallback_used,
    )
    with get_db_session() as db:
        db.add(row)
        db.commit()
        db.refresh(row)
        return _row_to_proposal(row)


def get_disruption_swap(swap_id: str) -> Optional[SwapProposal]:
    _ensure_table()
    with get_db_session() as db:
        row = db.query(PendingSwapModel).filter(PendingSwapModel.swap_id == swap_id).first()
        return _row_to_proposal(row) if row else None


def confirm_disruption_swap(swap_id: str, decision: str = "approve", actor_id: Optional[str] = None) -> SwapConfirmationResponse:
    """Apply HITL confirmation exactly once with ownership check and double-tap idempotency."""
    _ensure_table()
    with get_db_session() as db:
        row = db.query(PendingSwapModel).filter(PendingSwapModel.swap_id == swap_id).first()
        if not row:
            raise KeyError(f"Swap proposal '{swap_id}' not found")
        if row.owner_id and actor_id != row.owner_id:
            raise PermissionError("Actor does not own this swap proposal")
        if row.status in ("approved", "dismissed", "no_action_needed"):
            msg = "הבקשה כבר אושרה בעבר (אין שינוי כפול)." if row.status == "approved" else ("ההצעה כבר נדחתה בעבר." if row.status == "dismissed" else "אין צורך בהחלפה לפעילות זו.")
            return SwapConfirmationResponse(
                swap_id=row.swap_id, trip_id=row.trip_id, status=row.status, applied_to_itinerary=False,
                idempotent_replay=True, message_he=msg, proposal=_row_to_proposal(row, replay=True),
            )
        target_status = "approved" if decision == "approve" else "dismissed"
        row.status, row.resolved_at = target_status, datetime.now(timezone.utc)
        db.commit()
        db.refresh(row)
        msg = f"אושר! הפעילות עודכנה ל: {row.proposed_activity} (תוספת: ₪{row.cost_delta_ils:.0f})." if target_status == "approved" else "הפעילות המקורית נשמרה ללא שינוי."
        return SwapConfirmationResponse(
            swap_id=row.swap_id, trip_id=row.trip_id, status=target_status,
            applied_to_itinerary=(target_status == "approved"), idempotent_replay=False,
            message_he=msg, proposal=_row_to_proposal(row),
        )


def scan_active_trips_for_disruptions() -> Dict[str, Any]:
    """CronJob entrypoint: scans saved trips cleanly without mutating them."""
    _ensure_table()
    today_il, scanned, created = datetime.now().strftime("%d/%m/%Y"), 0, 0
    try:
        from app.db.models import SavedTripModel

        with get_db_session() as db:
            trips = db.query(SavedTripModel).limit(20).all()
            scanned = len(trips)
            for t in trips:
                dest = str(getattr(t, "destination", "") or "").strip()
                if not dest:
                    continue
                prop = evaluate_live_disruption_swap(DisruptionCheckRequest(
                    trip_id=str(getattr(t, "session_id", None) or getattr(t, "id", "trip")),
                    city=dest, target_date=today_il, planned_activity=f"סיור בוקר פתוח ב{dest}", is_outdoor=True,
                ))
                created += 1 if prop.status == "pending_hitl" else 0
    except Exception as exc:
        logger.warning("Active trip disruption scan fallback: %s", type(exc).__name__)
    return {"scanned_trips": scanned, "proposals_created": created, "fallback_used": True, "run_date": today_il}
