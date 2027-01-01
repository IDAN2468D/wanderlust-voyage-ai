"""In-memory booking fine-print, hidden-fee & T-48h cancellation engine (Agent #53)."""

from __future__ import annotations

import io
import json
import os
import re
from datetime import datetime, timedelta
from typing import Any, Optional

from app.api.fine_print_schemas import (
    DISCLAIMER_HE, FeeSeverity, FinePrintAuditRequest, FinePrintAuditResponse, HiddenFeeItem, PaidAtLocation,
)
from app.tools.duty_free_vat_tools import convert_currency, fetch_fx_rates_sync

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_CARD_RE = re.compile(r"\b(?:\d[ -]?){12,18}\d\b")
_PASSPORT_RE = re.compile(r"(?i)(?:passport|דרכון|ת\.?ז\.?|national\s*id)[:\s#-]*[A-Z0-9-]{5,12}")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+|00)?\d[\d\s\-()]{7,14}\d(?!\d)")
_CUR_NORM = {"€": "EUR", "EUR": "EUR", "$": "USD", "USD": "USD", "₪": "ILS", "ILS": "ILS", "NIS": "ILS"}
_AMT_PAT = r"(?:(EUR|USD|ILS|NIS|€|\$|₪)\s*([\d,]+(?:\.\d{1,2})?)|([\d,]+(?:\.\d{1,2})?)\s*(EUR|USD|ILS|NIS|€|\$|₪))"
_NON_REF_RE = re.compile(r"(?i)(non[- ]?refundable|no\s+refund|cannot\s+be\s+cancel+ed|ללא\s+החזר|לא\s+ניתן\s+לביטול)")
_CANCEL_DT_RE = re.compile(
    r"(?i)(?:free\s+cancellation(?:\s+until|\s+before|\s+by)?|cancel(?:lation)?\s+(?:free|without\s+(?:charge|penalty))\s+(?:until|before|by)|ביטול\s+חינם\s+עד)"
    r"[^\d]{0,20}(\d{2}/\d{2}/\d{4}|\d{4}-\d{2}-\d{2}|\d{2}\.\d{2}\.\d{4})(?:[\sT,]+(\d{2}:\d{2}))?"
)
_FEE_RULES: list[tuple[str, str, PaidAtLocation, bool]] = [
    (r"(?:city|tourist|municipal|local)\s*tax|tassa\s+di\s+soggiorno|taxe\s+de\s+s[eé]jour|מס\s+(?:עירוני|תיירות)", "מס עירוני/תיירותי (תשלום בקבלה)", "property_desk", True),
    (r"(?:resort|destination|cleaning|facility)\s*fee|דמי\s+(?:נופש|ניקיון|שירות)", "דמי נופש/ניקיון/מתקנים", "property_desk", False),
    (r"(?:parking|valet)\s*(?:fee|cost)?|חניה", "עלות חניה במקום", "property_desk", False),
    (r"(?:security\s+)?deposit|pre[- ]?auth(?:orization)?|damage\s+deposit|פיקדון|ערבות\s+אשראי", "פיקדון/מסגרת אשראי (חסום זמנית)", "card_hold", False),
    (r"(?:excess|deductible)|השתתפות\s+עצמית", "השתתפות עצמית (רכב שכור)", "rental_counter", False),
]
_PENALTY_RE = re.compile(r"(?i)(penalty\s+of\s+[^\n.]{3,60}|charged\s+(?:100%|one\s+night|first\s+night)|קנס\s+ביטול[^\n.]{0,50})")
_ZTL_RE = re.compile(r"(?i)\b(ztl|low\s+emission\s+zone|cross[- ]?border\s+(?:restricted|prohibited|fee)|מעבר\s+גבול|אזור\s+מוגבל)\b")
_FUEL_PREPAID_RE = re.compile(r"(?i)(prepaid\s+fuel|full[- ]?to[- ]?empty|דלק\s+מראש)")
_FUEL_F2F_RE = re.compile(r"(?i)(full[- ]?to[- ]?full|מלא\s+למלא)")
_PER_PERSON_RE = re.compile(r"(?i)(per\s+(?:person|guest|adult)|p\.?p\.?|לאדם|לאורח)")
_PER_NIGHT_RE = re.compile(r"(?i)(per\s+(?:night|day)|/\s*(?:night|day)|ללילה|ליום)")


def scrub_pii(text: str) -> str:
    """Scrub 13-19 digit card numbers, passport IDs, emails, and phones strictly in RAM."""
    if not text:
        return ""
    cleaned = _CTRL_RE.sub("", str(text))
    cleaned = _EMAIL_RE.sub("[EMAIL_REDACTED]", cleaned)
    cleaned = _PASSPORT_RE.sub("[PASSPORT_REDACTED]", cleaned)
    cleaned = _CARD_RE.sub("[CARD_REDACTED]", cleaned)
    # Preserve DD/MM/YYYY or YYYY-MM-DD dates while redacting phone numbers.
    def _mask_phone(match: re.Match[str]) -> str:
        tok = match.group(0)
        digits = re.sub(r"\D", "", tok)
        if len(digits) < 8 or re.search(r"\d{2}[/.]\d{2}[/.]\d{4}", tok):
            return tok
        return "[PHONE_REDACTED]"
    return _PHONE_RE.sub(_mask_phone, cleaned)


def validate_upload_bytes(data: bytes, filename: str = "", declared_mime: Optional[str] = None) -> tuple[bool, int, str, str]:
    """Validate RAM upload size (<=5MB) and magic bytes (PDF/JPEG/PNG/WEBP/UTF-8 text)."""
    if not data: return False, 400, "הקובץ ריק / Empty upload.", ""
    if len(data) > MAX_UPLOAD_BYTES: return False, 413, "הקובץ חורג ממגבלת 5MB.", ""
    if data.startswith(b"%PDF-"): return True, 200, "", "application/pdf"
    if data.startswith(b"\xff\xd8\xff"): return True, 200, "", "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"): return True, 200, "", "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP": return True, 200, "", "image/webp"
    if b"\x00" in data[:512]: return False, 415, "סוג קובץ לא נתמך (נתמכים PDF, תמונות או טקסט).", ""
    return True, 200, "", (declared_mime or "text/plain")


def extract_text_from_upload_bytes(data: bytes, mime_type: str) -> str:
    """Extract PII-scrubbed text from RAM bytes without touching disk."""
    if mime_type == "application/pdf":
        try:
            from pypdf import PdfReader
            text = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(data)).pages).strip()
            if text:
                return scrub_pii(text)[:15000]
        except Exception:
            pass
    raw = data.decode("utf-8", errors="ignore").strip() or data.decode("latin-1", errors="ignore").strip()
    return scrub_pii(raw)[:15000]


def _parse_deadline_and_t48(text: str) -> tuple[Optional[str], Optional[str], bool]:
    """Parse free-cancellation cutoff and subtract 48 hours for reminder_t48_date."""
    match = _CANCEL_DT_RE.search(text)
    if match:
        raw_d, raw_t = match.group(1), match.group(2) or "23:59"
        fmt = "%Y-%m-%d" if "-" in raw_d else ("%d.%m.%Y" if "." in raw_d else "%d/%m/%Y")
        try:
            dt = datetime.strptime(f"{raw_d} {raw_t}", f"{fmt} %H:%M")
            return dt.strftime("%d/%m/%Y %H:%M"), (dt - timedelta(hours=48)).strftime("%d/%m/%Y %H:%M"), False
        except ValueError:
            pass
    return None, None, bool(_NON_REF_RE.search(text))


def _severity(amount_ils: float, paid_at: PaidAtLocation) -> FeeSeverity:
    if paid_at == "card_hold":
        return "HIGH" if amount_ils >= 800 else "MEDIUM"
    if amount_ils >= 250:
        return "HIGH"
    return "MEDIUM" if amount_ils >= 80 else "LOW"


def _extract_fees(text: str, req: FinePrintAuditRequest, rates: dict[str, float]) -> tuple[list[HiddenFeeItem], list[str]]:
    fees: list[HiddenFeeItem] = []
    traps: list[str] = []
    segments = [s.strip() for s in re.split(r"[\n;.]+", text) if s.strip()]
    for pattern, label_he, paid_at, check_pp in _FEE_RULES:
        rx = re.compile(rf"(?i)(?:{pattern})[^\n;.]{{0,45}}{_AMT_PAT}|{_AMT_PAT}[^\n;.]{{0,25}}(?:{pattern})")
        for seg in segments:
            m = rx.search(seg)
            if not m:
                continue
            cur_tok = m.group(1) or m.group(4) or m.group(5) or m.group(8) or req.currency
            amt_tok = m.group(2) or m.group(3) or m.group(6) or m.group(7) or "0"
            try:
                base_amt = float(amt_tok.replace(",", ""))
            except ValueError:
                continue
            if base_amt <= 0:
                continue
            mult = 1
            if _PER_NIGHT_RE.search(seg) and paid_at != "card_hold":
                mult *= req.nights_or_days
            if check_pp and _PER_PERSON_RE.search(seg):
                mult *= req.travelers
            total_local = round(base_amt * mult, 2)
            cur = _CUR_NORM.get(cur_tok.upper(), req.currency)
            ils_amt = round(convert_currency(total_local, cur, "ILS", rates), 2)
            sev = _severity(ils_amt, paid_at)
            fees.append(HiddenFeeItem(label_he=label_he, amount_local=total_local, currency=cur, amount_ils=ils_amt, paid_at=paid_at, severity=sev))
            if paid_at == "card_hold":
                traps.append(f"נדרשת חסימת פיקדון באשראי ({total_local:g} {cur} ≈ ₪{ils_amt:,.0f}) — ודאו מסגרת פנויה.")
            break
    if (pen := _PENALTY_RE.search(text)):
        traps.append(f"קנס לאחר מועד הביטול: {scrub_pii(pen.group(1).strip())}")
    if _FUEL_PREPAID_RE.search(text):
        traps.append("מדיניות דלק Prepaid / Full-to-Empty — עלולה לכלול תוספת מחיר גבוהה.")
    elif _FUEL_F2F_RE.search(text):
        traps.append("מדיניות דלק Full-to-Full — יש להחזיר רכב עם מיכל מלא ולשמור קבלה.")
    if _ZTL_RE.search(text):
        traps.append("זוהתה הגבלת אזור ZTL / מעבר גבול — בדקו אישורים מראש למניעת קנסות.")
    return fees, traps


def _compute_risk_score(fees: list[HiddenFeeItem], is_non_ref: bool, traps: list[str]) -> int:
    score = 35 if is_non_ref else 0
    desk_ils = sum(f.amount_ils for f in fees if f.paid_at in ("property_desk", "rental_counter"))
    if desk_ils > 0:
        score += 15 + (10 if desk_ils >= 150 else 0) + (10 if desk_ils >= 400 else 0)
    if any(f.paid_at == "card_hold" for f in fees):
        score += 20
    score += min(25, sum(10 for t in traps if "ZTL" in t or "Prepaid" in t or "קנס" in t))
    return max(0, min(100, int(score)))


def audit_booking_fine_print(req: FinePrintAuditRequest, allow_live_ai: bool = True) -> FinePrintAuditResponse:
    """Audit booking terms strictly in RAM with PII scrubbing and offline deterministic fallback."""
    safe_text = scrub_pii(req.raw_text)
    rates, _fx_fb = fetch_fx_rates_sync(allow_live=allow_live_ai and not os.getenv("PYTEST_CURRENT_TEST"))
    deadline, t48, is_non_ref = _parse_deadline_and_t48(safe_text)
    fees, traps = _extract_fees(safe_text, req, rates)
    if is_non_ref:
        traps.insert(0, "הזמנה ללא החזר (Non-Refundable) — ביטול יחויב במלוא הסכום.")
    total_ils = round(sum(f.amount_ils for f in fees if f.paid_at != "prepaid"), 2)
    fallback_used = True
    if allow_live_ai and os.getenv("GEMINI_API_KEY") and not os.getenv("PYTEST_CURRENT_TEST"):
        fallback_used = True  # Deterministic engine stays authoritative until structured Gemini adapter is enabled.
    return FinePrintAuditResponse(
        booking_type=req.booking_type, risk_score=_compute_risk_score(fees, is_non_ref, traps),
        free_cancellation_deadline=deadline, reminder_t48_date=t48, is_non_refundable=is_non_ref,
        hidden_fees=fees, total_hidden_fees_ils=total_ils, traps_he=traps[:8],
        disclaimer_he=DISCLAIMER_HE, fallback_used=fallback_used,
    )


def summarize_fine_print_sse(resp: FinePrintAuditResponse) -> dict[str, Any]:
    """Emit [STAGE: FINE_PRINT_GUARDIAN] telemetry payload."""
    return {"stage": "FINE_PRINT_GUARDIAN", "risk_score": resp.risk_score, "total_hidden_fees_ils": resp.total_hidden_fees_ils}


def format_audit_json(resp: FinePrintAuditResponse) -> str:
    """Serialize response safely for MCP tool output."""
    return json.dumps(resp.model_dump(), ensure_ascii=False)
