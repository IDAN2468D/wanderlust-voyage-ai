"""Thin Telegram /lounge <IATA> [hours] command handler (Agent #38)."""
from __future__ import annotations

from typing import Any, Dict

from app.api.layover_schemas import LayoverOptimizeRequest
from app.tools.layover_lounge_tools import (
    format_lounge_telegram_message,
    optimize_layover_and_lounges,
)


async def handle_lounge_command(client: Any, chat_id: str, arg: str) -> Dict[str, Any]:
    """Handle Telegram /lounge <IATA> [hours] using deterministic Agent #38 tools."""
    parts = (arg or "").strip().split()
    if not parts:
        await client.send_message(
            chat_id,
            "🛋️ שימוש: <code>/lounge LHR</code> או <code>/lounge DXB 8</code> (TLV + 20 מרכזי קונקשן).",
        )
        return {"status": "invalid_arg", "action": "lounge", "chat_id": chat_id}

    airport = parts[0]
    layover_hours = 3.0
    if len(parts) > 1:
        try:
            layover_hours = max(0.5, min(48.0, float(parts[1])))
        except ValueError:
            layover_hours = 3.0

    resp = optimize_layover_and_lounges(
        LayoverOptimizeRequest(
            airport_code=airport,
            layover_hours=layover_hours,
            card_programs=["amex_platinum", "priority_pass", "max_executive", "isracard_top"],
            currency="ILS",
            language="he",
        )
    )
    await client.send_message(chat_id, format_lounge_telegram_message(resp))
    return {
        "status": "ok",
        "action": "lounge",
        "chat_id": chat_id,
        "airport_code": resp.airport_code,
        "verdict": resp.verdict,
        "fallback_used": resp.fallback_used,
    }
