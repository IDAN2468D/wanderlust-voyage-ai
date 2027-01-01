"""Thin Telegram /lens command & photo handler (Agent #49 — RAM-only)."""
from __future__ import annotations

import asyncio
import html
from typing import Any, Dict

from app.api.street_lens_schemas import StreetLensResponse
from app.tools.street_vision_lens_tools import analyze_street_lens_image, infer_category_hint

_VERDICT_BADGE_HE = {
    "SAFE_CLEAR": "🟢 מותר / ברור",
    "CAUTION": "🟡 שים לב",
    "RISK_WARNING": "🔴 אזהרת קנס / אלרגן",
}
_CATEGORY_LABEL_HE = {
    "transit_kiosk": "🚇 מכונת כרטיסים",
    "parking_ztl_sign": "🅿️ תמרור חניה / ZTL",
    "supermarket_product": "🛒 מוצר סופר / כשרות",
    "pharmacy_label": "💊 תווית תרופה (OTC)",
    "general_sign": "🪧 שלט כללי",
}


def format_street_lens_telegram_html(res: StreetLensResponse) -> str:
    """Render Hebrew RTL HTML verdict card for Telegram /lens photos."""
    esc = lambda v: html.escape(str(v or ""), quote=False)  # noqa: E731
    badge = _VERDICT_BADGE_HE.get(res.verdict, "🟡 שים לב")
    cat_lbl = _CATEGORY_LABEL_HE.get(res.category, "🪧 שלט")
    lines = [
        f"📸 <b>{cat_lbl} — {badge}</b>",
        f"<b>{esc(res.headline_he)}</b>",
        f"<code>{esc(res.detected_original_text)}</code>",
    ]
    if res.estimated_fine_or_price_ils is not None:
        usd = f"${res.estimated_fine_or_price_usd:.0f}" if res.estimated_fine_or_price_usd is not None else ""
        eur = f"€{res.estimated_fine_or_price_eur:.0f}" if res.estimated_fine_or_price_eur is not None else ""
        lines.append(f"💰 הערכת מחיר/קנס: <b>₪{res.estimated_fine_or_price_ils:,.0f}</b> ({usd} / {eur})")
    if res.step_by_step_he:
        lines.append("\n<b>צעדים מומלצים:</b>")
        lines.extend(esc(s) for s in res.step_by_step_he[:5])
    if res.risk_flags_he:
        lines.append("\n<b>דגלי אזהרה:</b> " + " · ".join(esc(r) for r in res.risk_flags_he[:3]))
    if res.disclaimer_he:
        lines.append(f"\n<i>⚠️ {esc(res.disclaimer_he)}</i>")
    return "\n".join(lines)[:4096]


def is_lens_caption(caption: str) -> bool:
    """Return True when photo caption explicitly invokes /lens."""
    low = (caption or "").strip().lower()
    return low.startswith("/lens") or "/lens" in low.split()


async def handle_lens_command(client: Any, chat_id: str, arg: str) -> Dict[str, Any]:
    """Handle text /lens [category] command with usage prompt or instant offline hint preview."""
    cat = infer_category_hint(arg) if (arg or "").strip() else None
    if cat:
        label = _CATEGORY_LABEL_HE[cat]
        await client.send_message(
            chat_id,
            f"📷 <b>עדשת רחוב פעילה ({label})</b>\n"
            "שלחו תמונה (JPEG/PNG/WEBP עד 5MB) עם הכיתוב <code>/lens</code> לפענוח מידי בזיכרון בלבד.",
        )
        return {"status": "awaiting_photo", "action": "lens", "chat_id": chat_id, "category_hint": cat}
    await client.send_message(
        chat_id,
        "📷 שלחו תמונה עם הכיתוב <code>/lens</code> (או <code>/lens parking</code>, <code>/lens transit</code>, <code>/lens pharmacy</code>, <code>/lens kosher</code>) לפענוח מידי בעברית.",
    )
    return {"status": "usage", "action": "lens", "chat_id": chat_id}


async def handle_lens_photo(client: Any, chat_id: str, image_bytes: bytes, caption: str = "", file_id: str = "") -> Dict[str, Any]:
    """Validate and decode a Telegram /lens photo strictly in memory."""
    hint = caption.replace("/lens", "", 1).strip() if caption else ""
    try:
        res = await asyncio.to_thread(analyze_street_lens_image, image_bytes, category_hint=hint or None)
    except ValueError as exc:
        await client.send_message(chat_id, f"⚠️ {html.escape(str(exc), quote=False)}")
        return {"status": "error", "action": "photo_lens_invalid", "chat_id": chat_id, "file_id": file_id, "error": str(exc)}
    await client.send_message(chat_id, format_street_lens_telegram_html(res))
    return {
        "status": "ok",
        "action": "photo_lens",
        "chat_id": chat_id,
        "file_id": file_id,
        "category": res.category,
        "verdict": res.verdict,
        "fallback_used": res.fallback_used,
    }
