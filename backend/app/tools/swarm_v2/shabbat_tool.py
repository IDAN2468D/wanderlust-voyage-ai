"""Agent #44 (/shabbat): Dynamic Shabbat times, kosher spots, and T-2h checklist."""
from __future__ import annotations

import html
import math
import re
from datetime import date, datetime, timedelta
from typing import Any

from app.tools.swarm_v2.schemas import KosherSpot, ShabbatResponse, sanitize_text

# (lat, lon, std_tz_offset, uses_dst, candle_min_before_sunset, aliases)
_CITIES: dict[str, tuple[float, float, float, bool, int, tuple[str, ...]]] = {
    "jerusalem": (31.7683, 35.2137, 2.0, True, 40, ("jerusalem", "ירושלים")),
    "tel aviv": (32.0853, 34.7818, 2.0, True, 20, ("tel aviv", "tel-aviv", "תל אביב", "ת\"א")),
    "paris": (48.8566, 2.3522, 1.0, True, 18, ("paris", "פריז")),
    "london": (51.5074, -0.1278, 0.0, True, 18, ("london", "לונדון")),
    "rome": (41.9028, 12.4964, 1.0, True, 18, ("rome", "roma", "רומא")),
    "prague": (50.0755, 14.4378, 1.0, True, 18, ("prague", "פראג")),
    "budapest": (47.4979, 19.0402, 1.0, True, 18, ("budapest", "בודפשט")),
    "athens": (37.9838, 23.7275, 2.0, True, 18, ("athens", "אתונה")),
    "barcelona": (41.3874, 2.1686, 1.0, True, 18, ("barcelona", "ברצלונה")),
    "tokyo": (35.6762, 139.6503, 9.0, False, 18, ("tokyo", "טוקיו")),
    "new york": (40.7128, -74.0060, -5.0, True, 18, ("new york", "nyc", "ניו יורק")),
    "dubai": (25.2048, 55.2708, 4.0, False, 18, ("dubai", "דובאי")),
    "bangkok": (13.7563, 100.5018, 7.0, False, 18, ("bangkok", "בנגקוק")),
    "lisbon": (38.7223, -9.1393, 0.0, True, 18, ("lisbon", "ליסבון")),
    "amsterdam": (52.3676, 4.9041, 1.0, True, 18, ("amsterdam", "אמסטרדם")),
    "berlin": (52.5200, 13.4050, 1.0, True, 18, ("berlin", "ברלין")),
    "vienna": (48.2082, 16.3738, 1.0, True, 18, ("vienna", "וינה")),
}

# Tuple format: (name, kind, distance_km, walk_minutes, certification, address)
_SPOTS: dict[str, list[tuple[str, str, float, int, str, str]]] = {
    "jerusalem": [("Chabad Old City", "chabad", 0.6, 8, "Chabad · ארוחות שבת בהזמנה", "Jewish Quarter, Old City"), ("Morduch Kosher Kitchen", "restaurant", 0.9, 12, "Mehadrin Jerusalem", "Agripas St 70"), ("Marzipan Bakery", "bakery", 1.1, 14, "Badatz · חלות ומאפים", "Agripas St 44")],
    "tel aviv": [("Chabad Central Tel Aviv", "chabad", 0.5, 7, "Chabad · תפילות וקידוש", "Bar Kochva St 18"), ("Maganda Kosher", "restaurant", 0.8, 10, "Rabbanut Tel Aviv", "Rabbi Meir St 26"), ("Lahat Kosher Market", "market", 1.2, 15, "Mehadrin", "Ben Yehuda St 112")],
    "paris": [("Beth Chabad du Marais", "chabad", 0.5, 7, "Chabad · קידוש וארוחות", "Rue des Rosiers 17"), ("L'As du Fallafel", "restaurant", 0.6, 8, "Beth Din Paris", "Rue des Rosiers 34"), ("Chez Marianne", "restaurant", 0.7, 9, "Kosher style · לברר הכשר", "Rue des Hospitalières")],
    "london": [("Chabad Bloomsbury", "chabad", 0.8, 10, "Chabad · מניין והרשמה מראש", "32 Woburn Pl"), ("Met Su Yan Kosher", "restaurant", 1.3, 17, "KLBD", "134 Golders Green Rd"), ("Grodzinski Bakery", "bakery", 1.5, 19, "KLBD · חלות לשבת", "91 Dunsmure Rd")],
    "rome": [("Chabad Piazza Bologna", "chabad", 1.4, 18, "Chabad Rome", "Via Orazio 10"), ("Ba'Ghetto", "restaurant", 0.4, 5, "Rabbinate of Rome", "Via del Portico d'Ottavia 57"), ("Boccione Kosher Bakery", "bakery", 0.5, 6, "Rabbinate of Rome", "Via del Portico d'Ottavia 1")],
    "prague": [("Chabad Center Prague", "chabad", 0.4, 5, "Chabad · מסעדה כשרה צמודה", "U Milosrdných 6"), ("King Solomon", "restaurant", 0.6, 8, "Glatt Kosher · Chief Rabbinate", "Široká 8"), ("Uhelna Kosher Grill", "restaurant", 0.9, 12, "Kosher · Chabad supervised", "Josefov district")],
    "budapest": [("Chabad Keren Or", "chabad", 0.5, 6, "Chabad · תפילות וארוחות שבת", "Károly krt. 20"), ("Carmel Kosher Restaurant", "restaurant", 0.7, 9, "EMIH Glatt Kosher", "Kazinczy u. 31"), ("Kőleves Kosher Market", "market", 0.8, 10, "EMIH", "Kazinczy u. 41")],
    "athens": [("Chabad of Athens", "chabad", 0.4, 5, "Chabad · קידוש ובשרים מהדרין", "Aisopou 10, Psiri"), ("Gostijo Kosher", "restaurant", 0.4, 5, "Chabad Athens Glatt", "Aisopou 10"), ("King David Bakery", "bakery", 0.9, 11, "Kosher Athens", "Monastiraki Square area")],
    "barcelona": [("Chabad Barcelona", "chabad", 1.0, 13, "Chabad · הרשמה אונליין", "Carrer de Joan Gamper 27"), ("Maccabi Kosher", "restaurant", 0.5, 7, "Glatt Kosher · Lubavitch", "La Rambla 79")],
    "tokyo": [("Chabad House Tokyo", "chabad", 1.2, 15, "Chabad · ארוחות שבת חמות", "3-14-35 Takanawa, Minato"), ("Chana's Place Kosher", "restaurant", 1.4, 18, "Glatt Kosher · בהזמנה", "Minami-Azabu, Minato")],
    "new york": [("Chabad Midtown", "chabad", 0.5, 6, "Chabad · מניין כל שעה", "509 Fifth Ave"), ("Mendel's Deli", "restaurant", 0.7, 9, "OU Glatt", "Midtown Manhattan"), ("Zabar's Kosher Section", "market", 1.6, 20, "OU (מוצרים מסומנים)", "2245 Broadway")],
    "dubai": [("Chabad UAE Center", "chabad", 1.1, 14, "Chabad · שיעורים וארוחות", "Al Wasl / Jumeirah area"), ("Elli's Kosher Kitchen", "restaurant", 1.3, 16, "EAKC Mehadrin", "Downtown Dubai")],
    "bangkok": [("Chabad House Bangkok", "chabad", 0.6, 8, "Chabad · מסעדה ובית כנסת", "96 Ram Buttri Rd, Khao San"), ("Beit Chabad Sukhumvit", "restaurant", 1.7, 21, "Chabad Thailand", "Sukhumvit Soi 18-1")],
    "lisbon": [("Chabad Lisbon", "chabad", 1.1, 14, "Chabad · בהרשמה מראש", "Rua da Escola Politécnica"), ("Shabbat Lisbon Deli", "market", 1.3, 16, "Kosher supervised", "Marquês de Pombal area")],
    "amsterdam": [("Chabad Amsterdam Center", "chabad", 1.2, 15, "Chabad · מניין תיירים", "De Lairessestraat 10"), ("HaCarmel Kosher", "restaurant", 1.5, 19, "Glatt · Chief Rabbinate NL", "Amstelveenseweg 224")],
    "berlin": [("Chabad Berlin", "chabad", 1.1, 14, "Chabad · קמפוס ומסעדה", "Münstersche Str. 6"), ("Bleibergs Kosher Cafe", "restaurant", 1.3, 17, "ORD Kosher", "Nürnberger Str. 45")],
    "vienna": [("Chabad Vienna", "chabad", 0.9, 12, "Chabad · מניין וקידוש", "Leopoldstadt, 2nd District"), ("Alef Alef Kosher", "restaurant", 0.6, 8, "Chief Rabbinate Vienna", "Seitenstettengasse 2")],
}

SHABBAT_T2H_CHECKLIST: list[str] = [
    "מפתח מכני לחדר המלון (ללא כרטיס מגנטי אלקטרוני).",
    "הורדת מפות אופליין לטלפון ושמירת כתובת בית חב\"ד.",
    "בדיקת מעלית שבת / קומה נמוכה וכיבוי חיישני תאורה אוטומטיים.",
    "בדיקת סטטוס טיסות וצ'ק-אין (במיוחד להמראות מוצאי שבת / ראשון).",
    "הצטיידות במים, חלות וארוחות כשרות לפני כניסת שבת.",
]


def _resolve_city(city: str) -> tuple[str, tuple[float, float, float, bool, int, tuple[str, ...]]]:
    low = sanitize_text(city, 80).lower()
    for key, meta in _CITIES.items():
        if key in low or any(alias in low for alias in meta[5]):
            return key, meta
    return low or "tel aviv", (32.08, 34.78, 2.0, True, 18, ())


def _resolve_shabbat_friday(target_date: str | None) -> date:
    base = date.today()
    if target_date:
        try:
            base = datetime.strptime(target_date.strip(), "%Y-%m-%d").date()
        except ValueError:
            pass
    wd = base.weekday()  # Mon=0 .. Fri=4, Sat=5, Sun=6
    if wd == 5:
        return base - timedelta(days=1)
    if wd == 6:
        return base + timedelta(days=5)
    return base + timedelta(days=4 - wd)


def _solar_sunset_iso(day: date, lat: float, lon: float, std_tz: float, uses_dst: bool, offset_min: int) -> str:
    doy = day.timetuple().tm_yday
    g = 2.0 * math.pi / 365.0 * (doy - 1)
    eq = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    decl = 0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g)
    lat_r = math.radians(lat)
    cos_ha = max(-0.98, min(0.98, (math.cos(math.radians(90.833)) / (math.cos(lat_r) * math.cos(decl))) - math.tan(lat_r) * math.tan(decl)))
    ha_deg = math.degrees(math.acos(cos_ha))
    tz = std_tz + (1.0 if uses_dst and 4 <= day.month <= 10 else 0.0)
    total_min = int(round(720.0 - 4.0 * (lon - ha_deg) - eq + tz * 60.0 + offset_min))
    total_min = max(0, min(1439, total_min))
    hh, mm = divmod(total_min, 60)
    sign = "+" if tz >= 0 else "-"
    tz_h = int(abs(tz))
    return f"{day.isoformat()}T{hh:02d}:{mm:02d}:00{sign}{tz_h:02d}:00"


def get_shabbat_concierge(city: str, target_date: str | None = None, max_walk_km: float = 1.8) -> ShabbatResponse:
    """Compute Friday candle-lighting, Havdalah, nearby kosher spots, and T-2h checklist."""
    display_city = sanitize_text(city, 80) or "Jerusalem"
    key, (lat, lon, std_tz, uses_dst, candle_before, _) = _resolve_city(display_city)
    friday = _resolve_shabbat_friday(target_date)
    saturday = friday + timedelta(days=1)
    candle_iso = _solar_sunset_iso(friday, lat, lon, std_tz, uses_dst, -candle_before)
    havdalah_iso = _solar_sunset_iso(saturday, lat, lon, std_tz, uses_dst, 42)
    raw_spots = _SPOTS.get(key) or [(f"Chabad House {display_city}", "chabad", 1.1, 14, "Chabad · לברר זמנים מקומיים", "City Center")]
    cap_km = max(0.1, min(5.0, float(max_walk_km)))
    spots = [
        KosherSpot(name=n, kind=k, distance_km=d, walk_minutes=wm, certification=cert, address=addr)
        for n, k, d, wm, cert, addr in raw_spots
        if d <= cap_km
    ]
    return ShabbatResponse(
        city=display_city,
        target_date=friday.isoformat(),
        candle_lighting_iso=candle_iso,
        havdalah_iso=havdalah_iso,
        spots=spots,
        checklist=list(SHABBAT_T2H_CHECKLIST),
    )


def format_shabbat_card_html(resp: ShabbatResponse) -> tuple[str, dict[str, Any]]:
    """Render Telegram HTML card and inline T-2h reminder keyboard for ShabbatResponse."""
    city_esc = html.escape(resp.city)
    candle_hhmm = resp.candle_lighting_iso[11:16] if len(resp.candle_lighting_iso) >= 16 else resp.candle_lighting_iso
    havdalah_hhmm = resp.havdalah_iso[11:16] if len(resp.havdalah_iso) >= 16 else resp.havdalah_iso
    try:
        date_il = datetime.strptime(resp.target_date, "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        date_il = html.escape(resp.target_date)
    spot_lines = "\n".join(
        f"• <b>{html.escape(s.name)}</b> ({s.kind}) — {s.walk_minutes} דק' ({s.distance_km:.1f} ק\"מ) | {html.escape(s.address)}"
        + (f" · <i>{html.escape(s.certification)}</i>" if s.certification else "")
        for s in resp.spots
    ) or "• לא נמצאו מקומות בטווח ההליכה שנבחר."
    chk_lines = "\n".join(f"☐ {html.escape(item)}" for item in resp.checklist)
    text = (
        f"🕯 <b>שבת שלום — {city_esc}</b> ({date_il})\n"
        f"כניסת שבת (הדלקת נרות): <b>{candle_hhmm}</b>\n"
        f"צאת שבת (הבדלה): <b>{havdalah_hhmm}</b>\n\n"
        f"🚶 <b>בתי חב\"ד ואוכל כשר במרחק הליכה:</b>\n{spot_lines}\n\n"
        f"⏰ <b>צ'ק-ליסט T-2h לפני שבת:</b>\n{chk_lines}"
    )
    slug = re.sub(r"[^a-zA-Z0-9_\u0590-\u05ff]+", "_", resp.city).strip("_")[:24] or "city"
    cb_data = f"sh_remind:{slug}:{resp.target_date}"[:64]
    keyboard = {"inline_keyboard": [[{"text": "🔔 תזכורת שבת (T-2h)", "callback_data": cb_data}]]}
    return text, keyboard
