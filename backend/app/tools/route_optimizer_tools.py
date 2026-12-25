"""
Pure-Python walking route optimizer (Haversine + Nearest-Neighbor + 2-Opt),
meal-aware DD/MM/YYYY scheduler, and Google My Maps KML XML exporter.
"""
from datetime import date, datetime
import math
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote_plus
from xml.sax.saxutils import escape as xml_escape

EARTH_RADIUS_KM = 6371.0
WALKING_SPEED_KMH = 4.5
CURRENCY_RATES_FROM_USD: Dict[str, float] = {"USD": 1.0, "EUR": 0.92, "ILS": 3.70}


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance in kilometers between two WGS84 coordinates."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi, d_lam = math.radians(lat2 - lat1), math.radians(lng2 - lng1)
    a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2.0) ** 2
    return 2.0 * EARTH_RADIUS_KM * math.asin(min(1.0, math.sqrt(a)))


def convert_from_usd(amount_usd: float, currency: str = "ILS") -> float:
    """Convert a USD base estimate into USD, EUR, or ILS."""
    rate = CURRENCY_RATES_FROM_USD.get((currency or "ILS").upper(), 3.70)
    return round(max(0.0, float(amount_usd)) * rate, 2)


def format_date_il(raw_date: Optional[str] = None) -> str:
    """Normalize an optional ISO or Israeli date string to DD/MM/YYYY."""
    text = (raw_date or "").strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(text, fmt).strftime("%d/%m/%Y")
        except ValueError:
            continue
    return date.today().strftime("%d/%m/%Y")


def total_route_distance_km(
    stops: List[Dict[str, Any]],
    start_coords: Optional[Tuple[float, float]] = None,
) -> float:
    """Calculate total open-path walking distance across ordered stops."""
    if not stops:
        return 0.0
    total = haversine_km(start_coords[0], start_coords[1], float(stops[0]["lat"]), float(stops[0]["lng"])) if start_coords else 0.0
    for i in range(len(stops) - 1):
        total += haversine_km(float(stops[i]["lat"]), float(stops[i]["lng"]), float(stops[i + 1]["lat"]), float(stops[i + 1]["lng"]))
    return round(total, 3)


def _nearest_neighbor_order(
    stops: List[Dict[str, Any]],
    start_coords: Optional[Tuple[float, float]] = None,
) -> List[Dict[str, Any]]:
    remaining = list(stops)
    ordered: List[Dict[str, Any]] = []
    if start_coords is not None:
        cur_lat, cur_lng = start_coords
    else:
        first = remaining.pop(0)
        ordered.append(first)
        cur_lat, cur_lng = float(first["lat"]), float(first["lng"])
    while remaining:
        best_idx = min(range(len(remaining)), key=lambda i: haversine_km(cur_lat, cur_lng, float(remaining[i]["lat"]), float(remaining[i]["lng"])))
        nxt = remaining.pop(best_idx)
        ordered.append(nxt)
        cur_lat, cur_lng = float(nxt["lat"]), float(nxt["lng"])
    return ordered


def optimize_stop_order(
    stops: List[Dict[str, Any]],
    start_coords: Optional[Tuple[float, float]] = None,
    max_passes: int = 40,
) -> List[Dict[str, Any]]:
    """Order stops via nearest-neighbor initialization followed by 2-opt refinement."""
    if len(stops) <= 1:
        return [dict(s) for s in stops]
    route = _nearest_neighbor_order(stops, start_coords)
    if len(route) == 2:
        return [dict(s) for s in route]
    best_dist = total_route_distance_km(route, start_coords)
    fixed_head = 0 if start_coords is not None else 1
    for _ in range(max_passes):
        improved = False
        for i in range(fixed_head, len(route) - 1):
            for j in range(i + 1, len(route)):
                candidate = route[:i] + list(reversed(route[i : j + 1])) + route[j + 1 :]
                cand_dist = total_route_distance_km(candidate, start_coords)
                if cand_dist + 1e-6 < best_dist:
                    route, best_dist, improved = candidate, cand_dist, True
        if not improved:
            break
    return [dict(s) for s in route]


def _fmt_minutes(total_min: int) -> str:
    clamped = total_min % (24 * 60)
    return f"{clamped // 60:02d}:{clamped % 60:02d}"


def build_google_maps_url(name: str, lat: float, lng: float) -> str:
    """Create a deep link to Google Maps for a single coordinate/place."""
    return f"https://www.google.com/maps/search/?api=1&query={quote_plus(f'{name} {lat:.5f},{lng:.5f}'.strip())}"


def build_optimized_day(
    city: str,
    stops: List[Dict[str, Any]],
    trip_date: Optional[str] = None,
    start_address: Optional[str] = None,
    start_coords: Optional[Tuple[float, float]] = None,
    currency: str = "ILS",
    start_hour: int = 9,
) -> Dict[str, Any]:
    """Optimize walking sequence, assign meal-aware time slots, and compute totals."""
    date_header = format_date_il(trip_date)
    original_dist = total_route_distance_km(stops, start_coords)
    ordered = optimize_stop_order(stops, start_coords)
    clock_min, prev_coords, total_walk_min, total_cost, lunch_used = start_hour * 60, start_coords, 0, 0.0, False
    scheduled: List[Dict[str, Any]] = []

    for idx, stop in enumerate(ordered, start=1):
        lat, lng = float(stop["lat"]), float(stop["lng"])
        dist_km = haversine_km(prev_coords[0], prev_coords[1], lat, lng) if prev_coords else 0.0
        walk_min = int(round((dist_km / WALKING_SPEED_KMH) * 60)) if dist_km > 0.05 else 0
        clock_min += walk_min
        total_walk_min += walk_min
        if str(stop.get("category") or "sight") == "restaurant":
            if not lunch_used and clock_min < 12 * 60 + 30:
                clock_min, lunch_used = 12 * 60 + 30, True
            elif lunch_used and 14 * 60 + 30 <= clock_min < 18 * 60 + 30:
                clock_min = 19 * 60
        duration = max(15, min(360, int(stop.get("duration_minutes") or 60)))
        start_time, end_time = _fmt_minutes(clock_min), _fmt_minutes(clock_min + duration)
        clock_min += duration
        localized_cost = convert_from_usd(float(stop.get("estimated_cost_usd") or 0.0), currency)
        total_cost += localized_cost
        scheduled.append({
            **stop, "order_index": idx, "city": city, "currency": currency, "estimated_cost": localized_cost,
            "start_time": start_time, "end_time": end_time, "day_header": date_header,
            "distance_from_prev_km": round(dist_km, 2), "walk_minutes_from_prev": walk_min,
            "google_maps_url": build_google_maps_url(str(stop.get("name") or city), lat, lng),
        })
        prev_coords = (lat, lng)

    opt_dist = total_route_distance_km(scheduled, start_coords)
    return {
        "city": city, "date_formatted": date_header, "start_address": start_address,
        "total_distance_km": round(opt_dist, 2), "estimated_walk_minutes": total_walk_min,
        "distance_saved_km": round(max(0.0, original_dist - opt_dist), 2),
        "currency": currency, "total_estimated_cost": round(total_cost, 2), "stops": scheduled,
    }


def generate_kml(title: str, stops: List[Dict[str, Any]]) -> str:
    """Generate a valid Google My Maps KML 2.2 XML document with pins and a walking path."""
    safe_title = xml_escape(title or "Wanderlust Walking Route")
    placemarks, coords = [], []
    for idx, stop in enumerate(stops, start=1):
        lat, lng = float(stop["lat"]), float(stop["lng"])
        coords.append(f"{lng:.6f},{lat:.6f},0")
        name = xml_escape(f"{idx}. {stop.get('name_he') or stop.get('name') or 'Stop'}")
        slot = f"{stop.get('day_header') or ''} {stop.get('start_time') or ''}-{stop.get('end_time') or ''}".strip()
        desc = xml_escape(f"{slot} | {stop.get('notes') or stop.get('category') or ''}".strip(" |"))
        placemarks.append(
            f"    <Placemark><name>{name}</name><description>{desc}</description>"
            f"<Point><coordinates>{lng:.6f},{lat:.6f},0</coordinates></Point></Placemark>"
        )
    line_block = (
        f"    <Placemark><name>Walking Path</name><styleUrl>#walkRoute</styleUrl>"
        f"<LineString><tessellate>1</tessellate><coordinates>{' '.join(coords)}</coordinates></LineString></Placemark>"
        if len(coords) >= 2 else ""
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2">\n'
        f"  <Document><name>{safe_title}</name>\n"
        '    <Style id="walkRoute"><LineStyle><color>ffbf7b2d</color><width>4</width></LineStyle></Style>\n'
        + "\n".join(placemarks) + (f"\n{line_block}" if line_block else "") + "\n  </Document>\n</kml>\n"
    )
