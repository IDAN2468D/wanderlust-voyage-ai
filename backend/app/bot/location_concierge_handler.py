"""
Telegram Live Location Concierge Handler (`location_concierge_handler.py`).
Processes `message.location` strictly in memory — ZERO GPS persistence or logging.
Uses Haversine hub matching (TLV + 20 global cities) and culinary/transit/sentinel tools.
"""
import asyncio
import html
import json
import logging
import math
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("telegram_location_concierge")

_EARTH_RADIUS_KM = 6371.0
_HUB_MATCH_RADIUS_KM = 80.0

# (hub_id, display_he, display_en, lat, lon) — TLV + top 20 global cities
GLOBAL_HUBS: List[Tuple[str, str, str, float, float]] = [
    ("tlv", "תל אביב", "Tel Aviv", 32.0853, 34.7818),
    ("rom", "רומא", "Rome", 41.9028, 12.4964),
    ("par", "פריז", "Paris", 48.8566, 2.3522),
    ("lon", "לונדון", "London", 51.5074, -0.1278),
    ("bcn", "ברצלונה", "Barcelona", 41.3874, 2.1686),
    ("tyo", "טוקיו", "Tokyo", 35.6762, 139.6503),
    ("nyc", "ניו יורק", "New York", 40.7128, -74.0060),
    ("ath", "אתונה", "Athens", 37.9838, 23.7275),
    ("ams", "אמסטרדם", "Amsterdam", 52.3676, 4.9041),
    ("ber", "ברלין", "Berlin", 52.5200, 13.4050),
    ("mad", "מדריד", "Madrid", 40.4168, -3.7038),
    ("lis", "ליסבון", "Lisbon", 38.7223, -9.1393),
    ("vie", "וינה", "Vienna", 48.2082, 16.3738),
    ("prg", "פראג", "Prague", 50.0755, 14.4378),
    ("bud", "בודפשט", "Budapest", 47.4979, 19.0402),
    ("zrh", "ציריך", "Zurich", 47.3769, 8.5417),
    ("mil", "מילאנו", "Milan", 45.4642, 9.1900),
    ("dxb", "דובאי", "Dubai", 25.2048, 55.2708),
    ("bkk", "בנגקוק", "Bangkok", 13.7563, 100.5018),
    ("sin", "סינגפור", "Singapore", 1.3521, 103.8198),
    ("lax", "לוס אנג'לס", "Los Angeles", 34.0522, -118.2437),
]


def _esc(value: Any) -> str:
    return html.escape(str(value or ""), quote=False)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers between two coordinates."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * _EARTH_RADIUS_KM * math.asin(min(1.0, math.sqrt(a)))


def match_nearest_hub(lat: float, lon: float, max_km: float = _HUB_MATCH_RADIUS_KM) -> Dict[str, Any]:
    """Match GPS coordinates to nearest hub within `max_km`, else generic zone."""
    best = min(GLOBAL_HUBS, key=lambda hub: haversine_km(lat, lon, hub[3], hub[4]))
    dist_km = round(haversine_km(lat, lon, best[3], best[4]), 1)
    is_match = dist_km <= max_km
    return {
        "hub_id": best[0] if is_match else "generic",
        "city_he": best[1] if is_match else "אזור מיקום מותאם",
        "city_en": best[2] if is_match else "Custom Location Zone",
        "nearest_hub_he": best[1],
        "nearest_hub_en": best[2],
        "distance_km": dist_km,
        "is_hub_match": is_match,
    }


def _safe_json_call(fn: Any, *args: Any) -> Dict[str, Any]:
    try:
        raw = fn(*args)
        parsed = json.loads(raw) if isinstance(raw, str) else raw
        return parsed if isinstance(parsed, dict) else {}
    except Exception as exc:
        logger.warning("Location tool fallback (%s): %s", getattr(fn, "__name__", "tool"), type(exc).__name__)
        return {}


def _gather_local_intel(city_he: str, is_hub_match: bool) -> Dict[str, Any]:
    """Query culinary, transit, and Ground Sentinel tools with deterministic fallback."""
    dest = city_he if is_hub_match else "היעד הנוכחי"
    out: Dict[str, Any] = {"culinary": {}, "transit": {}, "sentinel": {}}
    loaders = (
        ("culinary", "app.tools.culinary_tools", "get_culinary_guide"),
        ("transit", "app.tools.transit_tools", "get_transit_guide"),
        ("sentinel", "app.tools.sentinel_tools", "get_ground_sentinel_alerts"),
    )
    for key, mod_name, fn_name in loaders:
        try:
            fn = getattr(__import__(mod_name, fromlist=[fn_name]), fn_name)
            out[key] = _safe_json_call(fn, dest)
        except Exception:
            out[key] = {}
    return out


def _build_nav_keyboard(lat: float, lon: float) -> Dict[str, Any]:
    coords = f"{lat:.6f},{lon:.6f}"
    maps_url = f"https://www.google.com/maps/search/?api=1&query={coords}"
    waze_url = f"https://waze.com/ul?ll={coords}&navigate=yes"
    chabad_url = f"https://www.google.com/maps/search/Chabad+kosher/@{coords},14z"
    return {
        "inline_keyboard": [
            [
                {"text": "🗺️ פתח ב-Google Maps", "url": maps_url},
                {"text": "🚗 נווט עם Waze", "url": waze_url},
            ],
            [{"text": "🕎 כשר / בית חב\"ד בסביבה", "url": chabad_url}],
        ]
    }


def _render_location_card_html(hub: Dict[str, Any], intel: Dict[str, Any]) -> str:
    """Build native Hebrew RTL HTML card without persisting coordinates."""
    city_he = _esc(hub["city_he"])
    dist = hub["distance_km"]
    extra = f" (~{dist} ק\"מ מהמרכז)" if hub["is_hub_match"] else f" (קרוב ל{_esc(hub['nearest_hub_he'])}, {dist} ק\"מ)"
    lines = [f"📍 <b>קונסיירז' מיקום חי — {city_he}</b>{extra}", ""]

    kosher = list((intel.get("culinary") or {}).get("kosher_options") or [])
    if kosher and isinstance(kosher[0], dict):
        k_name = _esc(kosher[0].get("name") or f"בית חב\"ד {hub['city_he']}")
        k_addr = _esc(kosher[0].get("address") or kosher[0].get("type") or "מרכז העיר")
        lines.append(f"🍽️ <b>כשר / חב\"ד מומלץ:</b> {k_name} (<code>{k_addr}</code>)")
    else:
        lines.append(f"🍽️ <b>כשר / חב\"ד:</b> בדקו אפשרויות כשרות ב{city_he} דרך הכפתור מטה.")

    transit = intel.get("transit") or {}
    pass_name = _esc(transit.get("pass_name") or "כרטיס תחבורה ציבורית מקומי")
    main_lines = [str(x) for x in list(transit.get("main_transit_lines") or [])[:2] if x]
    t_str = f"🚇 <b>תחבורה:</b> {pass_name}" + (f" | {_esc(' · '.join(main_lines))}" if main_lines else "")
    lines.append(t_str)
    if transit.get("local_transit_tip"):
        lines.append(f"   <i>{_esc(transit['local_transit_tip'])}</i>")

    sentinel = intel.get("sentinel") or {}
    badge = _esc(sentinel.get("safety_badge") or "ערנות רגילה לתיירים")
    strike = _esc(sentinel.get("strike_risk_index") or "נמוך")
    lines.extend(["", f"🛡️ <b>Ground Sentinel:</b> {badge} | שביתות: <code>{strike}</code>"])
    advisories = list(sentinel.get("security_advisories") or [])
    if advisories:
        lines.append(f"• {_esc(advisories[0])}")
    if sentinel.get("embassy_emergency_contact"):
        lines.append(f"📞 {_esc(sentinel['embassy_emergency_contact'])}")

    lines.extend(["", "<i>🔒 פרטיות: מיקום ה-GPS מעובד בזיכרון בלבד ואינו נשמר או מתועד.</i>"])
    return "\n".join(lines)[:4096]


def _extract_valid_coords(location: Any) -> Optional[Tuple[float, float]]:
    if not isinstance(location, dict):
        return None
    try:
        lat, lon = float(location["latitude"]), float(location["longitude"])
    except (KeyError, TypeError, ValueError):
        return None
    if not (math.isfinite(lat) and math.isfinite(lon)):
        return None
    return (lat, lon) if (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0) else None


async def handle_location_update(client: Any, msg: Dict[str, Any]) -> Dict[str, Any]:
    """Handle Telegram `message.location` update without logging or persisting raw GPS."""
    chat_id = str((msg.get("chat") or {}).get("id") or "")
    coords = _extract_valid_coords(msg.get("location"))
    if not chat_id or coords is None:
        if chat_id:
            await client.send_message(chat_id, "⚠️ לא ניתן לקרוא את קואורדינטות המיקום. נסו לשלוח שיתוף מיקום מחדש.")
        return {"status": "ignored", "action": "location_invalid", "chat_id": chat_id}

    lat, lon = coords
    if hasattr(client, "send_chat_action"):
        await client.send_chat_action(chat_id, "typing")
    hub = match_nearest_hub(lat, lon)
    intel = await asyncio.to_thread(_gather_local_intel, hub["city_he"], hub["is_hub_match"])
    markup = _build_nav_keyboard(lat, lon)
    await client.send_message(chat_id, _render_location_card_html(hub, intel), reply_markup=markup)
    # Privacy law: log ONLY resolved hub id/match status — NEVER raw lat/lon.
    logger.info("Location concierge served hub=%s is_hub_match=%s", hub["hub_id"], hub["is_hub_match"])
    row = markup["inline_keyboard"][0]
    return {
        "status": "ok", "action": "location", "chat_id": chat_id,
        "hub_id": hub["hub_id"], "destination": hub["city_he"], "destination_en": hub["city_en"],
        "distance_km": hub["distance_km"], "is_hub_match": hub["is_hub_match"],
        "maps_url": row[0]["url"], "waze_url": row[1]["url"],
    }
