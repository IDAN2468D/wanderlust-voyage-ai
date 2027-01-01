"""Agent #47 — 2-opt city sequencing, Open-Jaw math, and Rail-vs-Flight scorer."""

from datetime import datetime, timedelta
import math
import os
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.api.multi_city_schemas import InterCityLegOption, MultiCityOptimizationResponse, MultiCityRequest, RouteStrategy
from app.tools.rail_corridor_data import (
    FLIGHT_BUFFER_MINUTES, INTERNAL_BAG_FEE_ILS, OFFLINE_FX_FROM_ILS, OPEN_JAW_BAG_FEE_ILS,
    RAIL_BUFFER_MINUTES, RAIL_CORRIDORS, canonical_city, get_hub_info,
)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers between two coordinates."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(min(1.0, a)))


def _fetch_live_fx_from_ils() -> Optional[Dict[str, float]]:
    """Fetch live ILS-based FX rates with strict 5s timeout; returns None on error."""
    try:
        with httpx.Client(timeout=5.0) as client:
            resp = client.get("https://open.er-api.com/v6/latest/ILS")
            resp.raise_for_status()
            rates = resp.json().get("rates", {})
            if float(rates.get("USD", 0)) > 0 and float(rates.get("EUR", 0)) > 0:
                return {"ILS": 1.0, "USD": round(float(rates["USD"]), 4), "EUR": round(float(rates["EUR"]), 4)}
    except Exception:
        return None
    return None


def _resolve_fx() -> Tuple[Dict[str, float], bool]:
    if os.getenv("MULTI_CITY_LIVE_FX") == "1":
        live = _fetch_live_fx_from_ils()
        if live:
            return live, False
    return dict(OFFLINE_FX_FROM_ILS), True


def _edge_km(city_a: str, city_b: str) -> float:
    ha, hb = get_hub_info(city_a), get_hub_info(city_b)
    return haversine_km(ha["lat"], ha["lon"], hb["lat"], hb["lon"])


def optimize_city_order_2opt(origin: str, cities: List[str]) -> List[str]:
    """Sequence cities using nearest-neighbor seed + 2-opt open-path refinement."""
    dedup: List[str] = []
    for raw in cities:
        c = canonical_city(raw)
        if c not in dedup:
            dedup.append(c)
    if len(dedup) <= 2:
        return dedup

    # Anchor start at the city nearest to origin (minimize inbound positioning)
    orig = canonical_city(origin)
    remaining = list(dedup)
    first = min(remaining, key=lambda c: _edge_km(orig, c))
    route = [first]
    remaining.remove(first)
    while remaining:
        nxt = min(remaining, key=lambda c: _edge_km(route[-1], c))
        route.append(nxt)
        remaining.remove(nxt)

    def path_cost(seq: List[str]) -> float:
        return sum(_edge_km(seq[i], seq[i + 1]) for i in range(len(seq) - 1))

    improved = True
    while improved:
        improved = False
        best = path_cost(route)
        for i in range(1, len(route) - 1):
            for j in range(i + 1, len(route)):
                cand = route[:i] + list(reversed(route[i : j + 1])) + route[j + 1 :]
                if path_cost(cand) + 1e-6 < best:
                    route = cand
                    best = path_cost(cand)
                    improved = True
    return route


def allocate_nights(ordered_cities: List[str], total_days: int) -> Dict[str, int]:
    """Distribute nights across ordered cities, summing exactly to total_days."""
    n = len(ordered_cities)
    base, rem = divmod(total_days, n)
    return {city: base + (1 if idx < rem else 0) for idx, city in enumerate(ordered_cities)}


def _build_leg_pair(
    a: str, b: str, travelers: int, checked_bags: int, prefer_rail: bool, depart_dmy: str
) -> Tuple[List[InterCityLegOption], bool, float]:
    dist_km = max(30.0, _edge_km(a, b))
    corridor = RAIL_CORRIDORS.get(frozenset((a, b)))
    if corridor:
        rail_op, rail_min = corridor["operator"], int(corridor["transit_min"])
        rail_base, rail_co2, rail_found = round(corridor["base_ils_pp"] * travelers, 2), round(corridor["co2_kg_pp"] * travelers, 2), True
    else:
        rail_op, rail_min = "Regional High-Speed Rail (Est.)", max(45, int(round((dist_km / 170.0) * 60)))
        rail_base, rail_co2, rail_found = round(max(95.0, dist_km * 0.62) * travelers, 2), round(max(2.0, dist_km * 0.018) * travelers, 2), False

    flight_min = max(45, int(round(35 + (dist_km / 720.0) * 60)))
    flight_base = round(max(210.0, 185.0 + dist_km * 0.42) * travelers, 2)
    flight_bag = round(INTERNAL_BAG_FEE_ILS * checked_bags, 2)
    flight_co2 = round(max(22.0, dist_km * 0.145) * travelers, 2)

    rail_d2d = rail_min + RAIL_BUFFER_MINUTES
    flight_d2d = flight_min + FLIGHT_BUFFER_MINUTES
    flight_total = round(flight_base + flight_bag, 2)

    # Composite score: lower is better (₪ + time penalty; rail gets eco/comfort bonus)
    rail_score = rail_base + rail_d2d * 2.2 - (120.0 if prefer_rail else 0.0)
    flight_score = flight_total + flight_d2d * 2.2
    pick_rail = rail_score <= flight_score or (corridor is not None and dist_km <= 650 and prefer_rail)
    diff_min = flight_d2d - rail_d2d
    diff_ils = flight_total - rail_base

    rail_note = f"רכבת {rail_op}: חיסכון של {max(0, diff_min)} דק' דלת-לדלת (ללא בידוק שדה) ו-₪{abs(diff_ils):,.0f} {'פחות' if diff_ils >= 0 else 'הפרש'} כולל כבודה."
    flight_note = f"טיסה פנימית (+150 דק' שדה/בידוק) כולל ₪{flight_bag:,.0f} עמלת כבודה; מומלצת למרחק {dist_km:,.0f} ק\"מ."
    rail_opt = InterCityLegOption(
        from_city=a, to_city=b, mode="high_speed_rail", operator=rail_op, transit_minutes=rail_min,
        door_to_door_minutes=rail_d2d, base_price_ils=rail_base, baggage_fee_ils=0.0, total_price_ils=rail_base,
        co2_kg=rail_co2, recommended=pick_rail, rationale_he=rail_note, depart_date_dmy=depart_dmy,
    )
    flight_opt = InterCityLegOption(
        from_city=a, to_city=b, mode="internal_flight", operator="Low-Cost / Regional Air (Est.)", transit_minutes=flight_min,
        door_to_door_minutes=flight_d2d, base_price_ils=flight_base, baggage_fee_ils=flight_bag, total_price_ils=flight_total,
        co2_kg=flight_co2, recommended=not pick_rail, rationale_he=flight_note, depart_date_dmy=depart_dmy,
    )
    co2_saved = max(0.0, flight_co2 - rail_co2) if pick_rail else 0.0
    return [rail_opt, flight_opt], (rail_found and pick_rail), round(co2_saved, 2)


def optimize_multi_city_open_jaw_route(raw_req: MultiCityRequest | Dict[str, Any]) -> MultiCityOptimizationResponse:
    """Compute optimal city sequence, open-jaw savings, and door-to-door leg matrix."""
    req = raw_req if isinstance(raw_req, MultiCityRequest) else MultiCityRequest.model_validate(raw_req)
    fx, fx_fallback = _resolve_fx()
    ordered = optimize_city_order_2opt(req.origin_iata, req.cities)
    nights = allocate_nights(ordered, req.total_days)
    start_dt = datetime.strptime(req.start_date, "%d/%m/%Y")
    end_dt = start_dt + timedelta(days=req.total_days)

    legs: List[InterCityLegOption] = []
    all_rail, any_rail, total_co2_saved, total_d2d = True, False, 0.0, 0
    cursor_dt = start_dt
    for idx in range(len(ordered) - 1):
        a, b = ordered[idx], ordered[idx + 1]
        cursor_dt += timedelta(days=nights[a])
        pair, used_known_rail, co2_s = _build_leg_pair(
            a, b, req.travelers, req.checked_bags, req.prefer_rail, cursor_dt.strftime("%d/%m/%Y")
        )
        legs.extend(pair)
        winner = next(o for o in pair if o.recommended)
        all_rail = all_rail and winner.mode == "high_speed_rail"
        any_rail = any_rail or used_known_rail or winner.mode == "high_speed_rail"
        total_co2_saved += co2_s
        total_d2d += winner.door_to_door_minutes

    first_hub, last_hub = get_hub_info(ordered[0]), get_hub_info(ordered[-1])
    bag_intl = OPEN_JAW_BAG_FEE_ILS * req.checked_bags
    open_jaw_flights = round((first_hub["one_way_ils"] + last_hub["one_way_ils"]) * req.travelers + bag_intl * 2, 2)
    leg_total = round(sum(o.total_price_ils for o in legs if o.recommended), 2)
    open_jaw_total = round(open_jaw_flights + leg_total, 2)

    backtrack_dist = _edge_km(ordered[-1], ordered[0])
    backtrack_leg = round((195.0 + backtrack_dist * 0.58) * req.travelers + INTERNAL_BAG_FEE_ILS * req.checked_bags, 2)
    round_trip_flights = round(first_hub["one_way_ils"] * 2 * req.travelers + bag_intl * 2, 2)
    round_trip_total = round(round_trip_flights + leg_total + backtrack_leg, 2)
    savings = round(round_trip_total - open_jaw_total, 2)

    strategy: RouteStrategy = "open_jaw_rail" if (all_rail and savings >= 0) else ("open_jaw_mixed" if any_rail else "round_trip_hub")
    return MultiCityOptimizationResponse(
        ordered_cities=ordered, open_jaw_inbound_iata=first_hub["iata"], open_jaw_outbound_iata=last_hub["iata"],
        open_jaw_total_ils=open_jaw_total, round_trip_plus_backtrack_ils=round_trip_total, savings_ils=savings,
        recommended_strategy=strategy, legs=legs, suggested_nights_per_city=nights, fallback_used=fx_fallback,
        currency=req.currency, fx_rates=fx, start_date=req.start_date, end_date=end_dt.strftime("%d/%m/%Y"),
        total_co2_saved_kg=round(total_co2_saved, 2), total_door_to_door_minutes=total_d2d,
    )


def multi_city_route_agent(cities: List[str], **kwargs: Any) -> Dict[str, Any]:
    """Thin Agent #47 wrapper returning a serialized MultiCityOptimizationResponse."""
    payload = {"cities": cities, "start_date": kwargs.pop("start_date", "15/06/2027"), "total_days": kwargs.pop("total_days", max(4, len(cities) * 3)), **kwargs}
    return optimize_multi_city_open_jaw_route(payload).model_dump()
