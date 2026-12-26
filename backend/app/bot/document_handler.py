"""
Telegram PDF Document Importer Handler (`document_handler.py`).
Processes `message.document` PDFs (`.pdf` / `application/pdf`) strictly in memory:
enforces <= 5 MB cap and `%PDF-` magic-byte header BEFORE calling the parser,
extracts reservations via `reservation_importer_tools`, flags conflicts/missing nights,
and attaches an RFC 5545 `.ics` calendar file via `calendar_tools` + `client.send_document`.
"""
import asyncio
import html
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from app.tools.reservation_importer_tools import detect_schedule_conflicts, extract_reservations_from_content

logger = logging.getLogger("telegram_document_handler")

MAX_PDF_BYTES = 5 * 1024 * 1024
PDF_MAGIC = b"%PDF-"
_SIM_SENTINEL = b"SIMULATED_MEDIA_BYTES"
_SIM_PDF_BYTES = (
    b"%PDF-1.4\nFlight LY385 TLV->FCO PNR:SIM77X 15/10/2026 07:30 15/10/2026 11:15 USD 420\n\n"
    b"Hotel Roma Centrale Check-in 15/10/2026 15:00 Check-out 18/10/2026 11:00 EUR 540\n"
)
_TYPE_ICONS = {"flight": "✈️", "hotel": "🏨", "transfer": "🚐", "activity": "🎟️"}
_CUR_SYM = {"ILS": "₪", "USD": "$", "EUR": "€"}


def _esc(value: Any) -> str:
    return html.escape(str(value or ""), quote=False)


def _is_pdf_descriptor(filename: str, mime_type: str) -> bool:
    return filename.strip().lower().endswith(".pdf") or mime_type.strip().lower() == "application/pdf"


def _fmt_price(amount: float, currency: str, amount_ils: float) -> str:
    cur = str(currency or "").upper()
    ils_txt = f"₪{int(round(amount_ils)):,}"
    return ils_txt if cur == "ILS" else f"{_CUR_SYM.get(cur, '')}{amount:,.0f} ({ils_txt})"


def _derive_cal_meta(items: List[Any]) -> Tuple[str, str, int, Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    flights = [r for r in items if getattr(r, "type", "") == "flight"]
    hotels = [r for r in items if getattr(r, "type", "") == "hotel"]
    dest = (
        (flights[0].destination if flights and flights[0].destination else "")
        or (hotels[0].location if hotels and hotels[0].location else "")
        or getattr(items[0], "location", "") or "Imported Trip"
    )
    starts = [str(getattr(r, "start_datetime", ""))[:10] for r in items if getattr(r, "start_datetime", "")]
    ends = [str(getattr(r, "end_datetime", ""))[:10] for r in items if getattr(r, "end_datetime", "")]
    start_iso = min(starts) if starts else (datetime.now() + timedelta(days=14)).strftime("%Y-%m-%d")
    try:
        dt_s = datetime.strptime(start_iso, "%Y-%m-%d")
        dt_e = datetime.strptime(max(ends), "%Y-%m-%d") if ends else dt_s + timedelta(days=3)
        days = max(1, min(30, (dt_e - dt_s).days + 1))
    except ValueError:
        days = 3
    f_info = {"flight_number": flights[0].confirmation_code} if flights else None
    h_info = {"name": hotels[0].title} if hotels else None
    return str(dest).strip() or "Imported Trip", start_iso, days, f_info, h_info


def _build_ics_bytes(items: List[Any]) -> Tuple[bytes, str, str]:
    dest, start_iso, days, f_info, h_info = _derive_cal_meta(items)
    slug = re.sub(r"[^a-zA-Z0-9\u0590-\u05ff]+", "_", dest).strip("_") or "trip"
    fname = f"wanderlust_import_{slug}_{start_iso}.ics"
    try:
        from app.tools.calendar_tools import generate_trip_calendar_pack
        pack = generate_trip_calendar_pack(dest, start_iso, days, flight_info=f_info, hotel_info=h_info)
        return pack["ical_data"].encode("utf-8"), fname, str(pack.get("google_calendar_url") or "")
    except Exception as exc:
        logger.warning("calendar_tools fallback for .ics: %s", type(exc).__name__)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Wanderlust Voyage AI//PDF Import//HE"]
        for r in items:
            s_tok = re.sub(r"[^0-9]", "", str(r.start_datetime or ""))[:8] or stamp[:8]
            lines.extend(["BEGIN:VEVENT", f"UID:{r.id}@wanderlust", f"DTSTAMP:{stamp}",
                          f"DTSTART;VALUE=DATE:{s_tok}", f"SUMMARY:{r.title} ({r.confirmation_code})", "END:VEVENT"])
        lines.append("END:VCALENDAR")
        return "\r\n".join(lines).encode("utf-8"), fname, ""


def _render_import_html(filename: str, items: List[Any], conflicts: List[Any], warnings: List[str]) -> str:
    lines = [f"📄 <b>ייבוא הזמנות מ-PDF הושלם</b> (<code>{_esc(filename)}</code>)",
             f"נמצאו <b>{len(items)}</b> הזמנות (מעובד בזיכרון בלבד):", ""]
    total_ils = 0.0
    for r in items[:10]:
        end_part = f" → {_esc(r.end_date_dmy)}" if r.end_date_dmy and r.end_date_dmy != r.start_date_dmy else ""
        d_rng = f"{_esc(r.start_date_dmy)}{end_part}"
        price = f" | {_fmt_price(r.amount, r.currency, r.amount_ils)}" if r.amount > 0 else ""
        total_ils += float(r.amount_ils or 0.0)
        icon = _TYPE_ICONS.get(str(r.type), "📌")
        lines.append(
            f"{icon} <b>{_esc(r.title)}</b>\n   📅 {d_rng} | קוד: <code>{_esc(r.confirmation_code)}</code>{price}"
        )
    if total_ils > 0:
        lines.append(f"\n💳 <b>סה\"כ מזוהה:</b> ₪{int(round(total_ils)):,}")
    if conflicts:
        lines.extend(["", "⚠️ <b>התראות לו\"ז ולילות חסרים:</b>"])
        lines.extend(f"{'🚨' if c.severity == 'critical' else '⚠️'} {_esc(c.message_he)}" for c in conflicts[:6])
    if warnings:
        lines.append(f"\n<i>ℹ️ {_esc(warnings[0])}</i>")
    return "\n".join(lines)[:4096]


def _size_error(num_bytes: int) -> str:
    mb = num_bytes / (1024 * 1024)
    return f"❌ הקובץ גדול מדי ({mb:.1f} MB). המקסימום המותר הוא <b>5 MB</b> (File exceeds 5 MB limit)."


def _validate_pdf_bytes(data: bytes) -> Optional[Tuple[str, str]]:
    """Return (error_code, error_html) when bytes violate size cap or `%PDF-` magic header."""
    if len(data) > MAX_PDF_BYTES:
        return "document_too_large", _size_error(len(data))
    if not data or not data.startswith(PDF_MAGIC):
        return ("invalid_pdf_magic",
                "❌ קובץ לא תקין: אינו PDF אמיתי (חסרה חתימת <code>%PDF-</code>). "
                "Invalid PDF format — spoofed or corrupted file rejected.")
    return None


def _safe_int(value: Any) -> int:
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


async def handle_document_update(client: Any, msg: Dict[str, Any]) -> Dict[str, Any]:
    """Handle Telegram `message.document` PDF uploads strictly in memory."""
    chat_id = str((msg.get("chat") or {}).get("id") or "")
    doc = msg.get("document")
    if not chat_id or not isinstance(doc, dict):
        return {"status": "ignored", "action": "document_empty", "chat_id": chat_id}
    filename = str(doc.get("file_name") or "document.pdf").strip()
    mime_type = str(doc.get("mime_type") or "").strip()
    if not _is_pdf_descriptor(filename, mime_type):
        err = "📄 נתמכים קבצי <b>PDF</b> בלבד (<code>.pdf</code> / <code>application/pdf</code>). PDF only."
        await client.send_message(chat_id, err)
        return {"status": "rejected", "action": "document_unsupported_type", "chat_id": chat_id, "filename": filename}
    declared_size = _safe_int(doc.get("file_size"))
    if declared_size > MAX_PDF_BYTES:
        await client.send_message(chat_id, _size_error(declared_size))
        return {"status": "rejected", "action": "document_too_large", "chat_id": chat_id, "size_bytes": declared_size}
    file_id = str(doc.get("file_id") or "")
    if not file_id:
        return {"status": "ignored", "action": "document_missing_file_id", "chat_id": chat_id}
    if hasattr(client, "send_chat_action"):
        await client.send_chat_action(chat_id, "typing")
    file_info = await client.get_file(file_id)
    file_path = str((file_info.get("result") or {}).get("file_path") or f"sim/{filename}")
    raw_bytes = await client.download_file_bytes(file_path)
    # TelegramBotClient simulation sentinel only; real/spoofed bytes are strictly validated.
    if raw_bytes == _SIM_SENTINEL and not getattr(client, "is_configured", True):
        raw_bytes = _SIM_PDF_BYTES
    invalid = _validate_pdf_bytes(raw_bytes)
    if invalid:
        err_code, err_html = invalid
        await client.send_message(chat_id, err_html)
        return {
            "status": "rejected", "action": err_code, "chat_id": chat_id,
            "filename": filename, "size_bytes": len(raw_bytes),
        }
    reservations, engine, warnings = await asyncio.to_thread(
        extract_reservations_from_content, raw_bytes, filename, mime_type or "application/pdf")
    if not reservations:
        await client.send_message(chat_id, "📄 קובץ ה-PDF נקרא בזיכרון, אך לא זוהו תאריכי טיסה או מלון.")
        return {
            "status": "ok", "action": "document_no_reservations",
            "chat_id": chat_id, "filename": filename, "engine": engine,
        }
    conflicts = detect_schedule_conflicts(reservations)
    ics_bytes, ics_name, gcal_url = _build_ics_bytes(reservations)
    markup = {"inline_keyboard": [[{"text": "📅 הוסף ליומן Google", "url": gcal_url}]]} if gcal_url else None
    summary_html = _render_import_html(filename, reservations, conflicts, warnings)
    await client.send_message(chat_id, summary_html, reply_markup=markup)
    ics_sent = False
    if hasattr(client, "send_document"):
        try:
            cap = f"📎 קובץ יומן <code>.ics</code> מתוך {_esc(filename)}"
            doc_res = await client.send_document(chat_id, filename=ics_name, content=ics_bytes, caption=cap)
            ics_sent = bool(doc_res.get("ok"))
        except Exception as exc:
            logger.warning("Failed sending .ics attachment: %s", type(exc).__name__)
    return {
        "status": "ok", "action": "document_pdf_import", "chat_id": chat_id, "filename": filename,
        "engine": engine, "reservations_count": len(reservations), "conflicts_count": len(conflicts),
        "ics_filename": ics_name, "ics_sent": ics_sent,
    }
