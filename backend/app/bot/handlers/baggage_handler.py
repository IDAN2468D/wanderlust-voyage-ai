"""Thin Telegram /baggage command & photo handler (Agent #54 — RAM-only)."""
from __future__ import annotations

import asyncio
import html
import re
from typing import Any, Dict, Optional

from app.api.baggage_auditor_schemas import BaggageAuditRequest, BaggageAuditResponse, FareTier
from app.tools.baggage_auditor_tools import audit_baggage

_DIMS_RE = re.compile(r"(\d+(?:\.\d+)?)\s*[x×X*]\s*(\d+(?:\.\d+)?)\s*[x×X*]\s*(\d+(?:\.\d+)?)")
_WEIGHT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:kg|ק\"ג|קג)", re.IGNORECASE)
_TIER_KEYWORDS = (
    ("checked", "checked_20kg"), ("20kg", "checked_20kg"), ("מזוודה", "checked_20kg"),
    ("priority", "cabin_priority"), ("trolley", "cabin_priority"), ("טרולי", "cabin_priority"), ("פריוריטי", "cabin_priority"),
)
_VERDICT_BADGE_HE = {
    "PASS": "✅ עובר (PASS)",
    "BORDERLINE": "🟡 גבולי (BORDERLINE)",
    "GATE_FINE_RISK": "🔴 סיכון קנס בשער (GATE_FINE_RISK)",
}
_BAG_TYPE_HE = {
    "underseat_backpack": "תיק גב מתחת למושב",
    "cabin_trolley": "טרולי עלייה למטוס",
    "oversized_checked": "מזוודה לבטן המטוס",
}


def is_baggage_caption(caption: str) -> bool:
    """Return True when a photo caption invokes /baggage."""
    low = (caption or "").strip().lower()
    return low.startswith("/baggage") or "/baggage" in low.split()


def parse_baggage_args(raw_arg: str, default_for_photo: bool = False) -> Optional[BaggageAuditRequest]:
    """Parse `<airline> [tier] [LxWxH cm] [kg]` into a strict BaggageAuditRequest."""
    text = (raw_arg or "").strip()
    if not text:
        return None
    tier: FareTier = "basic_personal"
    lowered = text.lower()
    for kw, mapped in _TIER_KEYWORDS:
        if kw in lowered:
            tier = mapped  # type: ignore[assignment]
            text = re.sub(re.escape(kw), " ", text, flags=re.IGNORECASE)
            break

    dims_match = _DIMS_RE.search(text)
    if dims_match:
        length_cm, width_cm, depth_cm = (float(dims_match.group(i)) for i in (1, 2, 3))
        text = text[: dims_match.start()] + " " + text[dims_match.end():]
    elif default_for_photo:
        length_cm, width_cm, depth_cm = 55.0, 40.0, 20.0
    else:
        return None

    weight_match = _WEIGHT_RE.search(text)
    weight_kg = float(weight_match.group(1)) if weight_match else 9.0
    if weight_match:
        text = text[: weight_match.start()] + " " + text[weight_match.end():]
    airline = " ".join(re.sub(r"\b(?:cm|ס\"מ|סמ)\b", " ", text, flags=re.IGNORECASE).split()).strip()
    if len(airline) < 2:
        return None
    return BaggageAuditRequest(
        airline=airline[:60], fare_tier=tier, length_cm=length_cm,
        width_cm=width_cm, depth_cm=depth_cm, weight_kg=weight_kg,
    )


def format_baggage_telegram_html(res: BaggageAuditResponse) -> str:
    """Format an RTL-safe Hebrew HTML baggage audit card for Telegram."""
    esc = lambda v: html.escape(str(v or ""), quote=False)  # noqa: E731
    lines = [
        f"🧳 <b>ביקורת כבודה — {esc(res.airline_normalized)}</b>",
        f"סטטוס: <b>{_VERDICT_BADGE_HE.get(res.verdict, res.verdict)}</b>",
        f"מותר ({esc(res.fare_tier)}): <code dir=\"ltr\">{esc(res.allowed_dims_cm)} cm</code> | <code dir=\"ltr\">{res.allowed_weight_kg:g} kg</code>",
    ]
    if max(res.overflow_cm) > 0:
        lines.append(f"חריגת מידות: <code dir=\"ltr\">{'×'.join(f'{v:g}' for v in res.overflow_cm)} cm</code>")
    if res.overweight_kg > 0:
        lines.append(f"חריגת משקל: <code dir=\"ltr\">+{res.overweight_kg:g} kg</code>")
    if res.potential_savings_ils > 0 or res.gate_penalty_cost_ils > 0:
        lines.append(
            f"💰 שדרוג אונליין: <b>₪{res.online_upgrade_cost_ils:,.0f}</b> (€{res.online_upgrade_cost_eur:g}) "
            f"מול קנס בשער: <b>₪{res.gate_penalty_cost_ils:,.0f}</b> (€{res.gate_penalty_cost_eur:g})\n"
            f"🎯 חיסכון פוטנציאלי: <b>₪{res.potential_savings_ils:,.0f}</b>"
        )
    if res.bag_type_estimate:
        lines.append(f"📷 זיהוי תיק מהתמונה: <b>{_BAG_TYPE_HE.get(res.bag_type_estimate, res.bag_type_estimate)}</b>")
    if res.photo_warnings_he:
        lines.extend(f"⚠️ {esc(w)}" for w in res.photo_warnings_he[:2])
    if res.packing_tips_he:
        lines.append("\n<b>טיפים:</b>")
        lines.extend(f"• {esc(t)}" for t in res.packing_tips_he[:3])
    lines.append(f"\n<i>{esc(res.disclaimer_he)}</i>")
    return "\n".join(lines)[:4096]


async def handle_baggage_command(client: Any, chat_id: str, arg: str) -> Dict[str, Any]:
    """Handle text `/baggage <airline> [tier] <LxWxH cm> [kg]` command."""
    try:
        req = parse_baggage_args(arg, default_for_photo=False)
    except ValueError as exc:
        await client.send_message(chat_id, f"⚠️ ערכי כבודה לא תקינים: {html.escape(str(exc), quote=False)}")
        return {"status": "invalid", "action": "baggage", "chat_id": chat_id}
    if req is None:
        await client.send_message(
            chat_id,
            "🧳 <b>בודק כבודה (15 חברות מנתב\"ג)</b>\n"
            "שימוש: <code>/baggage Wizz Air 55x40x20 9.5kg</code>\n"
            "או שלחו תמונת מזוודה עם כיתוב: <code>/baggage Ryanair</code> (עד 5MB, ללא שמירה).",
        )
        return {"status": "usage", "action": "baggage", "chat_id": chat_id}
    res = await asyncio.to_thread(audit_baggage, req)
    await client.send_message(chat_id, format_baggage_telegram_html(res))
    return {"status": "ok", "action": "baggage", "chat_id": chat_id, "airline": res.airline_normalized, "verdict": res.verdict, "potential_savings_ils": res.potential_savings_ils}


async def handle_baggage_photo(
    client: Any, chat_id: str, image_bytes: bytes, caption: str = "", file_id: str = ""
) -> Dict[str, Any]:
    """Validate and audit a Telegram `/baggage` luggage photo strictly in RAM."""
    cleaned = re.sub(r"/baggage\b", "", caption or "", flags=re.IGNORECASE).strip()
    req = parse_baggage_args(cleaned, default_for_photo=True) or BaggageAuditRequest(
        airline="Wizz Air", fare_tier="basic_personal", length_cm=55.0, width_cm=40.0, depth_cm=20.0, weight_kg=9.0
    )
    try:
        res = await asyncio.to_thread(audit_baggage, req, image_bytes=image_bytes)
    except ValueError as exc:
        await client.send_message(chat_id, f"⚠️ {html.escape(str(exc), quote=False)}")
        return {"status": "error", "action": "photo_baggage_invalid", "chat_id": chat_id, "file_id": file_id, "error": str(exc)}
    await client.send_message(chat_id, format_baggage_telegram_html(res))
    return {
        "status": "ok", "action": "photo_baggage", "chat_id": chat_id, "file_id": file_id,
        "airline": res.airline_normalized, "verdict": res.verdict,
        "bag_type_estimate": res.bag_type_estimate, "fallback_used": res.fallback_used,
    }
