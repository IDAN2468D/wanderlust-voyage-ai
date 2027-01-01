"""Telegram /bleisure command handler returning RTL summary + UTF-8-BOM CSV (Agent #57)."""

from __future__ import annotations

import html
from typing import Any

from app.api.bleisure_schemas import BleisureExpenseItem, BleisureSplitRequest, BleisureSplitResponse
from app.tools.bleisure_expense_tools import (
    evaluate_bleisure_split,
    export_bleisure_csv,
    sanitize_download_filename,
)

_STATUS_ICON = {
    "COMPLIANT": "✅",
    "CAPPED_PARTIAL": "⚠️",
    "PERSONAL_ONLY": "🏖️",
}


def _default_demo_request(trip_name: str) -> BleisureSplitRequest:
    """Build a realistic conference + weekend bleisure sample request for quick Telegram summary."""
    clean_name = (trip_name or "").strip()[:100]
    if len(clean_name) < 2:
        clean_name = "כנס עסקי וסופ״ש"
    return BleisureSplitRequest(
        trip_name=clean_name,
        daily_per_diem_ils=320.0,
        max_hotel_night_ils=900.0,
        items=[
            BleisureExpenseItem(date_str="15/06/2027", category="flight", description="TLV Round-Trip Conference Flight", amount_ils=2200.0, is_work_day=True),
            BleisureExpenseItem(date_str="15/06/2027", category="hotel", description="Conference Hotel (Work Night)", amount_ils=1100.0, is_work_day=True),
            BleisureExpenseItem(date_str="16/06/2027", category="meal", description="Team Dinner (Work Day)", amount_ils=380.0, is_work_day=True),
            BleisureExpenseItem(date_str="18/06/2027", category="hotel", description="Weekend Personal Extension", amount_ils=700.0, is_work_day=False),
            BleisureExpenseItem(date_str="19/06/2027", category="leisure", description="Museum & City Tour", amount_ils=240.0, is_work_day=False),
        ],
    )


def _parse_inline_items(args_text: str) -> BleisureSplitRequest:
    """Parse `/bleisure <trip_name>` or simple semicolon-separated `<date> <cat> <amount> <work|personal> <desc>`."""
    raw = (args_text or "").strip()
    if ";" not in raw:
        return _default_demo_request(raw)
    chunks = [c.strip() for c in raw.split(";") if c.strip()]
    trip_name = chunks[0][:100] if len(chunks[0]) >= 2 else "Bleisure Trip"
    parsed_items: list[BleisureExpenseItem] = []
    valid_cats = {"flight", "hotel", "meal", "ground_transit", "leisure"}
    for part in chunks[1:]:
        tokens = part.split(maxsplit=4)
        if len(tokens) < 4:
            continue
        date_str, cat, amt_str, day_flag = tokens[0], tokens[1].lower(), tokens[2], tokens[3].lower()
        desc = tokens[4] if len(tokens) >= 5 else f"{cat} expense"
        if cat not in valid_cats:
            continue
        parsed_items.append(
            BleisureExpenseItem(
                date_str=date_str,
                category=cat,  # type: ignore[arg-type]
                description=desc[:120],
                amount_ils=float(amt_str.replace(",", "")),
                is_work_day=day_flag in ("work", "עבודה", "true", "1"),
            )
        )
    if not parsed_items:
        return _default_demo_request(trip_name)
    return BleisureSplitRequest(trip_name=trip_name, items=parsed_items)


def render_bleisure_summary_html(summary: BleisureSplitResponse) -> str:
    """Render concise RTL Hebrew HTML bleisure split card with non-CPA disclaimer."""
    esc = lambda v: html.escape(str(v or ""), quote=False)  # noqa: E731
    lines = [
        f"💼 <b>פיצול הוצאות Bleisure (Agent #57) — {esc(summary.trip_name)}</b>",
        f"🧾 <b>סה״כ טיול:</b> \u200e₪{summary.total_trip_ils:,.2f}\u200e",
        f"✅ <b>להחזר חברה:</b> <b>\u200e₪{summary.total_reimbursable_ils:,.2f}\u200e</b>",
        f"🏖️ <b>חלק אישי:</b> \u200e₪{summary.total_personal_ils:,.2f}\u200e",
        f"🚨 <b>חריגות תקרה:</b> {summary.policy_violations_count}",
        "",
    ]
    for item in summary.items[:8]:
        icon = _STATUS_ICON.get(item.policy_status, "•")
        lines.append(
            f"{icon} <b>{esc(item.description)}</b> ({esc(item.date_str)}) — "
            f"חברה: \u200e₪{item.reimbursable_ils:,.0f}\u200e | "
            f"אישי: \u200e₪{item.personal_ils:,.0f}\u200e"
        )
    lines.append(f"\n<i>⚠️ {esc(summary.disclaimer_he)}</i>")
    return "\n".join(lines)[:4096]


async def handle_bleisure_command(client: Any, chat_id: int | str, args_text: str = "") -> dict[str, Any]:
    """Handle Telegram `/bleisure` command: send RTL summary + formula-safe UTF-8-BOM CSV."""
    cid = str(chat_id).strip()
    try:
        req = _parse_inline_items(args_text)
    except ValueError as exc:
        await client.send_message(
            cid,
            f"❌ קלט לא תקין: {html.escape(str(exc), quote=False)}\n"
            "דוגמה: <code>/bleisure כנס מדריד</code>",
        )
        return {"status": "invalid_input", "action": "bleisure", "chat_id": cid}

    summary = evaluate_bleisure_split(req)
    csv_bytes = export_bleisure_csv(summary)
    filename = sanitize_download_filename(summary.trip_name)

    await client.send_message(cid, render_bleisure_summary_html(summary))
    await client.send_document(
        cid,
        filename=filename,
        content_bytes=csv_bytes,
        caption=f"📊 דוח Bleisure (UTF-8-BOM) — להחזר: ₪{summary.total_reimbursable_ils:,.2f} | אישי: ₪{summary.total_personal_ils:,.2f}",
    )
    return {
        "status": "ok",
        "action": "bleisure",
        "chat_id": cid,
        "total_reimbursable_ils": summary.total_reimbursable_ils,
        "total_personal_ils": summary.total_personal_ils,
        "policy_violations_count": summary.policy_violations_count,
        "csv_filename": filename,
    }
