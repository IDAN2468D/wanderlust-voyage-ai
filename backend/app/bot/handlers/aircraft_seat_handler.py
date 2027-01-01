"""Telegram /seats <airline/aircraft> [priority] handler (Agent #58, <= 135 LOC)."""

from __future__ import annotations

import html
from typing import Any

from app.api.aircraft_seat_schemas import (
    FlightDirection,
    SeatAdvisorRequest,
    SeatAdvisorResponse,
    SeatPriority,
)
from app.tools.aircraft_seat_tools import PRIORITY_ALIASES, recommend_aircraft_seats

_PRIORITY_LABELS_HE: dict[SeatPriority, str] = {
    "legroom": "מרווח רגליים",
    "quiet_sleep": "שינה שקטה",
    "window_view": "נוף חלון",
    "couple_two_seater": "זוג מושבים",
    "fast_exit": "יציאה מהירה",
}

_DIRECTION_ALIASES: dict[str, FlightDirection] = {
    "west": "westbound_europe_us",
    "westbound": "westbound_europe_us",
    "eu": "westbound_europe_us",
    "us": "westbound_europe_us",
    "east": "eastbound_asia",
    "eastbound": "eastbound_asia",
    "asia": "eastbound_asia",
    "short": "short_haul",
    "short_haul": "short_haul",
}


def parse_seats_args(args_text: str) -> tuple[str, SeatPriority, FlightDirection] | None:
    """Parse '/seats <aircraft/flight> [priority] [direction]' safely."""
    tokens = (args_text or "").strip().split()
    if not tokens:
        return None
    priority: SeatPriority = "quiet_sleep"
    direction: FlightDirection = "westbound_europe_us"

    if len(tokens) >= 2 and tokens[-1].lower() in _DIRECTION_ALIASES:
        direction = _DIRECTION_ALIASES[tokens.pop().lower()]
    if len(tokens) >= 2 and tokens[-1].lower() in PRIORITY_ALIASES:
        priority = PRIORITY_ALIASES[tokens.pop().lower()]

    query = " ".join(tokens).strip()
    if len(query) < 2:
        return None
    return query[:60], priority, direction


def format_seats_card_he(res: SeatAdvisorResponse, priority: SeatPriority) -> str:
    """Format a compact RTL Hebrew Telegram card with LTR numeric/row badges."""
    wifi_txt = "Wi-Fi זמין" if res.has_wifi else "ללא Wi-Fi"
    best_lines = "\n".join(
        f"✅ <code>{html.escape(z.rows_label)}</code> — {html.escape(z.reason_he)}"
        for z in res.best_seats
    )
    avoid_lines = "\n".join(
        f"⚠️ <code>{html.escape(z.rows_label)}</code> — {html.escape(z.reason_he)}"
        for z in res.avoid_seats
    )
    return (
        f"💺 <b>מדריך מושבים חכם — <code>{html.escape(res.aircraft_model)}</code></b>\n"
        f"תצורה: <code>{html.escape(res.cabin_layout)}</code> | "
        f"מרווח: <code>{html.escape(res.seat_pitch_label)}</code>\n"
        f"📶 {wifi_txt} | 🔌 {html.escape(res.power_outlets, quote=False)}\n"
        f"עדיפות: <b>{_PRIORITY_LABELS_HE[priority]}</b>\n\n"
        f"<b>אזורים מומלצים (Pick):</b>\n{best_lines}\n\n"
        f"<b>שורות להימנע מהן (Avoid):</b>\n{avoid_lines}\n\n"
        f"☀️ <b>כיוון שמש ונוף:</b> {html.escape(res.recommended_side_he, quote=False)}\n\n"
        f"<i>{html.escape(res.disclaimer_he, quote=False)}</i>"
    )


async def handle_seats_command(
    client: Any,
    chat_id: str | int,
    args_text: str = "",
) -> dict[str, Any]:
    """Handle Telegram /seats command using the offline TLV fleet database."""
    cid = str(chat_id).strip()
    parsed = parse_seats_args(args_text)
    if parsed is None:
        await client.send_message(
            cid,
            "💺 שימוש: <code>/seats LY001 [legroom|quiet_sleep|window_view|couple_two_seater|fast_exit]</code>\n"
            "דוגמאות: <code>/seats W6 legroom</code> | <code>/seats FR fast_exit</code> | <code>/seats 787-9</code>",
        )
        return {"status": "usage", "action": "seats", "chat_id": cid}

    query, priority, direction = parsed
    res = recommend_aircraft_seats(
        SeatAdvisorRequest(
            aircraft_or_flight=query,
            priority=priority,
            direction=direction,
        )
    )
    await client.send_message(cid, format_seats_card_he(res, priority))
    return {
        "status": "ok",
        "action": "seats",
        "chat_id": cid,
        "aircraft_model": res.aircraft_model,
        "cabin_layout": res.cabin_layout,
        "priority": priority,
        "fallback_used": res.fallback_used,
    }
