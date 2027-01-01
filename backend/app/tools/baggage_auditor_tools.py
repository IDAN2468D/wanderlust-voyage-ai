"""Agent #54 — Airline Baggage Tetris & Carry-On Vision Auditor (RAM-only)."""
from __future__ import annotations

import base64
import json
import logging
import os
from typing import List, Optional, Tuple

import httpx

from app.api.baggage_auditor_schemas import (
    ALLOWED_BAGGAGE_MIMES, MAX_BAGGAGE_IMAGE_BYTES,
    BagTypeEstimate, BaggageAuditRequest, BaggageAuditResponse, BaggageVerdict,
)
from app.core.config import settings
from app.tools.airline_baggage_data import EUR_TO_ILS, EUR_TO_USD, FareTierRule, normalize_airline

logger = logging.getLogger("baggage_auditor_tools")
GEMINI_TIMEOUT_SEC = 5.0
DISCLAIMER_HE = (
    "מידע בלבד: מדיניות המידות, המשקל והקנסות בשער עשויה להשתנות. "
    "יש לאמת סופית באתר הרשמי של חברת התעופה לפני ההגעה לנתב\"ג. תמונות מעובדות בזיכרון בלבד ואינן נשמרות."
)


def detect_baggage_mime(data: bytes) -> Optional[str]:
    """Identify JPEG, PNG, or WEBP strictly from magic bytes."""
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def validate_baggage_image(
    data: bytes, declared_mime: Optional[str] = None
) -> Tuple[bool, int, str, Optional[str]]:
    """Validate uploaded luggage photo strictly in RAM (<= 5MB + magic bytes)."""
    if not data:
        return False, 400, "הקובץ ריק / Uploaded image is empty.", None
    if len(data) > MAX_BAGGAGE_IMAGE_BYTES:
        return False, 413, "גודל התמונה חורג ממגבלת 5MB / Image exceeds 5 MB limit.", None
    detected = detect_baggage_mime(data)
    if detected is None:
        return False, 400, "פורמט לא נתמך (נדרש JPEG, PNG או WEBP) / Unsupported format.", None
    norm = (declared_mime or "").split(";", 1)[0].strip().lower()
    norm = "image/jpeg" if norm == "image/jpg" else norm
    if norm and (norm not in ALLOWED_BAGGAGE_MIMES or norm != detected):
        return False, 400, f"סוג MIME ({norm}) אינו תואם לתוכן הקובץ ({detected}).", None
    return True, 200, "ok", detected


def _classify_bag_offline(sorted_dims: List[float], verdict: BaggageVerdict) -> Tuple[BagTypeEstimate, List[str]]:
    bag_type: BagTypeEstimate = (
        "underseat_backpack" if sorted_dims[0] <= 45.0
        else "cabin_trolley" if sorted_dims[0] <= 60.0
        else "oversized_checked"
    )
    warnings: List[str] = []
    if bag_type == "cabin_trolley":
        warnings.append("מדדו את גובה הגלגלים והידית העליונה — לעיתים הם מוסיפים 2-4 ס\"מ מעל הגוף.")
    if verdict != "PASS":
        warnings.append("בתיק גמיש/מלא ייתכנו בליטות בכיס הקדמי שעלולות להיתקע בכלוב המדידה (Sizer).")
    return bag_type, warnings


def _inspect_photo_ram(
    image_bytes: bytes, mime: str, sorted_dims: List[float], verdict: BaggageVerdict, force_offline: bool
) -> Tuple[BagTypeEstimate, List[str], bool]:
    api_key = (
        getattr(settings, "GEMINI_API_KEY", "")
        or os.getenv("GEMINI_API_KEY", "")
        or os.getenv("GOOGLE_API_KEY", "")
    ).strip()
    if force_offline or not api_key or os.getenv("PYTEST_CURRENT_TEST"):
        bag_type, warnings = _classify_bag_offline(sorted_dims, verdict)
        return bag_type, warnings, True
    try:
        model = getattr(settings, "GEMINI_MODEL", "") or "gemini-2.5-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        prompt = (
            "Return strict JSON with keys: bag_type_estimate (underseat_backpack|cabin_trolley|oversized_checked) "
            "and photo_warnings_he (list of up to 3 short Hebrew warnings about soft-bag bulges or wheel height)."
        )
        img_b64 = base64.b64encode(image_bytes).decode("ascii")
        body = {
            "contents": [{"parts": [{"text": prompt}, {"inline_data": {"mime_type": mime, "data": img_b64}}]}],
            "generationConfig": {"response_mime_type": "application/json"},
        }
        with httpx.Client(timeout=GEMINI_TIMEOUT_SEC) as client:
            resp = client.post(url, json=body)
            resp.raise_for_status()
            parsed = json.loads(resp.json()["candidates"][0]["content"]["parts"][0]["text"])
        raw_type = parsed.get("bag_type_estimate")
        valid_types = ("underseat_backpack", "cabin_trolley", "oversized_checked")
        bag_type = raw_type if raw_type in valid_types else _classify_bag_offline(sorted_dims, verdict)[0]
        return bag_type, [str(w) for w in (parsed.get("photo_warnings_he") or [])][:3], False
    except Exception as exc:
        logger.warning("Gemini baggage photo check failed (%s) — offline fallback", type(exc).__name__)
        bag_type, warnings = _classify_bag_offline(sorted_dims, verdict)
        return bag_type, warnings, True


def _build_tips_he(
    airline: str, tier: str, rule: FareTierRule, verdict: BaggageVerdict,
    overflow: List[float], overweight: float, savings_ils: float,
) -> List[str]:
    allowed_str = f"{int(rule.dims_cm[0])}×{int(rule.dims_cm[1])}×{int(rule.dims_cm[2])} cm"
    if verdict == "PASS":
        return [
            f"הכבודה עומדת במגבלת {airline} ({allowed_str}, עד {rule.max_weight_kg:g} kg).",
            "השאירו מעט מקום פנוי בתיק למקרה של קניות בדיוטי-פרי בחזור.",
        ]
    tips: List[str] = []
    if max(overflow) > 0:
        tips.append(f"חריגה של {max(overflow):g} ס\"מ מהמותר ב-{airline} ({allowed_str}).")
    if overweight > 0:
        tips.append(f"חריגת משקל של {overweight:g} ק\"ג — העבירו פריטים כבדים (נעליים/מטענים) ללבוש או לתיק אישי.")
    if tier == "basic_personal" and savings_ils > 0:
        tips.append(f"מומלץ לשדרג ל-Priority / טרולי אונליין לפני הצ'ק-אין כדי לחסוך כ-₪{savings_ils:,.0f} לעומת קנס בשער.")
    else:
        tips.append("מומלץ לשקול רכישת תוספת כבודה מראש באתר כדי להימנע מתשלום יקר בדלפק.")
    if verdict == "BORDERLINE":
        tips.append("גבולי מאוד: הוציאו מעיל/ספר לפני העלייה למטוס והקטינו נפח ברצועות הידוק.")
    return tips


def audit_baggage(
    req: BaggageAuditRequest,
    image_bytes: Optional[bytes] = None,
    declared_mime: Optional[str] = None,
    force_offline: bool = False,
) -> BaggageAuditResponse:
    """Audit bag dimensions/weight (and optional RAM-only photo) against TLV airline rules."""
    airline_name, policy, policy_fallback = normalize_airline(req.airline)
    rule = policy.tiers[req.fare_tier]
    bag_sorted = sorted([req.length_cm, req.width_cm, req.depth_cm], reverse=True)
    allowed_sorted = sorted(rule.dims_cm, reverse=True)
    overflow_cm = [round(max(0.0, b - a), 2) for b, a in zip(bag_sorted, allowed_sorted)]
    max_overflow = max(overflow_cm)
    overweight_kg = round(max(0.0, req.weight_kg - rule.max_weight_kg), 2)

    if max_overflow == 0.0 and overweight_kg == 0.0:
        verdict, online_eur, gate_eur = "PASS", 0.0, 0.0
    elif max_overflow <= 2.0 and overweight_kg <= 0.5:
        verdict, online_eur, gate_eur = "BORDERLINE", rule.online_upgrade_eur, rule.gate_penalty_eur
    else:
        verdict, online_eur, gate_eur = "GATE_FINE_RISK", rule.online_upgrade_eur, rule.gate_penalty_eur

    online_ils, gate_ils = round(online_eur * EUR_TO_ILS, 2), round(gate_eur * EUR_TO_ILS, 2)
    savings_ils = round(max(0.0, gate_ils - online_ils), 2)
    bag_type: Optional[BagTypeEstimate] = None
    photo_warnings: List[str] = []
    photo_fallback = False
    if image_bytes is not None:
        ok, _code, msg, mime = validate_baggage_image(image_bytes, declared_mime)
        if not ok or mime is None:
            raise ValueError(msg)
        bag_type, photo_warnings, photo_fallback = _inspect_photo_ram(
            image_bytes, mime, bag_sorted, verdict, force_offline
        )

    allowed_str = f"{int(allowed_sorted[0])}x{int(allowed_sorted[1])}x{int(allowed_sorted[2])}"
    return BaggageAuditResponse(
        airline_normalized=airline_name, fare_tier=req.fare_tier, allowed_dims_cm=allowed_str,
        allowed_weight_kg=rule.max_weight_kg, verdict=verdict, overflow_cm=overflow_cm,
        overweight_kg=overweight_kg, online_upgrade_cost_ils=online_ils, gate_penalty_cost_ils=gate_ils,
        potential_savings_ils=savings_ils, online_upgrade_cost_eur=round(online_eur, 2),
        gate_penalty_cost_eur=round(gate_eur, 2), online_upgrade_cost_usd=round(online_eur * EUR_TO_USD, 2),
        gate_penalty_cost_usd=round(gate_eur * EUR_TO_USD, 2), bag_type_estimate=bag_type,
        photo_warnings_he=photo_warnings,
        packing_tips_he=_build_tips_he(airline_name, req.fare_tier, rule, verdict, overflow_cm, overweight_kg, savings_ils),
        disclaimer_he=DISCLAIMER_HE, rules_version=policy.version, stored_to_disk=False,
        fallback_used=policy_fallback or photo_fallback,
    )
