"""Telegram /autoswap command and sw_ok:/sw_no: HITL callbacks (Agent #51)."""

from __future__ import annotations

import html
from datetime import datetime, timedelta
from typing import Any, Dict

from app.api.disruption_swap_schemas import DisruptionCheckRequest
from app.tools.disruption_swap_tools import confirm_disruption_swap, evaluate_live_disruption_swap


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=False)


def _swap_keyboard(swap_id: str) -> Dict[str, Any]:
    return {
        "inline_keyboard": [
            [
                {"text": "✅ החלף בלו\"ז", "callback_data": f"sw_ok:{swap_id}"},
                {"text": "❌ השאר מקורי", "callback_data": f"sw_no:{swap_id}"},
            ]
        ]
    }


def _render_swap_card(prop) -> str:
    return (
        f"🌧️ <b>התראת שיבוש ({_esc(prop.trigger_type)}) — {_esc(prop.city)}</b>\n"
        f"📅 <b>תאריך:</b> {_esc(prop.target_date)}\n"
        f"ℹ️ {_esc(prop.reason_he)}\n"
        f"• <b>מקורי:</b> <s>{_esc(prop.original_activity)}</s>\n"
        f"• <b>חלופה מקורה:</b> <b>{_esc(prop.proposed_activity)}</b>\n"
        f"• <b>תוספת עלות:</b> ₪{prop.cost_delta_ils:.0f}\n\n"
        f"<i>{_esc(prop.disclaimer_he)}</i>"
    )


async def handle_autoswap_command(client: Any, chat_id: str | int, args_text: str = "") -> Dict[str, Any]:
    """Handle /autoswap [city] [DD/MM/YYYY] [activity] — always requires explicit HITL tap."""
    cid = str(chat_id)
    parts = (args_text or "").strip().split(maxsplit=2)
    city = parts[0] if parts else "Rome"
    default_date = (datetime.now() + timedelta(days=1)).strftime("%d/%m/%Y")
    target_date = default_date
    activity = f"סיור בוקר פתוח ב{city}"
    if len(parts) >= 2 and len(parts[1]) == 10 and parts[1][2] == "/" and parts[1][5] == "/":
        target_date = parts[1]
        if len(parts) >= 3:
            activity = parts[2]
    elif len(parts) >= 2:
        activity = " ".join(parts[1:])

    prop = evaluate_live_disruption_swap(
        DisruptionCheckRequest(
            trip_id=f"tg_{cid}",
            city=city,
            target_date=target_date,
            planned_activity=activity,
            is_outdoor=True,
            owner_id=cid,
        )
    )
    if prop.status == "pending_hitl":
        await client.send_message(cid, _render_swap_card(prop), reply_markup=_swap_keyboard(prop.swap_id))
    else:
        await client.send_message(
            cid,
            f"✅ <b>בדיקת הפרעות — {_esc(prop.city)} ({_esc(prop.target_date)})</b>\n{_esc(prop.reason_he)}",
        )
    return {"status": "ok", "action": "autoswap", "chat_id": cid, "swap_id": prop.swap_id, "swap_status": prop.status}


async def handle_swap_callback(client: Any, cb_id: str, chat_id: str | int, data: str) -> Dict[str, Any]:
    """Handle sw_ok:{swap_id} / sw_no:{swap_id} with chat_id ownership check & double-tap idempotency."""
    cid = str(chat_id)
    if ":" not in data:
        await client.answer_callback_query(cb_id, "קוד פעולה לא תקין.")
        return {"status": "invalid", "action": "swap_callback"}
    prefix, swap_id = data.split(":", 1)
    decision = "approve" if prefix == "sw_ok" else "dismiss"
    try:
        res = confirm_disruption_swap(swap_id=swap_id.strip(), decision=decision, actor_id=cid)
    except KeyError:
        await client.answer_callback_query(cb_id, "ההצעה לא נמצאה.")
        return {"status": "not_found", "action": "swap_callback", "swap_id": swap_id}
    except PermissionError:
        await client.answer_callback_query(cb_id, "אין לך הרשאה לאשר הצעה של משתמש אחר.")
        return {"status": "forbidden", "action": "swap_callback", "swap_id": swap_id}

    await client.answer_callback_query(cb_id, "כבר טופל בעבר" if res.idempotent_replay else ("הלו\"ז עודכן ✅" if res.status == "approved" else "נשמר המקורי"))
    await client.send_message(cid, f"{'ℹ️' if res.idempotent_replay else '✅'} {_esc(res.message_he)}")
    return {
        "status": "ok",
        "action": "swap_callback",
        "chat_id": cid,
        "swap_id": res.swap_id,
        "swap_status": res.status,
        "idempotent_replay": res.idempotent_replay,
        "applied_to_itinerary": res.applied_to_itinerary,
    }
