"""Telegram /jetlag <destination> [DD/MM/YYYY] [chronotype] handler (Agent #50)."""

from __future__ import annotations

import html
import re
from datetime import datetime, timedelta
from typing import Any

from app.api.circadian_schemas import Chronotype, CircadianPlanRequest, CircadianPlanResponse
from app.tools.circadian_pacer_tools import build_circadian_ics, build_circadian_plan

_DMY_RE = re.compile(r"^\d{2}/\d{2}/\d{4}$")
_YMD_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_CHRONOTYPES: set[str] = {"early_bird", "balanced", "night_owl"}
_DIR_LABELS_HE = {
    "eastward": "מזרחה (הקדמת שעון)",
    "westward": "מערבה (דחיית שעון)",
    "minimal": "פער מזערי",
}


def parse_jetlag_args(args_text: str) -> tuple[str, str, Chronotype] | None:
    """Parse '/jetlag <city> [DD/MM/YYYY|YYYY-MM-DD] [chronotype]' safely."""
    tokens = (args_text or "").strip().split()
    if not tokens:
        return None
    chronotype: Chronotype = "balanced"
    if tokens and tokens[-1].lower() in _CHRONOTYPES:
        chronotype = tokens.pop().lower()  # type: ignore[assignment]
    dep_date = (datetime.now() + timedelta(days=14)).strftime("%d/%m/%Y")
    if tokens and _DMY_RE.match(tokens[-1]):
        candidate = tokens.pop()
        try:
            datetime.strptime(candidate, "%d/%m/%Y")
            dep_date = candidate
        except ValueError:
            return None
    elif tokens and _YMD_RE.match(tokens[-1]):
        candidate = tokens.pop()
        try:
            dep_date = datetime.strptime(candidate, "%Y-%m-%d").strftime("%d/%m/%Y")
        except ValueError:
            return None
    city = " ".join(tokens).strip()
    if len(city) < 2:
        return None
    return city[:80], dep_date, chronotype


def format_jetlag_card_he(plan: CircadianPlanResponse) -> str:
    """Format a compact RTL Hebrew Telegram summary card for a circadian plan."""
    sign = "+" if plan.tz_delta_hours > 0 else ""
    dir_label = _DIR_LABELS_HE.get(plan.direction, plan.direction)
    city = html.escape(plan.destination_city)
    rules_txt = "\n".join(f"• {html.escape(r)}" for r in plan.day1_day2_rules_he)
    win_lines = []
    for win in plan.windows[-2:]:
        win_lines.append(
            f"📅 <b>{html.escape(win.day_label_he)}</b> ({win.date_str})\n"
            f"☀️ אור יום: <code>{win.seek_light_window}</code> | 🕶 הימנעות: <code>{win.avoid_light_window}</code>\n"
            f"☕ עצירת קפאין: <code>{win.caffeine_cutoff_local}</code> | 🌙 שינה: <code>{win.target_sleep_local}</code>"
        )
    return (
        f"🕰 <b>תוכנית הסתגלות לג'ט-לג — {city}</b>\n"
        f"כיוון: <b>{dir_label}</b> | הפרש: <code>{sign}{plan.tz_delta_hours:.1f}h</code> | "
        f"הסתגלות משוערת: <b>{plan.estimated_adaptation_days} ימים</b>\n\n"
        + "\n\n".join(win_lines)
        + f"\n\n<b>כללי קצב ימים 1–2:</b>\n{rules_txt}\n\n"
        + f"<i>{html.escape(plan.wellness_disclaimer_he)}</i>"
    )


async def handle_jetlag_command(
    client: Any,
    chat_id: str | int,
    args_text: str = "",
) -> dict[str, Any]:
    """Handle Telegram /jetlag command and attach an RFC 5545 .ics schedule."""
    cid = str(chat_id).strip()
    parsed = parse_jetlag_args(args_text)
    if parsed is None:
        await client.send_message(
            cid,
            "🕰 שימוש: <code>/jetlag Tokyo 10/04/2027 [early_bird|balanced|night_owl]</code>\n"
            "דוגמה: <code>/jetlag ניו יורק 15/06/2027</code>",
        )
        return {"status": "usage", "action": "jetlag", "chat_id": cid}

    city, dep_date, chronotype = parsed
    plan = build_circadian_plan(CircadianPlanRequest(
        destination_city=city,
        departure_date=dep_date,
        chronotype=chronotype,
    ))
    await client.send_message(cid, format_jetlag_card_he(plan))

    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", city.lower()).strip("-") or "trip"
    ics_bytes = build_circadian_ics(plan).encode("utf-8")
    if hasattr(client, "send_document"):
        await client.send_document(
            cid,
            f"jet-lag-{slug[:32]}.ics",
            ics_bytes,
            caption=f"📅 יומן אור וקפאין — {html.escape(city)} ({dep_date})",
        )
    return {
        "status": "ok",
        "action": "jetlag",
        "chat_id": cid,
        "destination_city": plan.destination_city,
        "tz_delta_hours": plan.tz_delta_hours,
        "direction": plan.direction,
        "fallback_used": plan.fallback_used,
        "ics_bytes_len": len(ics_bytes),
    }
