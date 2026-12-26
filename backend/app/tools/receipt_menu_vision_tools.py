"""Agent #36 — Multimodal Receipt & Menu Vision Scanner (in-memory only)."""
import json
import logging
import os
import re
from typing import Any, Dict, Optional, Tuple

from app.core.config import settings

logger = logging.getLogger("receipt_menu_vision_tools")

MAX_IMAGE_BYTES = 8 * 1024 * 1024
_ALLOWED_MIMES = frozenset({"image/jpeg", "image/png", "image/webp"})
_USD_RATES: Dict[str, float] = {
    "USD": 1.0, "ILS": 3.70, "EUR": 0.92, "GBP": 0.79,
    "JPY": 150.0, "THB": 35.0, "CHF": 0.88, "CAD": 1.36, "AUD": 1.52,
}
_KOSHER_FLAGS = frozenset({"kosher_friendly", "dairy_meat_mix", "non_kosher_ingredient", "verify_locally"})
_DISCLAIMER_HE = "מידע בלבד: סימוני כשרות ואלרגנים אינם מהווים תעודת כשרות רשמית; יש לאמת מול המסעדה."
_DISCLAIMER_EN = "Informational only: kosher and allergen flags are not official certification; verify with the venue."


def _normalize_mime(raw: Optional[str]) -> Optional[str]:
    if not raw: return None
    clean = raw.split(";", 1)[0].strip().lower()
    return "image/jpeg" if clean == "image/jpg" else clean


def detect_image_mime(data: bytes) -> Optional[str]:
    """Identify JPEG, PNG, or WebP strictly from magic bytes."""
    if data.startswith(b"\xff\xd8\xff"): return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"): return "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP": return "image/webp"
    return None


def validate_image_payload(data: bytes, declared_mime: Optional[str] = None) -> Tuple[bool, str, Optional[str]]:
    """Validate in-memory image bytes (<= 8 MB) and MIME magic bytes."""
    if not data: return False, "הקובץ שהועלה ריק / Uploaded image payload is empty.", None
    if len(data) > MAX_IMAGE_BYTES: return False, "גודל התמונה חורג מהמגבלה של 8 MB / Image exceeds the 8 MB limit.", None
    detected = detect_image_mime(data)
    if detected is None: return False, "פורמט תמונה לא נתמך (נדרש JPEG, PNG או WebP) / Unsupported image format.", None
    norm = _normalize_mime(declared_mime)
    if norm and (norm not in _ALLOWED_MIMES or norm != detected):
        return False, f"אי-התאמה בסוג הקובץ ({norm} לעומת {detected}) / Declared MIME does not match image magic bytes.", None
    return True, "ok", detected


_CUR_MAP = {"₪": "ILS", "NIS": "ILS", "שח": "ILS", "ש\"ח": "ILS", "$": "USD", "US$": "USD", "€": "EUR", "£": "GBP", "¥": "JPY", "円": "JPY", "฿": "THB"}
def _normalize_currency(raw: Optional[str]) -> str:
    clean = (raw or "USD").strip().upper().replace(" ", "")
    return _CUR_MAP.get(clean, clean if clean in _USD_RATES else "USD")
def convert_currency_amounts(amount: float, from_currency: str) -> Dict[str, float]:
    """Convert an amount in any supported currency into ILS, USD, and EUR."""
    usd = max(0.0, float(amount)) / _USD_RATES.get(_normalize_currency(from_currency), 1.0)
    return {"ils": round(usd * _USD_RATES["ILS"], 2), "usd": round(usd, 2), "eur": round(usd * _USD_RATES["EUR"], 2)}


def _fallback_notice(reason: str, is_he: bool, mode: str) -> str:
    raw_err = reason.split(":", 1)[1] if reason.startswith("api_error:") else ""
    if reason == "missing_key":
        return "מצב הדגמה דטרמיניסטי: לא הוגדר GEMINI_API_KEY (או GOOGLE_API_KEY) בשרת." if is_he else "Deterministic fallback: GEMINI_API_KEY / GOOGLE_API_KEY is not set."
    if raw_err:
        return f"מצב הדגמה דטרמיניסטי: חיבור Gemini Vision נכשל ({raw_err})." if is_he else f"Deterministic fallback: Gemini Vision call failed ({raw_err})."
    return f"מצב הדגמה דטרמיניסטי: נתוני {'קבלה' if mode == 'receipt' else 'תפריט'} מדומים הוחזרו." if is_he else f"Deterministic fallback: sample {mode} returned."


def _fallback_menu(target_currency: str, language: str, reason: str = "missing_key") -> Dict[str, Any]:
    is_he = language == "he"
    dishes_raw = [
        ("豚骨ラーメン", "ראמן טונקוטסו (חזיר)" if is_he else "Tonkotsu Pork Ramen",
         "מרק עצמות חזיר עם אטריות" if is_he else "Pork bone broth with noodles",
         1280.0, ["gluten", "egg", "pork"], "non_kosher_ingredient", "מכיל בשר חזיר" if is_he else "Contains pork"),
        ("海老天ぷらうどん", "אודון טמפורת שרימפס" if is_he else "Ebi Tempura Udon",
         "אטריות אודון עם שרימפס" if is_he else "Udon noodles with shrimp tempura",
         1450.0, ["shellfish", "gluten"], "non_kosher_ingredient", "מכיל פירות ים / שרימפס" if is_he else "Contains shellfish"),
        ("野菜味噌ラーメン", "ראמן מיסו ירקות" if is_he else "Yasai Miso Ramen",
         "ציר ירקות ומיסו עם טופו" if is_he else "Vegetable miso broth with tofu",
         1100.0, ["soy", "gluten"], "verify_locally", "יש לוודא מקור הציר והכלים" if is_he else "Verify broth and cookware"),
    ]
    dishes = [
        {"original_name": o, "translated_name": t, "description": d, "original_price": p,
         "original_currency": "JPY", "converted_prices": convert_currency_amounts(p, "JPY"),
         "allergens": a, "kosher_flag": f, "warning_note": n}
        for o, t, d, p, a, f, n in dishes_raw
    ]
    return {
        "mode": "menu", "target_currency": target_currency, "language": language, "fallback_used": True,
        "stage": "[STAGE: RECEIPT_MENU_VISION]", "disclaimer": _DISCLAIMER_HE if is_he else _DISCLAIMER_EN,
        "notice": _fallback_notice(reason, is_he, "menu"), "original_currency": "JPY", "dishes": dishes,
    }


def _fallback_receipt(target_currency: str, language: str, reason: str = "missing_key") -> Dict[str, Any]:
    is_he = language == "he"
    raw_items = [("Tonkotsu Ramen", 2.0, 1280.0), ("Yasai Miso Ramen", 1.0, 1100.0), ("Green Tea", 3.0, 320.0)]
    items = [
        {"description": d, "quantity": q, "unit_price": u, "line_total": round(q * u, 2),
         "converted_prices": convert_currency_amounts(q * u, "JPY")}
        for d, q, u in raw_items
    ]
    subtotal = sum(i["line_total"] for i in items)
    tax, tip = round(subtotal * 0.10, 2), 0.0
    total = round(subtotal + tax + tip, 2)
    return {
        "mode": "receipt", "target_currency": target_currency, "language": language, "fallback_used": True,
        "stage": "[STAGE: RECEIPT_MENU_VISION]", "disclaimer": _DISCLAIMER_HE if is_he else _DISCLAIMER_EN,
        "notice": _fallback_notice(reason, is_he, "receipt"), "original_currency": "JPY", "merchant_name": "Ichiran Shibuya Tokyo",
        "receipt_date": "15/10/2026", "items": items, "subtotal": subtotal, "tax": tax, "tip": tip,
        "total": total, "converted_total": convert_currency_amounts(total, "JPY"),
    }


def _parse_gemini_payload(parsed: Dict[str, Any], mode: str, target_currency: str, language: str) -> Dict[str, Any]:
    orig_cur = _normalize_currency(str(parsed.get("original_currency") or "USD"))
    base = {
        "mode": mode, "target_currency": target_currency, "language": language, "fallback_used": False,
        "stage": "[STAGE: RECEIPT_MENU_VISION]", "disclaimer": _DISCLAIMER_HE if language == "he" else _DISCLAIMER_EN,
        "notice": "Gemini Vision analysis completed in memory.", "original_currency": orig_cur,
    }
    if mode == "menu":
        dishes = [{
            "original_name": str(d.get("original_name") or "Dish"),
            "translated_name": str(d.get("translated_name") or d.get("original_name") or "Dish"),
            "description": str(d.get("description") or ""), "original_price": float(d.get("original_price") or 0.0),
            "original_currency": orig_cur, "converted_prices": convert_currency_amounts(float(d.get("original_price") or 0.0), orig_cur),
            "allergens": [str(a) for a in (d.get("allergens") or [])],
            "kosher_flag": d.get("kosher_flag") if d.get("kosher_flag") in _KOSHER_FLAGS else "verify_locally",
            "warning_note": d.get("warning_note"),
        } for d in parsed.get("dishes") or []]
        return {**base, "dishes": dishes}
    items = [{
        "description": str(it.get("description") or "Item"), "quantity": float(it.get("quantity") or 1.0),
        "unit_price": float(it.get("unit_price") or it.get("line_total") or 0.0),
        "line_total": float(it.get("line_total") or 0.0),
        "converted_prices": convert_currency_amounts(float(it.get("line_total") or 0.0), orig_cur),
    } for it in parsed.get("items") or []]
    total = float(parsed.get("total") or sum(i["line_total"] for i in items))
    return {
        **base, "merchant_name": parsed.get("merchant_name"), "receipt_date": parsed.get("receipt_date"),
        "items": items, "subtotal": parsed.get("subtotal"), "tax": parsed.get("tax"),
        "tip": parsed.get("tip"), "total": total, "converted_total": convert_currency_amounts(total, orig_cur),
    }


def _safe_err(exc: Exception) -> str:
    code, status = getattr(exc, "code", None) or getattr(exc, "status_code", None), getattr(exc, "status", None)
    raw = re.sub(r"(AIza[\w-]+|key=[^&\s]+)", "[REDACTED]", str(getattr(exc, "message", None) or exc))
    tag = " ".join(str(x) for x in (type(exc).__name__, code, status) if x)
    return f"{tag}: {raw[:120]}" if raw else tag


def _call_gemini_vision(
    image_bytes: bytes, mime: str, mode: str, target_currency: str, language: str
) -> Tuple[Optional[Dict[str, Any]], str]:
    api_key = (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or settings.GEMINI_API_KEY or "").strip()
    if not api_key: return None, "missing_key"
    fields = (
        "original_currency, dishes[{original_name,translated_name,description,original_price,allergens,"
        "kosher_flag(kosher_friendly|dairy_meat_mix|non_kosher_ingredient|verify_locally),warning_note}]"
        if mode == "menu" else
        "original_currency, merchant_name, receipt_date(DD/MM/YYYY), items[{description,quantity,unit_price,line_total}], subtotal, tax, tip, total"
    )
    prompt = f"Extract this {mode} image as strict JSON. Language={language}. original_currency MUST be ISO 4217 (e.g. ILS,USD,EUR,JPY). Keys: {fields}."
    models = list(dict.fromkeys(["gemini-3.5-flash-lite", settings.GEMINI_MODEL, settings.GEMINI_REASONING_MODEL, "gemini-2.5-flash", "gemini-2.0-flash"]))
    last_err = "empty_response"
    try:
        from google import genai
        from google.genai import types
        client, img_part = genai.Client(api_key=api_key), types.Part.from_bytes(data=image_bytes, mime_type=mime)
        cfg = types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2)
        for model in models:
            for use_cfg in (True, False):
                try:
                    kw = {"config": cfg} if use_cfg else {}
                    resp = client.models.generate_content(model=model, contents=[prompt, img_part], **kw)
                    match = re.search(r"\{.*\}", (resp.text or "").strip(), re.S)
                    parsed = json.loads(match.group(0)) if match else None
                    if isinstance(parsed, dict): return _parse_gemini_payload(parsed, mode, target_currency, language), ""
                except Exception as exc:
                    last_err = _safe_err(exc)
                    logger.warning("Gemini Vision model %s (cfg=%s) failed: %s", model, use_cfg, last_err)
    except Exception as exc:
        last_err = _safe_err(exc)
        logger.warning("Gemini Vision init failed: %s", last_err)
    return None, f"api_error:{last_err}"


def scan_menu_or_receipt(
    image_bytes: bytes, mode: str = "menu", target_currency: str = "ILS",
    language: str = "he", mime_type: Optional[str] = None,
) -> Dict[str, Any]:
    """Analyze a menu or receipt image strictly in memory with deterministic fallback."""
    ok, reason, detected_mime = validate_image_payload(image_bytes, mime_type)
    if not ok: raise ValueError(reason)
    norm_mode = "receipt" if mode == "receipt" else "menu"
    norm_cur = target_currency if target_currency in ("ILS", "USD", "EUR") else "ILS"
    norm_lang = "en" if language == "en" else "he"
    live, err = _call_gemini_vision(image_bytes, detected_mime or "image/jpeg", norm_mode, norm_cur, norm_lang)
    if live is not None: return live
    return _fallback_receipt(norm_cur, norm_lang, err) if norm_mode == "receipt" else _fallback_menu(norm_cur, norm_lang, err)
