"""Telegram handler for /vat command and 1-tap /receipt Vision hook (Agent #52)."""

from __future__ import annotations

import html
import secrets
from datetime import date
from typing import Any

from app.api.vat_tracker_schemas import ShoppingReceiptItem, VatTrackerResponse
from app.tools.duty_free_vat_tools import (
    append_trip_receipt, build_receipt_from_vision_scan,
    clear_trip_ledger, get_trip_ledger_response,
)
from app.tools.vat_rules_data import resolve_country_code

_PENDING_RECEIPTS: dict[str, tuple[str, ShoppingReceiptItem]] = {}
_VALID_CURS = frozenset({"EUR", "USD", "ILS", "JPY", "GBP", "AED", "THB"})
_STATUS_HE = {
    "GREEN_CHANNEL_SAFE": "🟢 מסלול ירוק (בטוח)",
    "APPROACHING_LIMIT": "🟡 קרוב לסף הפטור ($200)",
    "RED_CHANNEL_DECLARE": "🔴 מסלול אדום — נדרשת הצהרה במכס",
}


def _gauge_bar(spend_usd: float, allowance_usd: float) -> str:
    pct = int(round((spend_usd / allowance_usd) * 100)) if allowance_usd > 0 else 0
    filled = int(round(min(1.0, max(0.0, spend_usd / allowance_usd)) * 10)) if allowance_usd > 0 else 0
    return f"{'█' * filled}{'░' * (10 - filled)} {pct}%"


def render_vat_summary_html(summary: VatTrackerResponse) -> str:
    """Render concise RTL Hebrew HTML summary with mandatory disclaimer."""
    esc = lambda v: html.escape(str(v or ""), quote=False)  # noqa: E731
    lines = [
        "🧾 <b>מעקב החזרי מע\"מ ומכס (Agent #52)</b>",
        f"💳 <b>סך קניות:</b> ${summary.total_spend_usd:,.2f} (₪{summary.total_spend_ils:,.0f})",
        f"🛃 <b>תקרת פטור נתב\"ג:</b> ${summary.customs_allowance_usd:,.0f} · {_STATUS_HE.get(summary.customs_status, summary.customs_status)}",
        f"<code>{_gauge_bar(summary.total_spend_usd, summary.customs_allowance_usd)}</code>",
        f"💸 <b>החזר מע\"מ נטו משוער:</b> <b>₪{summary.total_estimated_vat_refund_ils:,.2f}</b>",
    ]
    if summary.receipt_results:
        lines.append("")
        for r in summary.receipt_results[-5:]:
            mark = "✅" if r.vat_eligible else "➖"
            lines.append(f"{mark} <b>{esc(r.merchant)}</b> ({esc(r.country_code)}) — ${r.amount_usd:,.2f} | החזר: ₪{r.estimated_net_refund_ils:,.2f}")
    if summary.airport_checklist_he:
        lines.extend(["", "<b>צ'ק-ליסט לשדה:</b>"])
        lines.extend(f"• {esc(step)}" for step in summary.airport_checklist_he[:3])
    lines.append(f"\n<i>⚠️ {esc(summary.disclaimer_he)}</i>")
    return "\n".join(lines)[:4096]


def build_receipt_vat_markup(scan_res: dict[str, Any], chat_id: str) -> dict[str, Any] | None:
    """Build 1-tap inline button on /receipt Vision cards to add receipt to VAT ledger."""
    try:
        if float(scan_res.get("total") or 0) <= 0:
            return None
    except (TypeError, ValueError):
        return None
    token = secrets.token_hex(4)
    if len(_PENDING_RECEIPTS) > 500:
        _PENDING_RECEIPTS.pop(next(iter(_PENDING_RECEIPTS)), None)
    _PENDING_RECEIPTS[token] = (str(chat_id), build_receipt_from_vision_scan(scan_res))
    return {"inline_keyboard": [[{"text": "🧾 הוסף למעקב מע\"מ ומכס", "callback_data": f"add_vat:{token}"}]]}


async def handle_add_vat_callback(client: Any, cb_id: str, chat_id: str, data: str) -> dict[str, Any]:
    """Handle 1-tap `add_vat:<token>` button callback from /receipt Vision cards."""
    pending = _PENDING_RECEIPTS.pop(data.split(":", 1)[1].strip(), None)
    if not pending or pending[0] != str(chat_id):
        await client.answer_callback_query(cb_id, "פג תוקף הקבלה, נסו לסרוק שוב.")
        return {"status": "expired", "action": "add_vat", "chat_id": chat_id}
    summary = append_trip_receipt(f"tg-{chat_id}", pending[1])
    await client.answer_callback_query(cb_id, "הקבלה נוספה למעקב מע\"מ ומכס! 🧾")
    await client.send_message(chat_id, render_vat_summary_html(summary))
    return {"status": "ok", "action": "add_vat", "chat_id": chat_id, "customs_status": summary.customs_status, "total_estimated_vat_refund_ils": summary.total_estimated_vat_refund_ils}


async def handle_vat_command(client: Any, chat_id: int | str, args_text: str = "") -> dict[str, Any]:
    """Handle Telegram `/vat` command: summary, reset, or quick add `<country> <amount> <cur> [merchant]`."""
    cid, trip_id, raw = str(chat_id).strip(), f"tg-{str(chat_id).strip()}", (args_text or "").strip()
    if raw.lower() in ("reset", "clear", "נקה"):
        clear_trip_ledger(trip_id)
        await client.send_message(cid, "🧹 מעקב המע\"מ והמכס נוקה בהצלחה.")
        return {"status": "ok", "action": "vat_reset", "chat_id": cid}
    if not raw:
        summary = get_trip_ledger_response(trip_id)
        if summary is None:
            await client.send_message(cid, "🧾 אין קבלות במעקב. שימוש: <code>/vat IT 160 EUR Zara</code> | איפוס: <code>/vat reset</code>")
            return {"status": "empty", "action": "vat", "chat_id": cid}
        await client.send_message(cid, render_vat_summary_html(summary))
        return {"status": "ok", "action": "vat_summary", "chat_id": cid, "customs_status": summary.customs_status}

    tokens = raw.split(maxsplit=3)
    if len(tokens) < 2:
        await client.send_message(cid, "🧾 שימוש: <code>/vat IT 160 EUR Zara</code>")
        return {"status": "usage", "action": "vat", "chat_id": cid}
    country_code = resolve_country_code(tokens[0])
    try:
        amount = float(tokens[1].replace(",", ""))
        if amount <= 0:
            raise ValueError("amount must be positive")
    except ValueError:
        await client.send_message(cid, "❌ סכום לא תקין. דוגמה: <code>/vat IT 160 EUR Zara</code>")
        return {"status": "invalid_amount", "action": "vat", "chat_id": cid}
    has_cur = len(tokens) >= 3 and tokens[2].upper() in _VALID_CURS
    cur = tokens[2].upper() if has_cur else "EUR"
    merchant = tokens[3] if len(tokens) >= 4 else (tokens[2] if len(tokens) >= 3 and not has_cur else f"Store {country_code}")
    item = ShoppingReceiptItem(
        merchant=merchant[:100], country_code=country_code if country_code != "XX" else "IT",
        amount_local=round(amount, 2), currency=cur, purchase_date=date.today().strftime("%d/%m/%Y"),  # type: ignore[arg-type]
    )
    summary = append_trip_receipt(trip_id, item)
    await client.send_message(cid, render_vat_summary_html(summary))
    return {"status": "ok", "action": "vat_add", "chat_id": cid, "customs_status": summary.customs_status, "total_estimated_vat_refund_ils": summary.total_estimated_vat_refund_ils}
