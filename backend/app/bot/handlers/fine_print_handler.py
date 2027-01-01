"""Telegram handler for /fineprint command and fp_rem: T-48h alert opt-in (Agent #53)."""

from __future__ import annotations

import html
import secrets
from typing import Any, Optional

from app.api.fine_print_schemas import FinePrintAuditRequest, FinePrintAuditResponse
from app.tools.fine_print_guardian_tools import audit_booking_fine_print

# Strictly metadata-only in-memory store (ZERO raw booking text, card digits, or PII).
_REMINDERS: dict[str, dict[str, Any]] = {}


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=False)


def _detect_booking_type(text: str) -> str:
    low = text.lower()
    if any(k in low for k in ("rental", "car ", "ztl", "excess", "fuel", "רכב", "השכרת")):
        return "car_rental"
    if any(k in low for k in ("flight", "airline", "baggage", "טיסה")):
        return "flight"
    return "hotel"


def _risk_badge(score: int) -> str:
    if score >= 60:
        return f"🔴 סיכון גבוה ({score}/100)"
    if score >= 30:
        return f"🟡 סיכון בינוני ({score}/100)"
    return f"🟢 סיכון נמוך ({score}/100)"


def render_fine_print_html(res: FinePrintAuditResponse) -> str:
    """Render concise RTL Hebrew HTML audit card with mandatory non-legal disclaimer."""
    lines = [
        "🔍 <b>בדיקת אותיות קטנות וביטול חינם (Agent #53)</b>",
        f"📊 <b>רמת סיכון:</b> {_risk_badge(res.risk_score)}",
    ]
    if res.is_non_refundable:
        lines.append("⛔ <b>ללא החזר (Non-Refundable)</b>")
    elif res.free_cancellation_deadline:
        lines.append(f"🗓️ <b>ביטול חינם עד:</b> <span dir=\"ltr\">{_esc(res.free_cancellation_deadline)}</span>")
        if res.reminder_t48_date:
            lines.append(f"⏰ <b>תזכורת מומלצת (T-48h):</b> <span dir=\"ltr\">{_esc(res.reminder_t48_date)}</span>")
    if res.hidden_fees:
        lines.append(f"\n💸 <b>עמלות/פיקדונות שזוהו:</b> <span dir=\"ltr\">₪{res.total_hidden_fees_ils:,.2f}</span>")
        for f in res.hidden_fees[:6]:
            lines.append(f"• {_esc(f.label_he)} — <span dir=\"ltr\">{f.amount_local:g} {f.currency} (₪{f.amount_ils:,.0f})</span>")
    else:
        lines.append("\n✅ לא זוהו עמלות נסתרות בטקסט שסופק.")
    if res.traps_he:
        lines.append("\n⚠️ <b>דגשים חשובים:</b>")
        lines.extend(f"• {_esc(t)}" for t in res.traps_he[:4])
    lines.append(f"\n<i>⚠️ {_esc(res.disclaimer_he)}</i>")
    return "\n".join(lines)[:4096]


def register_reminder_token(chat_id: str, res: FinePrintAuditResponse) -> Optional[str]:
    """Create a metadata-only reminder token for 1-tap T-48h opt-in."""
    if not res.reminder_t48_date:
        return None
    token = secrets.token_hex(4)
    if len(_REMINDERS) > 500:
        _REMINDERS.pop(next(iter(_REMINDERS)), None)
    _REMINDERS[token] = {
        "chat_id": str(chat_id),
        "booking_type": res.booking_type,
        "free_cancellation_deadline": res.free_cancellation_deadline,
        "reminder_t48_date": res.reminder_t48_date,
        "confirmed": False,
    }
    return token


async def handle_fine_print_command(client: Any, chat_id: int | str, args_text: str = "") -> dict[str, Any]:
    """Handle Telegram `/fineprint <booking confirmation text>` strictly in RAM."""
    cid = str(chat_id).strip()
    raw = (args_text or "").strip()
    if len(raw) < 10:
        msg = (
            "🔍 <b>בדיקת אותיות קטנות (Agent #53)</b>\n"
            "הדביקו את טקסט אישור ההזמנה מיד אחרי הפקודה:\n"
            "<code>/fineprint City tax EUR 6 per person per night. Free cancellation until 10/06/2027 23:59</code>\n"
            "<i>או שלחו קובץ PDF עם הכיתוב /fineprint — הכל מעובד בזיכרון בלבד ללא שמירת פרטי אשראי.</i>"
        )
        await client.send_message(cid, msg)
        return {"status": "usage", "action": "fineprint", "chat_id": cid}

    req = FinePrintAuditRequest(
        booking_type=_detect_booking_type(raw),  # type: ignore[arg-type]
        raw_text=raw[:15000],
    )
    res = audit_booking_fine_print(req)
    token = register_reminder_token(cid, res)
    markup = (
        {"inline_keyboard": [[{"text": "⏰ תזכיר לי 48 שעות לפני ביטול", "callback_data": f"fp_rem:{token}"}]]}
        if token else None
    )
    await client.send_message(cid, render_fine_print_html(res), reply_markup=markup)
    return {
        "status": "ok",
        "action": "fineprint_audit",
        "chat_id": cid,
        "risk_score": res.risk_score,
        "total_hidden_fees_ils": res.total_hidden_fees_ils,
        "reminder_token": token,
    }


async def handle_fine_print_callback(client: Any, cb_id: str, chat_id: str, data: str) -> dict[str, Any]:
    """Handle 1-tap `fp_rem:<token>` T-48h cancellation reminder callback (owner-scoped, idempotent)."""
    token = data.split(":", 1)[1].strip() if ":" in data else ""
    entry = _REMINDERS.get(token)
    if not entry:
        await client.answer_callback_query(cb_id, "התזכורת לא נמצאה או פג תוקפה.", show_alert=True)
        return {"status": "not_found", "action": "fp_rem", "chat_id": chat_id}
    if entry["chat_id"] != str(chat_id):
        await client.answer_callback_query(cb_id, "אין הרשאה להפעיל תזכורת עבור צ׳אט אחר.", show_alert=True)
        return {"status": "forbidden", "action": "fp_rem", "chat_id": chat_id}
    already = bool(entry["confirmed"])
    entry["confirmed"] = True
    t48 = entry["reminder_t48_date"]
    await client.answer_callback_query(
        cb_id,
        "התזכורת כבר פעילה! ⏰" if already else f"תזכורת נקבעה ל-{t48} ⏰",
    )
    if not already:
        await client.send_message(
            chat_id,
            f"⏰ <b>תזכורת ביטול הופעלה!</b>\nנזכיר לכם ב-<span dir=\"ltr\">{_esc(t48)}</span> "
            f"(48 שעות לפני מועד הביטול החינמי: <span dir=\"ltr\">{_esc(entry['free_cancellation_deadline'])}</span>).",
        )
    return {"status": "ok", "action": "fp_rem", "chat_id": chat_id, "reminder_t48_date": t48, "idempotent": already}


def get_reminder_record(token: str) -> Optional[dict[str, Any]]:
    """Read-only helper for tests and scheduled alert sweepers."""
    rec = _REMINDERS.get(token)
    return dict(rec) if rec else None
