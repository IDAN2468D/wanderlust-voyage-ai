"""Telegram /dna command handler for Agent #55 — Portable Traveler DNA."""
from __future__ import annotations

import html
import json
import re
from typing import Any

from app.api.traveler_dna_schemas import TravelerDnaInput
from app.tools.traveler_dna_tools import export_portable_traveler_dna, to_jsonld_passport

_KV_RE = re.compile(r"\b(pace|luxury|culinary|quiet|walk|kosher|shabbat|currency|allergies)=([^\s]+)", re.I)
_KOSHER_VALUES = {"none", "kosher_style", "strict_glatt"}
_CURRENCY_VALUES = {"ILS", "USD", "EUR"}


def _clamp_int(raw: str, default: int) -> int:
    try:
        return max(0, min(100, int(raw)))
    except ValueError:
        return default


def _clamp_walk(raw: str, default: float) -> float:
    try:
        return max(1.0, min(30.0, float(raw)))
    except ValueError:
        return default


def _parse_bool(raw: str) -> bool:
    return raw.strip().lower() in ("true", "1", "yes", "on", "כן")


def parse_dna_args(arg: str) -> TravelerDnaInput:
    """Parse key=value options or Hebrew taste keywords into TravelerDnaInput."""
    text = (arg or "").strip()
    data: dict[str, Any] = {}
    for match in _KV_RE.finditer(text):
        key, val = match.group(1).lower(), match.group(2).strip()
        if key == "pace":
            data["pace_score"] = _clamp_int(val, 60)
        elif key == "luxury":
            data["luxury_score"] = _clamp_int(val, 55)
        elif key == "culinary":
            data["culinary_score"] = _clamp_int(val, 70)
        elif key == "quiet":
            data["quiet_sleep_priority"] = _clamp_int(val, 75)
        elif key == "walk":
            data["max_daily_walk_km"] = _clamp_walk(val, 8.0)
        elif key == "kosher" and val.lower() in _KOSHER_VALUES:
            data["kosher_level"] = val.lower()
        elif key == "shabbat":
            data["shabbat_observant"] = _parse_bool(val)
        elif key == "currency" and val.upper() in _CURRENCY_VALUES:
            data["preferred_currency"] = val.upper()
        elif key == "allergies":
            data["allergies_tags"] = [t.strip() for t in val.split(",") if t.strip()][:10]

    lower = text.lower()
    if "שומר שבת" in text or "שבת" in text:
        data.setdefault("shabbat_observant", True)
    if "גלאט" in text:
        data.setdefault("kosher_level", "strict_glatt")
    elif "כשר" in text:
        data.setdefault("kosher_level", "kosher_style")
    if "בוטיק" in text or "יוקרה" in text:
        data.setdefault("luxury_score", 85)
    if "שקט" in text:
        data.setdefault("quiet_sleep_priority", 90)
    if "קולינר" in text or "אוכל" in text:
        data.setdefault("culinary_score", 88)
    if "רגוע" in text or "איטי" in text:
        data.setdefault("pace_score", 35)
    elif "מהיר" in text or "אינטנסיבי" in text or "fast" in lower:
        data.setdefault("pace_score", 85)
    return TravelerDnaInput(**data)


def _taste_bar(score: int) -> str:
    filled = max(0, min(10, round(score / 10)))
    return f"{'█' * filled}{'░' * (10 - filled)} {score}"


def format_dna_card_html(passport: Any) -> str:
    """Render an HTML-escaped Hebrew RTL Telegram summary with taste bars."""
    prefs = passport.preferences
    kosher_he = {"none": "ללא", "kosher_style": "סגנון כשר", "strict_glatt": "כשרות גלאט"}.get(
        prefs.kosher_level, "ללא"
    )
    shabbat_he = "כן ✅" if prefs.shabbat_observant else "לא"
    sig_short = html.escape(passport.signature_sha256[:12])
    tags = ", ".join(html.escape(t) for t in prefs.allergies_tags) or "ללא"
    return (
        f"🧬 <b>דרכון Traveler DNA (ללא PII)</b>\n"
        f"🎭 <b>פרסונה:</b> {html.escape(passport.persona_label_he)}\n"
        f"📅 <b>תאריך הנפקה:</b> <span dir=\"ltr\">{html.escape(passport.issued_at_date)}</span>\n\n"
        f"<b>מדדי טעם אישיים:</b>\n"
        f"• קצב טיול: <code dir=\"ltr\">{_taste_bar(prefs.pace_score)}</code>\n"
        f"• רמת יוקרה: <code dir=\"ltr\">{_taste_bar(prefs.luxury_score)}</code>\n"
        f"• קולינריה: <code dir=\"ltr\">{_taste_bar(prefs.culinary_score)}</code>\n"
        f"• שקט לשינה: <code dir=\"ltr\">{_taste_bar(prefs.quiet_sleep_priority)}</code>\n"
        f"• הליכה יומית עד: <span dir=\"ltr\">{prefs.max_daily_walk_km:g} km</span>\n"
        f"• כשרות: {kosher_he} | שומר שבת: {shabbat_he} | מטבע: <span dir=\"ltr\">{prefs.preferred_currency}</span>\n"
        f"• אלרגיות/תגיות: {tags}\n\n"
        f"🔐 <b>חתימת HMAC-SHA256:</b> <code dir=\"ltr\">{sig_short}…</code>\n"
        f"🛡️ <i>Zero-PII: ללא שם, דרכון, מייל, טלפון או פרטי אשראי.</i>\n"
        f"📎 מצורף קובץ <code>.jsonld</code> תואם A2A לשיתוף מאובטח עם סוכני AI."
    )


async def handle_dna_command(client: Any, chat_id: str | int, arg: str = "") -> dict[str, Any]:
    """Handle Telegram `/dna` command and attach downloadable `.jsonld` passport."""
    cid = str(chat_id)
    prefs = parse_dna_args(arg)
    passport = export_portable_traveler_dna(prefs)
    await client.send_message(cid, format_dna_card_html(passport))

    jsonld = to_jsonld_passport(passport)
    doc_bytes = json.dumps(jsonld, ensure_ascii=False, indent=2).encode("utf-8")
    doc_res = await client.send_document(
        cid,
        "traveler-dna-passport.jsonld",
        doc_bytes,
        caption=f"🧬 דרכון A2A חתום (Zero-PII) — {passport.persona_label_he}",
    )
    return {
        "status": "ok",
        "action": "dna",
        "chat_id": cid,
        "passport": passport.model_dump(mode="json"),
        "document_sent": bool(doc_res.get("ok")),
        "document_bytes": len(doc_bytes),
    }
