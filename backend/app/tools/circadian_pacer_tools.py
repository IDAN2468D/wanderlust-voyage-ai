"""Agent #50: Jet-Lag, Circadian & Chronotype Trip Pacing Engine (pure deterministic)."""

from __future__ import annotations

import math
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.api.circadian_schemas import (
    Chronotype, CircadianPlanRequest, CircadianPlanResponse, CircadianWindow, ShiftDirection,
)
from app.tools.circadian_tz_data import (
    compute_tz_delta_hours, get_utc_offset_hours, resolve_destination_tz,
)

WELLNESS_DISCLAIMER_HE = (
    "הבהרת בריאות כללית (לא ייעוץ רפואי): לוח הזמנים מבוסס על עקרונות היגיינת שינה וחשיפה התנהגותית "
    "לאור יום בלבד. אינו מהווה מרשם או ייעוץ רפואי ואינו כולל המלצות למינוני מלטונין או תרופות. "
    "במצבי שינה או רקע רפואי מיוחד יש להיוועץ ברופא/ה."
)
_CHRONOTYPE_SHIFT: dict[Chronotype, int] = {"early_bird": -1, "balanced": 0, "night_owl": 1}


def _fmt_hour(hour: float) -> str:
    minutes = int(round(hour * 60)) % (24 * 60)
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _fmt_range(start_hour: float, end_hour: float) -> str:
    return f"{_fmt_hour(start_hour)}–{_fmt_hour(end_hour)}"


def _classify_shift(delta_hours: float) -> ShiftDirection:
    if abs(delta_hours) < 3.0:
        return "minimal"
    return "eastward" if delta_hours > 0 else "westward"


def _estimate_adaptation_days(delta_hours: float, direction: ShiftDirection) -> int:
    abs_d = abs(delta_hours)
    if direction == "minimal":
        return 0 if abs_d < 1.0 else 1
    factor = 0.8 if direction == "eastward" else 0.65
    min_days = 4 if direction == "eastward" and abs_d >= 5.0 else 2
    return min(10, max(min_days, math.ceil(abs_d * factor)))


def _build_window(
    day_label_he: str, target_date: date, direction: ShiftDirection,
    step_idx: int, base_sleep: float, pacing_tip_he: str,
) -> CircadianWindow:
    if direction == "eastward":
        seek = _fmt_range(6.5 + (step_idx % 2) * 0.5, 9.5 + (step_idx % 2) * 0.5)
        avoid, caffeine = _fmt_range(19.0, 22.0), _fmt_hour(12.5 - (0.5 if step_idx < 2 else 0.0))
        sleep = _fmt_hour(base_sleep - (1.0 if step_idx == 1 else 0.5))
    elif direction == "westward":
        seek, avoid = _fmt_range(16.0, 19.0), _fmt_range(5.5, 8.0)
        caffeine = _fmt_hour(15.0 + (0.5 if step_idx < 2 else 0.0))
        sleep = _fmt_hour(base_sleep + (1.0 if step_idx == 1 else 0.5))
    else:
        seek, avoid = _fmt_range(8.5, 11.0), _fmt_range(22.0, 23.5)
        caffeine, sleep = _fmt_hour(14.0), _fmt_hour(base_sleep)
    return CircadianWindow(
        day_label_he=day_label_he, date_str=target_date.strftime("%d/%m/%Y"),
        seek_light_window=seek, avoid_light_window=avoid,
        caffeine_cutoff_local=caffeine, target_sleep_local=sleep,
        itinerary_pacing_tip_he=pacing_tip_he,
    )


def _day1_day2_rules(direction: ShiftDirection, arrival_hour: int) -> list[str]:
    if direction == "eastward":
        return [
            f"יום 1 (נחיתה סביב {arrival_hour:02d}:00): הליכה קלה באור שמש טבעי ל-30–45 דקות לקיבוע השעון המקומי.",
            "יום 1 אחה\"צ: הימנעו מתנומות ארוכות (עד 20 דקות בלבד) ושמרו על פעילויות עם עומס קוגניטיבי נמוך.",
            "יום 2 בוקר: הקדימו יציאה החוצה ושבצו את הביקור המרכזי לפני הצהריים; העדיפו ארוחת ערב מקומית מוקדמת.",
        ]
    if direction == "westward":
        return [
            f"יום 1 (נחיתה סביב {arrival_hour:02d}:00): הישארו פעילים באור אחה\"צ כדי למשוך את שעת השינה לערב המקומי.",
            "יום 1 ערב: ארוחת ערב קלה וטיול רגלי נינוח; הימנעו מהשכמה מוקדמת עם מסכים בהירים.",
            "יום 2: שמרו על קצב מדורג — פארק או שכונה פתוחה בצהריים ומוזיאון מרכזי לקראת שעות השיא.",
        ]
    return [
        "פער הזמנים מזערי — המשיכו בשגרת השינה והארוחות הרגילה שלכם מהארץ.",
        "ביום הנחיתה שלבו הליכת התאווררות באור יום והימנעו מקפאין אחרי 14:00 לשמירת איכות שינה.",
    ]


def build_circadian_plan(req: CircadianPlanRequest) -> CircadianPlanResponse:
    """Build a DST-safe eastward/westward circadian plan (zero external APIs)."""
    dep_date = datetime.strptime(req.departure_date, "%d/%m/%Y").date()
    dest_tz, fb_city = resolve_destination_tz(req.destination_city, req.destination_tz)
    delta_hours, fb_tz = compute_tz_delta_hours(req.origin_tz, dest_tz, dep_date, req.arrival_local_hour)
    direction = _classify_shift(delta_hours)
    adaptation_days = _estimate_adaptation_days(delta_hours, direction)
    base_sleep = 23.0 + _CHRONOTYPE_SHIFT[req.chronotype]

    tips_he = [
        "הזזה הדרגתית בבית: הפחיתו מסכים בהירים בלילה." if direction == "eastward" else "שמרו על אור ערב מתון ודחו מעט שינה בבית.",
        "יום טרום-טיסה: הכינו בגדי נוחות, מים והימנעו מקפאין מאוחר לפני העלייה למטוס.",
        "יום 1 (נחיתה): עדיפות לשיטוט בחוץ, טיילת או שוק פתוח — ללא לו\"ז מוזיאונים צפוף.",
        "יום 2: פעילות שיא בחלון האור המומלץ, הפסקת צהריים רגועה וארוחת ערב מוקדמת.",
    ]
    labels = [
        ("T-2 (לפני טיסה)", dep_date - timedelta(days=2)),
        ("T-1 (ערב טיסה)", dep_date - timedelta(days=1)),
        ("יום 1 (נחיתה)", dep_date),
        ("יום 2 (הסתגלות)", dep_date + timedelta(days=1)),
    ]
    windows = [
        _build_window(label, w_date, direction, idx, base_sleep, tips_he[idx])
        for idx, (label, w_date) in enumerate(labels)
    ]
    return CircadianPlanResponse(
        destination_city=req.destination_city.strip(), origin_tz=req.origin_tz,
        destination_tz=dest_tz, chronotype=req.chronotype, tz_delta_hours=delta_hours,
        direction=direction, estimated_adaptation_days=adaptation_days, windows=windows,
        day1_day2_rules_he=_day1_day2_rules(direction, req.arrival_local_hour),
        wellness_disclaimer_he=WELLNESS_DISCLAIMER_HE, fallback_used=(fb_city or fb_tz),
    )


def _ics_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace(";", r"\;").replace(",", r"\,").replace("\n", r"\n")


def _local_to_utc_stamp(target_date: date, hhmm: str, tz_name: str) -> str:
    h_str, m_str = hhmm.split(":")
    dt_naive = datetime.combine(target_date, time(int(h_str), int(m_str)))
    try:
        dt_utc = dt_naive.replace(tzinfo=ZoneInfo(tz_name)).astimezone(timezone.utc)
    except (ZoneInfoNotFoundError, KeyError, ValueError):
        off_h, _ = get_utc_offset_hours(tz_name, target_date, int(h_str))
        dt_utc = (dt_naive - timedelta(hours=off_h)).replace(tzinfo=timezone.utc)
    return dt_utc.strftime("%Y%m%dT%H%M%SZ")


def build_circadian_ics(plan: CircadianPlanResponse) -> str:
    """Export circadian light-seeking and caffeine-cutoff reminders as RFC 5545 .ics."""
    dtstamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0",
        "PRODID:-//Wanderlust Voyage AI//Circadian Pacer Agent 50//HE",
        "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
    ]
    city_safe = _ics_escape(plan.destination_city)
    for idx, win in enumerate(plan.windows):
        w_date = datetime.strptime(win.date_str, "%d/%m/%Y").date()
        tz_name = plan.origin_tz if idx < 2 else plan.destination_tz
        start_s, end_s = [p.strip() for p in win.seek_light_window.replace("-", "–").split("–")]
        c_end_h, c_end_m = map(int, win.caffeine_cutoff_local.split(":"))
        c_end = f"{(c_end_h + 1) % 24:02d}:{c_end_m:02d}"
        c_date_end = w_date + timedelta(days=1 if c_end_h == 23 else 0)
        events = [
            (f"light-{idx}-{w_date.isoformat()}@wanderlust.ai", w_date, start_s, w_date, end_s,
             f"חשיפה לאור יום — {city_safe} ({win.day_label_he})", win.itinerary_pacing_tip_he),
            (f"caffeine-{idx}-{w_date.isoformat()}@wanderlust.ai", w_date, win.caffeine_cutoff_local, c_date_end, c_end,
             f"עצירת קפאין — {city_safe} ({win.day_label_he})", f"שינה מומלצת: {win.target_sleep_local}"),
        ]
        for uid, d1, t1, d2, t2, summary, desc in events:
            lines.extend([
                "BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{dtstamp}",
                f"DTSTART:{_local_to_utc_stamp(d1, t1, tz_name)}",
                f"DTEND:{_local_to_utc_stamp(d2, t2, tz_name)}",
                f"SUMMARY:{_ics_escape(summary)}", f"DESCRIPTION:{_ics_escape(desc)}", "END:VEVENT",
            ])
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def plan_jet_lag_for_orchestrator(
    destination: str, departure_date: Optional[str] = None,
    origin_tz: str = "Asia/Jerusalem", arrival_local_hour: int = 10,
    chronotype: Chronotype = "balanced",
) -> dict[str, Any]:
    """Thin helper returning a circadian plan dict for orchestrator SSE hooks."""
    dep_str = departure_date or (datetime.now() + timedelta(days=14)).strftime("%d/%m/%Y")
    plan = build_circadian_plan(CircadianPlanRequest(
        origin_tz=origin_tz, destination_city=destination,
        departure_date=dep_str, arrival_local_hour=arrival_local_hour, chronotype=chronotype,
    ))
    return plan.model_dump()
