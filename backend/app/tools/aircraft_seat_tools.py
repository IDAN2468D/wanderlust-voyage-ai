"""Aircraft & Smart Seat Intelligence Advisor engine (Agent #58, <= 200 LOC)."""

from __future__ import annotations

import json
import re
from typing import Any

from app.api.aircraft_seat_schemas import (
    FlightDirection,
    SeatAdvisorRequest,
    SeatAdvisorResponse,
    SeatPriority,
    SeatZoneRecommendation,
)
from app.tools.aircraft_cabin_data import DISCLAIMER_HE, FALLBACK_PROFILE, FLEET_PROFILES

_STAGE_NAME = "AIRCRAFT_SEATS"
_FLIGHT_NUM_RE = re.compile(r"^([A-Z]{2,3}|[A-Z]\d|\d[A-Z])\s*(\d{1,4})?[A-Z]?$")

_MODEL_KEYWORDS: list[tuple[tuple[str, ...], str]] = [
    (("787-9", "787", "789", "788", "78X", "DREAMLINER"), "787-9"),
    (("A350-900", "A350", "359", "35K", "A359"), "A350-900"),
    (("777-300ER", "777-300", "777-200", "777", "77W", "772", "773"), "777-300ER"),
    (("A321NEO", "A321", "32Q", "321"), "A321neo"),
    (("A320NEO", "A320", "32N", "320"), "A320"),
    (("737-900", "737-800", "737 MAX", "737", "738", "739", "7M8"), "737-800"),
]

_CARRIER_PREFIX_MAP: dict[str, str] = {
    "W6": "A321neo", "W4": "A321neo", "W9": "A321neo", "WZZ": "A321neo",
    "FR": "737-800", "RYR": "737-800", "TO": "737-800", "FZ": "737-800",
    "U2": "A320", "EZY": "A320", "EJU": "A320", "EZS": "A320",
    "OS": "A320", "LX": "A320", "LH": "A321neo", "A3": "A321neo",
    "6H": "A321neo", "IZ": "A321neo", "EK": "777-300ER", "UA": "777-300ER",
    "DL": "A350-900", "IB": "A350-900", "VS": "A350-900",
    "AI": "787-9", "BA": "787-9", "AC": "787-9",
}

_AIRLINE_NAME_MAP: tuple[tuple[tuple[str, ...], str], ...] = (
    (("WIZZ", "ויז", "וויז"), "A321neo"),
    (("RYANAIR", "ריינאייר", "ריאנאייר"), "737-800"),
    (("EASYJET", "איזיג'ט", "איזיגט"), "A320"),
    (("EL AL", "ELAL", "אל על", "אלעל"), "787-9"),
    (("EMIRATES", "אמירייטס"), "777-300ER"),
    (("UNITED", "יונייטד"), "777-300ER"),
    (("DELTA", "דלתא"), "A350-900"),
    (("LUFTHANSA", "לופטהנזה"), "A321neo"),
    (("AEGEAN", "אגאן", "אג'יאן"), "A321neo"),
    (("ISRAIR", "ישראייר"), "A320"),
    (("ARKIA", "ארקיע"), "A321neo"),
)

_SUN_SIDE_BY_DIRECTION: dict[FlightDirection, str] = {
    "westbound_europe_us": (
        "צד שמאל (A) מוצל ונעים יותר בטיסות בוקר מערבה מ-TLV "
        "ומומלץ גם לקו חוף ים-תיכוני בהמראה; בצד ימין (F/K) צפוי סינוור צהריים אך שקיעה מרהיבה בצפון האוקיינוס."
    ),
    "eastbound_asia": (
        "צד שמאל (A) עדיף להצללה ונוף רכסי הרים בהטיסה מזרחה בשעות היום; "
        "צד ימין (F/K) חושף זריחה דרמטית וקו חוף אסייתי בהתקרבות לנחיתה."
    ),
    "short_haul": (
        "בהמראה מ-TLV מערבה: צד שמאל (A) מעניק תצפית על קו החוף ותל אביב, "
        "וצד ימין (F/K) מועדף לחזור ל-TLV בשעות אחר הצהריים למניעת שמש ישירה."
    ),
}

PRIORITY_ALIASES: dict[str, SeatPriority] = {
    "legroom": "legroom", "space": "legroom", "רגליים": "legroom", "מרווח": "legroom",
    "quiet_sleep": "quiet_sleep", "quiet": "quiet_sleep", "sleep": "quiet_sleep",
    "שקט": "quiet_sleep", "שינה": "quiet_sleep",
    "window_view": "window_view", "window": "window_view", "view": "window_view",
    "חלון": "window_view", "נוף": "window_view",
    "couple_two_seater": "couple_two_seater", "couple": "couple_two_seater",
    "two": "couple_two_seater", "זוג": "couple_two_seater", "זוגי": "couple_two_seater",
    "fast_exit": "fast_exit", "fast": "fast_exit", "exit": "fast_exit",
    "יציאה": "fast_exit", "מהירה": "fast_exit",
}


def resolve_aircraft_key(raw_query: str) -> tuple[str, bool]:
    """Map an aircraft name, carrier code, or flight number to a fleet key."""
    upper = raw_query.strip().upper()
    if not upper:
        return "737-800", True

    for keywords, fleet_key in _MODEL_KEYWORDS:
        if any(kw in upper for kw in keywords):
            return fleet_key, False

    match = _FLIGHT_NUM_RE.match(upper.split()[0])
    if match:
        prefix, num_str = match.group(1), match.group(2)
        if prefix in ("LY", "ELY"):
            return ("737-800", False) if num_str and int(num_str) >= 200 else ("787-9", False)
        if prefix in _CARRIER_PREFIX_MAP:
            return _CARRIER_PREFIX_MAP[prefix], False

    for tokens, fleet_key in _AIRLINE_NAME_MAP:
        if any(tok in upper for tok in tokens):
            return fleet_key, False

    return "737-800", True


def get_sun_side_recommendation(direction: FlightDirection, aircraft_model: str) -> str:
    """Return RTL Hebrew sun/scenic side guidance for the flight heading."""
    base = _SUN_SIDE_BY_DIRECTION.get(direction, _SUN_SIDE_BY_DIRECTION["westbound_europe_us"])
    return f"{base} (תצורת {aircraft_model})."


def recommend_aircraft_seats(req: SeatAdvisorRequest) -> SeatAdvisorResponse:
    """Evaluate fleet cabin specs and rank best/avoid seats for the traveler."""
    fleet_key, fallback_used = resolve_aircraft_key(req.aircraft_or_flight)
    profile = FALLBACK_PROFILE if fallback_used else FLEET_PROFILES[fleet_key]
    best_tuples = profile["best"].get(req.priority) or profile["best"]["quiet_sleep"]
    model_name = profile["aircraft_model"]
    if fallback_used:
        model_name = f"{model_name} (התאמה כללית ל-{req.aircraft_or_flight})"

    return SeatAdvisorResponse(
        aircraft_model=model_name,
        cabin_layout=profile["cabin_layout"],
        has_wifi=bool(profile["has_wifi"]),
        power_outlets=profile["power_outlets"],
        recommended_side_he=get_sun_side_recommendation(req.direction, profile["aircraft_model"]),
        best_seats=[
            SeatZoneRecommendation(rows_label=lbl, verdict="BEST_PICK", reason_he=rsn)
            for lbl, rsn in best_tuples[:3]
        ],
        avoid_seats=[
            SeatZoneRecommendation(rows_label=lbl, verdict="AVOID", reason_he=rsn)
            for lbl, rsn in profile["avoid"][:3]
        ],
        disclaimer_he=DISCLAIMER_HE,
        seat_pitch_label=profile.get("seat_pitch_label", "30-31 in / 76-79 cm"),
        fallback_used=fallback_used,
    )


def build_seat_advisor_sse_event(response: SeatAdvisorResponse) -> dict[str, Any]:
    """Build structured SSE telemetry payload for [STAGE: AIRCRAFT_SEATS]."""
    return {"stage": _STAGE_NAME, "aircraft_model": response.aircraft_model}


def format_seat_advisor_sse(response: SeatAdvisorResponse) -> str:
    """Serialize the [STAGE: AIRCRAFT_SEATS] telemetry line for StreamingResponse."""
    payload = json.dumps(build_seat_advisor_sse_event(response), ensure_ascii=False)
    return f"data: [STAGE: {_STAGE_NAME}] {payload}\n\n"


def list_supported_fleet() -> list[dict[str, Any]]:
    """Return compact metadata summary of all curated TLV fleet aircraft."""
    return [
        {
            "key": key,
            "aircraft_model": p["aircraft_model"],
            "cabin_layout": p["cabin_layout"],
            "has_wifi": bool(p["has_wifi"]),
            "power_outlets": p["power_outlets"],
            "seat_pitch_label": p["seat_pitch_label"],
            "carriers_note": p["carriers_note"],
        }
        for key, p in FLEET_PROFILES.items()
    ]
