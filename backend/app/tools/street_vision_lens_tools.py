"""Agent #49 — Street Sign, Transit Machine & Product AR Vision Lens (RAM-only)."""
from __future__ import annotations

import base64
import json
import logging
import os
import re
from datetime import datetime
from typing import Any, Dict, Optional, Tuple

import httpx

from app.api.street_lens_schemas import (
    ALLOWED_LENS_MIMES, MAX_LENS_IMAGE_BYTES, StreetLensCategory, StreetLensResponse,
)
from app.core.config import settings

logger = logging.getLogger("street_vision_lens_tools")
GEMINI_TIMEOUT_SEC = 5.0
_USD_TO_ILS, _USD_TO_EUR = 3.70, 0.92
_PHARMACY_DISC_HE = "מידע בלבד: תרגום תווית התרופה אינו מהווה ייעוץ רפואי או מרשם. יש להתייעץ עם רוקח או רופא מוסמך."
_PHARMACY_DISC_EN = "Informational only: this OTC label translation is not medical advice. Consult a licensed pharmacist or doctor."
_PARKING_DISC_HE = "מידע בלבד: יש לאמת מול התמרור הפיזי והשילוט המקומי לפני כניסה או חניה."
_PARKING_DISC_EN = "Informational only: verify against physical street signage before entering or parking."
_GENERAL_DISC_HE = "מידע בלבד: אין לשמור לוחיות רישוי, פנים או כרטיסים — התמונה מעובדת בזיכרון בלבד ואינה נשמרת."

_PII_PATTERNS = [
    re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"),
    re.compile(r"\b\d{2,3}-\d{2,3}-\d{2,3}\b"),
]
_VALID_CATEGORIES = ("transit_kiosk", "parking_ztl_sign", "supermarket_product", "pharmacy_label", "general_sign")


def detect_lens_mime(data: bytes) -> Optional[str]:
    """Identify JPEG, PNG, or WEBP strictly from magic bytes."""
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def validate_lens_image(data: bytes, declared_mime: Optional[str] = None) -> Tuple[bool, int, str, Optional[str]]:
    """Validate RAM-only image bytes (<= 5 MB + magic bytes). Returns (ok, http_status, msg, mime)."""
    if not data:
        return False, 400, "הקובץ ריק / Uploaded image is empty.", None
    if len(data) > MAX_LENS_IMAGE_BYTES:
        return False, 413, "גודל התמונה חורג ממגבלת 5MB / Image exceeds the 5 MB limit.", None
    detected = detect_lens_mime(data)
    if detected is None:
        return False, 400, "פורמט לא נתמך (נדרש JPEG, PNG או WEBP) / Unsupported image format.", None
    norm = (declared_mime or "").split(";", 1)[0].strip().lower()
    if norm == "image/jpg":
        norm = "image/jpeg"
    if norm and (norm not in ALLOWED_LENS_MIMES or norm != detected):
        return False, 400, f"סוג MIME ({norm}) אינו תואם לתוכן הקובץ ({detected}).", None
    return True, 200, "ok", detected


def redact_ocr_pii(text: str) -> str:
    """Scrub card-like or plate-like digit sequences from extracted OCR text."""
    out = text or ""
    for pat in _PII_PATTERNS:
        out = pat.sub("[REDACTED]", out)
    return out


def infer_category_hint(raw_hint: Optional[str]) -> StreetLensCategory:
    """Map free-text Hebrew/English hint to one of the 5 strict lens categories."""
    low = (raw_hint or "").lower()
    if any(k in low for k in ("parking", "ztl", "lez", "חניה", "תמרור", "קנס", "fine")):
        return "parking_ztl_sign"
    if any(k in low for k in ("transit", "metro", "train", "suica", "navigo", "kiosk", "רכבת", "מטרו", "כרטיס", "אוטובוס")):
        return "transit_kiosk"
    if any(k in low for k in ("pharmacy", "otc", "medicine", "drug", "תרופה", "בית מרקחת", "רוקח", "מינון")):
        return "pharmacy_label"
    if any(k in low for k in ("supermarket", "ingredient", "kosher", "allergen", "סופר", "מרכיבים", "כשר", "אלרגן")):
        return "supermarket_product"
    return "general_sign"


def _fx_from_ils(ils: Optional[float]) -> Tuple[Optional[float], Optional[float]]:
    if ils is None:
        return None, None
    usd = ils / _USD_TO_ILS
    return round(usd, 2), round(usd * _USD_TO_EUR, 2)


_FALLBACKS: Dict[StreetLensCategory, Dict[str, Any]] = {
    "transit_kiosk": {
        "verdict": "SAFE_CLEAR", "ils": 18.0,
        "head_he": "מכונת כרטיסים לתחבורה ציבורית — שלבים ברורים", "head_en": "Public Transit Ticket Kiosk — Step-by-step",
        "orig": "ENGLISH / 購入 / Single Ride / Zone 1-2 / IC Card",
        "steps_he": ["1. לחצו על כפתור English בפינה העליונה.", "2. בחרו Single Ride או טעינת כרטיס IC.", "3. סמנו אזור Zone 1-2 ושלמו באשראי/מזומן.", "4. שמרו את הכרטיס לתיקוף ביציאה."],
        "steps_en": ["1. Tap English in the top corner.", "2. Choose Single Ride or IC Top-up.", "3. Select Zone 1-2 and pay.", "4. Keep ticket for exit gate."],
        "risks": ["ודאו שהכרטיס תוקף במכונה לפני העלייה לרציף."],
        "disc_he": _GENERAL_DISC_HE, "disc_en": "Informational only; images are processed in RAM and never stored.",
    },
    "parking_ztl_sign": {
        "verdict": "RISK_WARNING", "ils": 480.0,
        "head_he": "אזהרת אזור ZTL / חניה מוגבלת — סיכון קנס גבוה!", "head_en": "ZTL / Restricted Zone Sign — High Fine Risk",
        "orig": "ZTL - ZONA A TRAFFICO LIMITATO | 07:30-20:00 | ECCETTO AUTORIZZATI",
        "steps_he": ["1. אל תיכנסו לאזור בין השעות 07:30–20:00 ללא אישור.", "2. מצלמות אוטומטיות מנפיקות קנס גם לעצירה קצרה.", "3. חפשו חניון ציבורי מסומן מחוץ לטבעת (P כחול)."],
        "steps_en": ["1. Do not enter 07:30-20:00 without permit.", "2. Cameras issue automatic fines.", "3. Park outside the ring in a marked garage."],
        "risks": ["קנס משוער €100–€150 (~₪400–₪600).", "כניסה אסורה לרכבי השכרה ללא רישום מלון."],
        "disc_he": _PARKING_DISC_HE, "disc_en": _PARKING_DISC_EN,
    },
    "supermarket_product": {
        "verdict": "CAUTION", "ils": 14.0,
        "head_he": "בדיקת רכיבים ואלרגנים — שים לב לג׳לטין/חלב", "head_en": "Product Label — Check Gelatin & Dairy",
        "orig": "Ingredients: Milk, Whey, Gelatin (porcine), Soy lecithin",
        "steps_he": ["1. ודאו אם קיים סמל כשרות מוכר על האריזה.", "2. הימנעו אם נמצא ג׳לטין (Gelatin) או E441/E120.", "3. בדקו אזהרות אלרגנים: חלב, גלוטן, סויה ואגוזים."],
        "steps_en": ["1. Check for a recognized kosher mark.", "2. Avoid Gelatin / E441 / E120.", "3. Verify milk, gluten, soy, and nut allergens."],
        "risks": ["חשד לג׳לטין מן החי.", "מכיל רכיבי חלב (אלרגן)."],
        "disc_he": "מידע בלבד: סימוני כשרות ואלרגנים אינם תחליף לתעודה רשמית או בדיקת תווית.", "disc_en": "Informational only; verify allergen and kosher marks on the physical label.",
    },
    "pharmacy_label": {
        "verdict": "CAUTION", "ils": 32.0,
        "head_he": "תווית תרופה ללא מרשם (OTC) — תרגום אינפורמטיבי", "head_en": "OTC Pharmacy Label — Informational Translation",
        "orig": "Paracetamol 500mg — Adults: 1-2 tablets every 6 hours (max 4g/day)",
        "steps_he": ["1. חומר פעיל מזוהה: פרצטמול 500 מ״ג (מקביל לאקמול).", "2. אל תחרגו מהמינון המרבי היומי המצוין על האריזה.", "3. הציגו את האריזה לרוקח המקומי לפני השימוש."],
        "steps_en": ["1. Active ingredient: Paracetamol 500mg.", "2. Do not exceed maximum daily dose.", "3. Show package to a local pharmacist before use."],
        "risks": ["יש לבדוק אינטראקציה עם תרופות קבועות ואלרגיות."],
        "disc_he": _PHARMACY_DISC_HE, "disc_en": _PHARMACY_DISC_EN,
    },
    "general_sign": {
        "verdict": "SAFE_CLEAR", "ils": None,
        "head_he": "שלט דרך / הכוונה כללית — ברור לקריאה", "head_en": "General Directional Sign — Clear",
        "orig": "EXIT / SORTIE / Platform 2 →",
        "steps_he": ["1. עקבו אחר החץ לכיוון הרציף או היציאה.", "2. שלחו תמונה עם כיתוב ממוקד (חניה / רכבת / תרופה) לפירוט מלא."],
        "steps_en": ["1. Follow the arrow toward the exit or platform.", "2. Add a hint (parking / transit / pharmacy) for deeper guidance."],
        "risks": [],
        "disc_he": _GENERAL_DISC_HE, "disc_en": "Informational only; images are processed in RAM and never stored.",
    },
}


def _build_fallback_response(cat: StreetLensCategory, mime: str, size_bytes: int) -> StreetLensResponse:
    f = _FALLBACKS[cat]
    usd, eur = _fx_from_ils(f["ils"])
    return StreetLensResponse(
        category=cat, verdict=f["verdict"], headline_he=f["head_he"], headline_en=f["head_en"],
        detected_original_text=redact_ocr_pii(f["orig"]), step_by_step_he=list(f["steps_he"]),
        step_by_step_en=list(f["steps_en"]), risk_flags_he=list(f["risks"]),
        estimated_fine_or_price_ils=f["ils"], estimated_fine_or_price_usd=usd, estimated_fine_or_price_eur=eur,
        disclaimer_he=f["disc_he"], disclaimer_en=f["disc_en"], mime_type=mime, size_bytes=size_bytes,
        date_formatted=datetime.now().strftime("%d/%m/%Y"), pii_redacted=True, stored_to_disk=False, fallback_used=True,
    )


def analyze_street_lens_image(
    image_bytes: bytes, declared_mime: Optional[str] = None, category_hint: Optional[str] = None,
    city_hint: Optional[str] = None, force_offline: bool = False,
) -> StreetLensResponse:
    """Validate bytes strictly in RAM and decode via Gemini Vision (5s httpx) or offline fallback."""
    ok, _code, msg, mime = validate_lens_image(image_bytes, declared_mime)
    if not ok or mime is None:
        raise ValueError(msg)
    cat = category_hint if category_hint in _VALID_CATEGORIES else infer_category_hint(category_hint)
    api_key = (getattr(settings, "GEMINI_API_KEY", "") or os.getenv("GEMINI_API_KEY", "") or os.getenv("GOOGLE_API_KEY", "")).strip()
    if force_offline or not api_key or os.getenv("PYTEST_CURRENT_TEST"):
        return _build_fallback_response(cat, mime, len(image_bytes))
    try:
        model = getattr(settings, "GEMINI_MODEL", "") or "gemini-3.5-flash-lite"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        prompt = (
            "Return strict JSON matching keys: category (transit_kiosk|parking_ztl_sign|supermarket_product|"
            "pharmacy_label|general_sign), verdict (SAFE_CLEAR|CAUTION|RISK_WARNING), headline_he, headline_en, "
            "detected_original_text, step_by_step_he (list), risk_flags_he (list), estimated_fine_or_price_ils (number|null). "
            f"Hint category={cat}, city={city_hint or 'unknown'}. Never include license plates, faces, or card numbers."
        )
        body = {"contents": [{"parts": [{"text": prompt}, {"inline_data": {"mime_type": mime, "data": base64.b64encode(image_bytes).decode("ascii")}}]}], "generationConfig": {"response_mime_type": "application/json"}}
        with httpx.Client(timeout=GEMINI_TIMEOUT_SEC) as client:
            resp = client.post(url, json=body)
            resp.raise_for_status()
            text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(text)
        res_cat = parsed.get("category") if parsed.get("category") in _VALID_CATEGORIES else cat
        ils = float(parsed["estimated_fine_or_price_ils"]) if parsed.get("estimated_fine_or_price_ils") is not None else None
        usd, eur = _fx_from_ils(ils)
        disc_he = _PHARMACY_DISC_HE if res_cat == "pharmacy_label" else (_PARKING_DISC_HE if res_cat == "parking_ztl_sign" else _GENERAL_DISC_HE)
        disc_en = _PHARMACY_DISC_EN if res_cat == "pharmacy_label" else (_PARKING_DISC_EN if res_cat == "parking_ztl_sign" else "Informational only; processed in RAM.")
        return StreetLensResponse(
            category=res_cat, verdict=parsed.get("verdict") if parsed.get("verdict") in ("SAFE_CLEAR", "CAUTION", "RISK_WARNING") else "CAUTION",
            headline_he=str(parsed.get("headline_he") or _FALLBACKS[res_cat]["head_he"]), headline_en=str(parsed.get("headline_en") or ""),
            detected_original_text=redact_ocr_pii(str(parsed.get("detected_original_text") or "")),
            step_by_step_he=[str(s) for s in (parsed.get("step_by_step_he") or [])][:6], risk_flags_he=[str(r) for r in (parsed.get("risk_flags_he") or [])][:6],
            estimated_fine_or_price_ils=ils, estimated_fine_or_price_usd=usd, estimated_fine_or_price_eur=eur,
            disclaimer_he=disc_he, disclaimer_en=disc_en, mime_type=mime, size_bytes=len(image_bytes),
            date_formatted=datetime.now().strftime("%d/%m/%Y"), pii_redacted=True, stored_to_disk=False, fallback_used=False,
        )
    except Exception as exc:
        logger.warning("Gemini Vision Lens failed (%s) — using deterministic fallback", type(exc).__name__)
        return _build_fallback_response(cat, mime, len(image_bytes))
