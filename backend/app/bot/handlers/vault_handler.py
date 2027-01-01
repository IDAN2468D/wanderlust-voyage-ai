"""Telegram /vault <destination> [DD/MM/YYYY] [days] command handler (Agent #39).

Builds the existing Offline Survival Pack and sends a Hebrew summary plus the
self-contained printable HTML file, so the traveller can save it on the phone
and use it with zero network (taxi cards, emergency numbers, FX cheat sheet).
"""

from __future__ import annotations

import html
import re
from datetime import datetime, timedelta
from typing import Any

from app.api.offline_vault_schemas import OfflinePackRequest
from app.bot.telegram_client import TelegramBotClient
from app.tools.offline_vault_tools import build_offline_survival_pack, render_offline_pack_html

_DATE_RE = re.compile(r"\b(\d{2}/\d{2}/\d{4})\b")
_DAYS_RE = re.compile(r"\b(\d{1,2})\s*(?:ימים|days?)?\s*$", re.IGNORECASE)


def parse_vault_args(arg: str) -> OfflinePackRequest:
    """Parse '/vault Rome [DD/MM/YYYY] [days]' into a strict pack request."""
    raw = (arg or "").strip()
    date_match = _DATE_RE.search(raw)
    if date_match:
        start_date = date_match.group(1)
        # Validate the calendar date; raises ValueError on e.g. 99/99/2027.
        datetime.strptime(start_date, "%d/%m/%Y")
        raw = (raw[: date_match.start()] + raw[date_match.end() :]).strip(" ,-")
    else:
        start_date = (datetime.now() + timedelta(days=30)).strftime("%d/%m/%Y")

    duration_days = 5
    days_match = _DAYS_RE.search(raw)
    if days_match and raw[: days_match.start()].strip(" ,-"):
        duration_days = max(1, min(45, int(days_match.group(1))))
        raw = raw[: days_match.start()].strip(" ,-")

    destination = raw[:120] if len(raw) >= 2 else "Rome"
    return OfflinePackRequest(
        destination=destination,
        start_date=start_date,
        duration_days=duration_days,
    )


async def handle_vault_command(
    client: TelegramBotClient,
    chat_id: str | int,
    arg: str = "",
) -> dict[str, Any]:
    """Compile Agent #39 offline pack and deliver summary + HTML file to Telegram."""
    cid = str(chat_id)
    try:
        req = parse_vault_args(arg)
    except ValueError:
        await client.send_message(
            cid,
            "⚠️ פורמט לא תקין. דוגמה:\n<code>/vault רומא 15/07/2027 5</code>",
        )
        return {"status": "invalid_args", "action": "vault", "chat_id": cid}

    pack = build_offline_survival_pack(req)
    emergency = pack.emergency_contacts
    taxi = pack.taxi_cards[0] if pack.taxi_cards else None
    fx_rows = [
        f"• {row.local_symbol}{row.local_amount:g} ≈ ₪{row.ils_value:g}"
        for row in pack.currency_cheat_sheet[:3]
    ]
    msg = (
        f"🧳 <b>כספת אופליין — {html.escape(pack.destination_he)}</b> "
        f"({html.escape(pack.destination)})\n"
        f"📅 {html.escape(pack.date_range_formatted)} · {pack.duration_days} ימים\n\n"
        f"🆘 <b>חירום:</b> משטרה {html.escape(emergency.police)} · "
        f"אמבולנס {html.escape(emergency.ambulance)} · "
        f"שגרירות ישראל {html.escape(emergency.israeli_embassy_phone)}\n"
        f"💱 <b>מטבע מקומי ({html.escape(pack.local_currency)}):</b>\n"
        + "\n".join(fx_rows)
        + (
            f"\n\n🚕 <b>{html.escape(taxi.title_he)}:</b> "
            f"{html.escape(taxi.local_instruction)} — {html.escape(taxi.local_destination_name)}"
            if taxi
            else ""
        )
        + "\n\n📎 מצורף קובץ HTML עצמאי — שמרו אותו בטלפון, הוא עובד בלי רשת."
    )
    await client.send_message(cid, msg)

    html_bytes = render_offline_pack_html(pack).encode("utf-8")
    filename = f"offline-vault-{pack.pack_id}.html"
    doc_res = await client.send_document(
        cid,
        filename,
        html_bytes,
        caption=f"🧳 כספת אופליין ל{pack.destination_he} — לשמירה בטלפון",
    )
    return {
        "status": "ok",
        "action": "vault",
        "chat_id": cid,
        "pack_id": pack.pack_id,
        "destination": pack.destination,
        "document_sent": bool(doc_res.get("ok")),
        "document_bytes": len(html_bytes),
        "fallback_used": pack.fallback_used,
    }
