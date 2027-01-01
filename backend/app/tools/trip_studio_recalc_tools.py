"""Deterministic <50ms recalculation engine for Trip Studio (Agent #59).

Recomputes daily/total costs (ILS), Haversine transit/walking minutes between
consecutive geo-tagged activities, pacing overload warnings (>4 stops/day),
and live Shabbat/Halacha conflict gates without any external HTTP or LLM calls.
"""

from __future__ import annotations

from app.api.trip_studio_schemas import (
    StudioActivityItem,
    StudioConflictAlert,
    StudioDayPlan,
    TripStudioRecalcRequest,
    TripStudioRecalcResponse,
)
from app.tools.route_optimizer_tools import haversine_km

STAGE_NAME = "TRIP_STUDIO_RECALC"
MAX_ACTIVITIES_PER_DAY = 4
WALKING_THRESHOLD_KM = 2.0
WALKING_SPEED_KMH = 4.5
URBAN_TRANSIT_SPEED_KMH = 18.0
TRANSIT_BOARDING_BUFFER_MIN = 8
MIN_LEG_MINUTES = 5
MICRO_MOVE_KM = 0.05

_SLOT_ORDER: dict[str, int] = {
    "morning": 0,
    "afternoon": 1,
    "evening": 2,
}

_SLOT_LABELS_HE: dict[str, str] = {
    "morning": "בוקר",
    "afternoon": "צהריים",
    "evening": "ערב",
}


def estimate_leg_minutes(dist_km: float) -> int:
    """Convert inter-stop Haversine distance (km) into realistic transit/walk minutes."""
    if dist_km < MICRO_MOVE_KM:
        return 0
    if dist_km <= WALKING_THRESHOLD_KM:
        return max(MIN_LEG_MINUTES, round((dist_km / WALKING_SPEED_KMH) * 60.0))
    return max(MIN_LEG_MINUTES, round((dist_km / URBAN_TRANSIT_SPEED_KMH) * 60.0) + TRANSIT_BOARDING_BUFFER_MIN)


def estimate_day_transit_minutes(activities: list[StudioActivityItem]) -> int:
    """Sum estimated transit/walking minutes across consecutive geo-tagged stops."""
    ordered = sorted(
        (
            (idx, item)
            for idx, item in enumerate(activities)
            if item.lat is not None and item.lon is not None
        ),
        key=lambda pair: (_SLOT_ORDER.get(pair[1].slot, 99), pair[0]),
    )
    if len(ordered) < 2:
        return 0

    total_min = 0
    for (_, prev_item), (_, next_item) in zip(ordered, ordered[1:]):
        dist_km = haversine_km(
            float(prev_item.lat),  # type: ignore[arg-type]
            float(prev_item.lon),  # type: ignore[arg-type]
            float(next_item.lat),  # type: ignore[arg-type]
            float(next_item.lon),  # type: ignore[arg-type]
        )
        total_min += estimate_leg_minutes(dist_km)
    return total_min


def _check_shabbat_conflicts(day: StudioDayPlan) -> list[StudioConflictAlert]:
    """Flag paid/motorized activities on Friday afternoon/evening or Saturday daytime."""
    alerts: list[StudioConflictAlert] = []
    for item in day.activities:
        if not item.requires_transport_or_ticket:
            continue
        is_fri_cutoff = day.weekday == "Fri" and item.slot in ("afternoon", "evening")
        is_sat_day = day.weekday == "Sat" and item.slot in ("morning", "afternoon")
        if is_fri_cutoff or is_sat_day:
            slot_he = _SLOT_LABELS_HE.get(item.slot, item.slot)
            day_label_he = "יום שישי" if day.weekday == "Fri" else "שבת"
            alerts.append(
                StudioConflictAlert(
                    day_number=day.day_number,
                    severity="BLOCKER",
                    code="SHABBAT_CUTOFF",
                    message_he=(
                        f"התראה בשבת ({day_label_he} {slot_he}, {day.date_str}): "
                        f"הפעילות '{item.title}' דורשת תחבורה או כרטיס בתשלום. מומלץ להעבירה ליום חול."
                    ),
                )
            )
    return alerts


def recalculate_drag_drop_itinerary(request: TripStudioRecalcRequest) -> TripStudioRecalcResponse:
    """Recalculate costs, Haversine transit minutes, pacing, and Shabbat conflicts."""
    daily_totals: dict[int, float] = {}
    daily_transit: dict[int, int] = {}
    conflicts: list[StudioConflictAlert] = []

    for day in request.days:
        day_sum = round(sum(float(item.cost_ils) for item in day.activities), 2)
        daily_totals[day.day_number] = day_sum
        daily_transit[day.day_number] = estimate_day_transit_minutes(day.activities)

        if request.shabbat_observant:
            conflicts.extend(_check_shabbat_conflicts(day))

        if len(day.activities) > MAX_ACTIVITIES_PER_DAY:
            conflicts.append(
                StudioConflictAlert(
                    day_number=day.day_number,
                    severity="WARNING",
                    code="DAY_OVERLOADED",
                    message_he=(
                        f"יום {day.day_number} ({day.date_str}) עמוס מדי: "
                        f"{len(day.activities)} פעילויות (מומלץ עד {MAX_ACTIVITIES_PER_DAY} תחנות מרכזיות ביום)."
                    ),
                )
            )

    total_cost = round(sum(daily_totals.values()), 2)
    budget_delta = round(total_cost - float(request.budget_cap_ils), 2)

    if budget_delta > 0:
        conflicts.append(
            StudioConflictAlert(
                day_number=0,
                severity="WARNING",
                code="BUDGET_OVERRUN",
                message_he=(
                    f"חריגה מהתקציב: עלות הטיול ₪{total_cost:,.0f} גבוהה מתקרת "
                    f"₪{request.budget_cap_ils:,.0f} ב-₪{budget_delta:,.0f}."
                ),
            )
        )

    is_valid = not any(alert.severity == "BLOCKER" for alert in conflicts)
    return TripStudioRecalcResponse(
        total_cost_ils=total_cost,
        budget_delta_ils=budget_delta,
        daily_totals_ils=daily_totals,
        daily_transit_minutes=daily_transit,
        conflicts=conflicts,
        is_valid=is_valid,
    )


def build_studio_sse_stage_payload(response: TripStudioRecalcResponse) -> dict[str, object]:
    """Build standard [STAGE: TRIP_STUDIO_RECALC] SSE telemetry payload."""
    return {
        "agent": "trip_studio_recalc_agent",
        "stage": STAGE_NAME,
        "title": "[STAGE: TRIP_STUDIO_RECALC] חישוב מחדש של תקציב, תחבורה ושבת",
        "total_cost_ils": response.total_cost_ils,
        "conflicts_count": len(response.conflicts),
        "is_valid": response.is_valid,
    }
