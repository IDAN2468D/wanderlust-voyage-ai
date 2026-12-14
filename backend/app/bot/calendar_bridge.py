"""
Sprint 13+ — Telegram Calendar (.ics + Google Calendar URL) & Google Maps Bridge.
Zero-cost, zero-API-key calendar & maps integration built on `generate_trip_calendar_pack`.
"""
import html
import re
import urllib.parse
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional

from app.tools.calendar_tools import generate_trip_calendar_pack

_SWARM_CALENDAR_CACHE: Dict[str, Dict[str, Any]] = {}

_DATE_DMY_RE = re.compile(r"\b(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})\b")
_DATE_YMD_RE = re.compile(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b")
_HE_MONTHS = {
    "ינואר": 1, "פברואר": 2, "מרץ": 3, "מרס": 3, "אפריל": 4, "מאי": 5, "יוני": 6,
    "יולי": 7, "אוגוסט": 8, "ספטמבר": 9, "אוקטובר": 10, "נובמבר": 11, "דצמבר": 12,
}
_HE_DATE_RE = re.compile(r"(?:ב-?)?(\d{1,2})\s+(?:ב|ל)?(" + "|".join(_HE_MONTHS) + r")(?:\s+(\d{4}))?")
_HE_NUM_DAYS = {
    "יום אחד": 1, "יומיים": 2, "שלושה": 3, "שלוש": 3, "ארבעה": 4, "ארבע": 4,
    "חמישה": 5, "חמש": 5, "שישה": 6, "שש": 6, "שבעה": 7, "שבע": 7, "שבוע": 7,
    "שמונה": 8, "תשעה": 9, "תשע": 9, "עשרה": 10, "עשר": 10,
}
_DAYS_RE = re.compile(r"\b(\d{1,2})\s*(?:ימים|לילות|days?|nights?)\b", re.IGNORECASE)
_DEST_HE_RE = re.compile(r"(?:טיול\s+ל|חופשה\s+ב|שבוע\s+[בל]|ימים\s+[בל]|(?:^|\s)[בל])([א-ת]{2,})")
_DEST_EN_RE = re.compile(r"\b(?:to|in)\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)?)")
_CAL_INTENT_RE = re.compile(r"(?:ליומן|ביומן|לגוגל\s*קלנדר|\.ics|to\s+(?:my\s+)?calendar)", re.IGNORECASE)


def _default_start_date() -> str:
    return (datetime.now() + timedelta(days=14)).strftime("%Y-%m-%d")


def _extract_iso_date(text: str) -> Optional[str]:
    for regex, order in ((_DATE_YMD_RE, (1, 2, 3)), (_DATE_DMY_RE, (3, 2, 1))):
        if (match := regex.search(text)):
            try:
                y, mo, d = (int(match.group(i)) for i in order)
                return datetime(y, mo, d).strftime("%Y-%m-%d")
            except ValueError:
                return None
    if (m_he := _HE_DATE_RE.search(text)):
        d, mo, now = int(m_he.group(1)), _HE_MONTHS[m_he.group(2)], datetime.now()
        y = int(m_he.group(3)) if m_he.group(3) else (now.year if (mo, d) >= (now.month, now.day) else now.year + 1)
        try:
            return datetime(y, mo, d).strftime("%Y-%m-%d")
        except ValueError:
            return None
    return None

def _extract_duration_days(text: str, default: int = 5) -> int:
    if (m_days := _DAYS_RE.search(text)):
        return max(1, min(30, int(m_days.group(1))))
    if "week" in text.lower():
        return 7
    for word, val in _HE_NUM_DAYS.items():
        if re.search(rf"(?:^|\s){word}(?:\s|$|[,.:;])", text):
            return val
    return default

def wants_calendar_delivery(text: str) -> bool:
    return bool(text and _CAL_INTENT_RE.search(text))

def build_google_maps_url(query: str) -> str:
    cleaned = (query or "Israel").strip() or "Israel"
    return f"https://www.google.com/maps/search/?api=1&query={urllib.parse.quote_plus(cleaned)}"


def parse_calendar_command(raw_args: str) -> Dict[str, Any]:
    """Parse `/calendar <destination> <DD/MM/YYYY|YYYY-MM-DD|Hebrew date> <days>` arguments."""
    text = (raw_args or "").strip()
    start_date = _extract_iso_date(text) or _default_start_date()
    cleaned = _HE_DATE_RE.sub(" ", _DATE_YMD_RE.sub(" ", _DATE_DMY_RE.sub(" ", text))).strip()
    duration_days, tokens = _extract_duration_days(cleaned, default=5), cleaned.split()
    if tokens and tokens[-1].isdigit():
        duration_days = max(1, min(30, int(tokens.pop())))
    elif _DAYS_RE.search(cleaned):
        tokens = _DAYS_RE.sub(" ", cleaned).split()
    return {"destination": " ".join(tokens).strip(" ,.-!?"), "start_date": start_date, "duration_days": duration_days}


def _guess_destination_from_prompt(prompt: str) -> str:
    for regex in (_DEST_EN_RE, _DEST_HE_RE):
        if (m := regex.search(prompt)):
            return m.group(1).strip()
    return "חופשה מתוכננת"


def extract_swarm_trip_meta(prompt: str, swarm_result: Dict[str, Any], session_id: Optional[str] = None) -> Dict[str, Any]:
    """Extract destination, dates, duration, and itinerary metadata from Swarm output or prompt."""
    plan = swarm_result.get("updated_plan") if isinstance(swarm_result, dict) else None
    plan = plan if isinstance(plan, dict) else {}
    structured_days = plan.get("days") or plan.get("structured_days")
    destination = str(plan.get("destination") or "").strip() or _guess_destination_from_prompt(prompt or "")
    start_date = str(plan.get("start_date") or "").strip() or _extract_iso_date(prompt or "") or _default_start_date()
    raw_dur = plan.get("duration_days")
    duration_days = (
        raw_dur if isinstance(raw_dur, int) and raw_dur > 0
        else (len(structured_days) if isinstance(structured_days, list) and structured_days else _extract_duration_days(prompt or "", 5))
    )
    meta: Dict[str, Any] = {
        "destination": destination, "start_date": start_date, "duration_days": duration_days,
        "structured_days": structured_days if isinstance(structured_days, list) else None,
        "flight_info": plan.get("flight") or plan.get("flight_info"),
        "hotel_info": plan.get("hotel") or plan.get("hotel_info"),
    }
    sid = str(session_id or (swarm_result.get("session_id") if isinstance(swarm_result, dict) else "") or "").strip()
    if sid:
        _SWARM_CALENDAR_CACHE[sid] = meta
    return meta


def build_swarm_calendar_buttons(session_id: str, prompt: str, swarm_result: Dict[str, Any]) -> List[Dict[str, str]]:
    """Build inline keyboard row for Google Calendar URL, .ics download callback, and Google Maps."""
    sid = str(session_id or "tg:unknown").strip()
    meta = extract_swarm_trip_meta(prompt, swarm_result, session_id=sid)
    pack = generate_trip_calendar_pack(**meta)
    return [
        {"text": "📅 הוסף ליומן Google", "url": pack["google_calendar_url"]},
        {"text": "📎 הורד יומן (.ics)", "callback_data": f"swarm_cal:{sid}"},
        {"text": "📍 Google Maps", "url": build_google_maps_url(meta["destination"])},
    ]


async def send_calendar_pack_to_telegram(
    client: Any, chat_id: str | int, destination: str, start_date: str, duration_days: int,
    structured_days: Optional[List[Dict[str, Any]]] = None,
    flight_info: Optional[Dict[str, Any]] = None, hotel_info: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Send Google Calendar + Maps summary card and attach the RFC 5545 `.ics` file."""
    pack = generate_trip_calendar_pack(
        destination=destination, start_date=start_date, duration_days=duration_days,
        structured_days=structured_days, flight_info=flight_info, hotel_info=hotel_info,
    )
    maps_url, safe_dest = build_google_maps_url(pack["destination"]), html.escape(pack["destination"])
    summary_html = (
        f"📅 <b>יומן חופשה מוכן — {safe_dest}</b>\n"
        f"🗓️ תאריך התחלה: <code>{start_date}</code> | ⏳ משך: <b>{pack['days_count']} ימים</b>\n"
        "לחצו להוספה מהירה ל-Google Calendar, פתיחה במפה, או הורידו את קובץ ה-<code>.ics</code> המצורף."
    )
    markup = {"inline_keyboard": [[
        {"text": "📅 הוסף ליומן Google", "url": pack["google_calendar_url"]},
        {"text": "📍 Google Maps", "url": maps_url},
    ]]}
    msg_res = await client.send_message(chat_id, summary_html, reply_markup=markup)
    slug = re.sub(r"[^a-zA-Z0-9\u0590-\u05ff]+", "_", pack["destination"]).strip("_") or "trip"
    filename = f"wanderlust_{slug}_{start_date}.ics"
    doc_res = await client.send_document(
        chat_id, filename=filename, content=pack["ical_data"].encode("utf-8"),
        caption=f"📎 קובץ יומן <code>.ics</code> עבור חופשה ב<b>{safe_dest}</b>",
    )
    return {
        "status": "ok", "destination": pack["destination"], "start_date": start_date,
        "duration_days": pack["days_count"], "google_calendar_url": pack["google_calendar_url"],
        "google_maps_url": maps_url, "filename": filename, "message": msg_res, "document": doc_res,
    }


async def send_swarm_session_ics(client: Any, chat_id: str | int, session_id: str) -> Dict[str, Any]:
    """Send the cached Swarm trip `.ics` calendar pack for `session_id`."""
    sid = str(session_id or "").strip()
    meta = _SWARM_CALENDAR_CACHE.get(sid)
    if not meta:
        await client.send_message(chat_id, "⚠️ לא נמצאה תוכנית טיול שמורה לסשן זה. שלחו <code>/plan</code> תחילה.")
        return {"status": "not_found", "action": "swarm_calendar", "session_id": sid}
    return {**(await send_calendar_pack_to_telegram(client, chat_id, **meta)), "action": "swarm_calendar", "session_id": sid}


async def handle_calendar_command(client: Any, chat_id: str | int, raw_args: str) -> Dict[str, Any]:
    """Handle `/calendar <destination> <DD/MM/YYYY> <days>` command."""
    parsed = parse_calendar_command(raw_args)
    if not parsed["destination"]:
        await client.send_message(chat_id, "📅 שימוש: <code>/calendar רומא 15/10/2026 6</code>")
        return {"status": "invalid_args", "action": "calendar", "chat_id": str(chat_id)}
    return {**(await send_calendar_pack_to_telegram(client, chat_id, **parsed)), "action": "calendar", "chat_id": str(chat_id)}


async def handle_calendar_callback(
    client: Any, cb_id: str, chat_id: str, data: str, get_pkg_fn: Callable[[str], Optional[Dict[str, Any]]]
) -> Dict[str, Any]:
    """Handle `swarm_cal:<session_id>` and `cal:<package_id>` Telegram callbacks."""
    if data.startswith("swarm_cal:"):
        sid = data.split(":", 1)[1].strip()
        await client.answer_callback_query(cb_id, "מכין קובץ יומן (.ics)... 📅")
        return await send_swarm_session_ics(client, chat_id, sid)
    pid = data.split(":", 1)[1].strip()
    pkg = get_pkg_fn(pid)
    if not pkg:
        await client.answer_callback_query(cb_id, "החבילה לא נמצאה בקטלוג.")
        return {"status": "not_found", "action": "calendar", "package_id": pid}
    dest = str(pkg.get("destination_he") or pkg.get("destination_en") or pid)
    days = int(pkg.get("duration_nights") or 4) + 1
    hotel_info = {"name": pkg.get("hotel_name")} if pkg.get("hotel_name") else None
    await client.answer_callback_query(cb_id, "שולח קישור יומן וקובץ .ics! 📅")
    res = await send_calendar_pack_to_telegram(client, chat_id, dest, _default_start_date(), days, hotel_info=hotel_info)
    return {**res, "action": "calendar", "package_id": pid}
