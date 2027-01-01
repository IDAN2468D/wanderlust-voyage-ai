"""City-to-IANA timezone resolver and offline DST fallback table (Agent #50)."""

from __future__ import annotations

from datetime import date, datetime, time
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

CITY_TO_IANA: dict[str, str] = {
    "tel aviv": "Asia/Jerusalem", "תל אביב": "Asia/Jerusalem", "tlv": "Asia/Jerusalem",
    "jerusalem": "Asia/Jerusalem", "ירושלים": "Asia/Jerusalem",
    "tokyo": "Asia/Tokyo", "טוקיו": "Asia/Tokyo", "osaka": "Asia/Tokyo", "אוסקה": "Asia/Tokyo",
    "kyoto": "Asia/Tokyo", "קיוטו": "Asia/Tokyo", "seoul": "Asia/Seoul", "סיאול": "Asia/Seoul",
    "bangkok": "Asia/Bangkok", "בנגקוק": "Asia/Bangkok", "phuket": "Asia/Bangkok",
    "singapore": "Asia/Singapore", "סינגפור": "Asia/Singapore",
    "hong kong": "Asia/Hong_Kong", "הונג קונג": "Asia/Hong_Kong",
    "beijing": "Asia/Shanghai", "shanghai": "Asia/Shanghai", "taipei": "Asia/Taipei",
    "delhi": "Asia/Kolkata", "mumbai": "Asia/Kolkata", "dubai": "Asia/Dubai", "דובאי": "Asia/Dubai",
    "abu dhabi": "Asia/Dubai", "sydney": "Australia/Sydney", "סידני": "Australia/Sydney",
    "melbourne": "Australia/Melbourne", "auckland": "Pacific/Auckland",
    "new york": "America/New_York", "nyc": "America/New_York", "ניו יורק": "America/New_York",
    "boston": "America/New_York", "miami": "America/New_York", "מיאמי": "America/New_York",
    "washington": "America/New_York", "toronto": "America/Toronto", "טורונטו": "America/Toronto",
    "chicago": "America/Chicago", "שיקגו": "America/Chicago", "mexico city": "America/Mexico_City",
    "los angeles": "America/Los_Angeles", "la": "America/Los_Angeles",
    "לוס אנג'לס": "America/Los_Angeles", "לוס אנגלס": "America/Los_Angeles",
    "san francisco": "America/Los_Angeles", "las vegas": "America/Los_Angeles",
    "vancouver": "America/Vancouver", "sao paulo": "America/Sao_Paulo",
    "buenos aires": "America/Argentina/Buenos_Aires",
    "london": "Europe/London", "לונדון": "Europe/London", "dublin": "Europe/Dublin",
    "lisbon": "Europe/Lisbon", "ליסבון": "Europe/Lisbon",
    "paris": "Europe/Paris", "פריז": "Europe/Paris", "rome": "Europe/Rome", "רומא": "Europe/Rome",
    "milan": "Europe/Rome", "מילאנו": "Europe/Rome", "madrid": "Europe/Madrid", "מדריד": "Europe/Madrid",
    "barcelona": "Europe/Barcelona", "ברצלונה": "Europe/Barcelona",
    "amsterdam": "Europe/Amsterdam", "אמסטרדם": "Europe/Amsterdam",
    "berlin": "Europe/Berlin", "ברלין": "Europe/Berlin", "munich": "Europe/Berlin",
    "zurich": "Europe/Zurich", "ציריך": "Europe/Zurich", "vienna": "Europe/Vienna", "וינה": "Europe/Vienna",
    "prague": "Europe/Prague", "פראג": "Europe/Prague", "budapest": "Europe/Budapest", "בודפשט": "Europe/Budapest",
    "athens": "Europe/Athens", "אתונה": "Europe/Athens", "larnaca": "Asia/Nicosia", "לרנקה": "Asia/Nicosia",
    "istanbul": "Europe/Istanbul", "איסטנבול": "Europe/Istanbul", "bucharest": "Europe/Bucharest",
}

# Fallback offsets: (standard_utc_offset, dst_utc_offset, hemisphere)
FALLBACK_UTC_OFFSETS: dict[str, tuple[float, float, str]] = {
    "Asia/Jerusalem": (2.0, 3.0, "north"), "Asia/Nicosia": (2.0, 3.0, "north"),
    "Asia/Tokyo": (9.0, 9.0, "none"), "Asia/Seoul": (9.0, 9.0, "none"),
    "Asia/Bangkok": (7.0, 7.0, "none"), "Asia/Singapore": (8.0, 8.0, "none"),
    "Asia/Hong_Kong": (8.0, 8.0, "none"), "Asia/Shanghai": (8.0, 8.0, "none"),
    "Asia/Taipei": (8.0, 8.0, "none"), "Asia/Kolkata": (5.5, 5.5, "none"),
    "Asia/Dubai": (4.0, 4.0, "none"), "Australia/Sydney": (10.0, 11.0, "south"),
    "Australia/Melbourne": (10.0, 11.0, "south"), "Pacific/Auckland": (12.0, 13.0, "south"),
    "America/New_York": (-5.0, -4.0, "north"), "America/Toronto": (-5.0, -4.0, "north"),
    "America/Chicago": (-6.0, -5.0, "north"), "America/Mexico_City": (-6.0, -6.0, "none"),
    "America/Los_Angeles": (-8.0, -7.0, "north"), "America/Vancouver": (-8.0, -7.0, "north"),
    "America/Sao_Paulo": (-3.0, -3.0, "none"), "America/Argentina/Buenos_Aires": (-3.0, -3.0, "none"),
    "Europe/London": (0.0, 1.0, "north"), "Europe/Dublin": (0.0, 1.0, "north"),
    "Europe/Lisbon": (0.0, 1.0, "north"), "Europe/Paris": (1.0, 2.0, "north"),
    "Europe/Rome": (1.0, 2.0, "north"), "Europe/Madrid": (1.0, 2.0, "north"),
    "Europe/Barcelona": (1.0, 2.0, "north"), "Europe/Amsterdam": (1.0, 2.0, "north"),
    "Europe/Berlin": (1.0, 2.0, "north"), "Europe/Zurich": (1.0, 2.0, "north"),
    "Europe/Vienna": (1.0, 2.0, "north"), "Europe/Prague": (1.0, 2.0, "north"),
    "Europe/Budapest": (1.0, 2.0, "north"), "Europe/Athens": (2.0, 3.0, "north"),
    "Europe/Istanbul": (3.0, 3.0, "none"), "Europe/Bucharest": (2.0, 3.0, "north"),
}


def resolve_destination_tz(city: str, explicit_tz: Optional[str] = None) -> tuple[str, bool]:
    """Resolve an IANA timezone name from an explicit value or city name."""
    if explicit_tz and explicit_tz.strip():
        return explicit_tz.strip(), False
    normalized = " ".join((city or "").strip().lower().split())
    if normalized in CITY_TO_IANA:
        return CITY_TO_IANA[normalized], False
    for key, tz_name in CITY_TO_IANA.items():
        if key in normalized or (len(normalized) >= 3 and normalized in key):
            return tz_name, False
    return "UTC", True


def _fallback_offset_hours(tz_name: str, target_date: date) -> float:
    std_off, dst_off, hemi = FALLBACK_UTC_OFFSETS.get(tz_name, (0.0, 0.0, "none"))
    if hemi == "north" and 4 <= target_date.month <= 10:
        return dst_off
    if hemi == "south" and (target_date.month >= 10 or target_date.month <= 3):
        return dst_off
    return std_off


def get_utc_offset_hours(tz_name: str, target_date: date, local_hour: int = 12) -> tuple[float, bool]:
    """Return UTC offset in hours using zoneinfo with deterministic offline fallback."""
    dt_naive = datetime.combine(target_date, time(hour=max(0, min(23, local_hour))))
    try:
        offset = dt_naive.replace(tzinfo=ZoneInfo(tz_name)).utcoffset()
        if offset is not None:
            return offset.total_seconds() / 3600.0, False
    except (ZoneInfoNotFoundError, KeyError, ValueError):
        pass
    return _fallback_offset_hours(tz_name, target_date), True


def compute_tz_delta_hours(
    origin_tz: str,
    dest_tz: str,
    dep_date: date,
    arrival_hour: int = 10,
) -> tuple[float, bool]:
    """Compute signed timezone shift (destination minus origin) in hours."""
    origin_off, fb_origin = get_utc_offset_hours(origin_tz, dep_date, local_hour=12)
    dest_off, fb_dest = get_utc_offset_hours(dest_tz, dep_date, local_hour=arrival_hour)
    return round(dest_off - origin_off, 2), (fb_origin or fb_dest)
