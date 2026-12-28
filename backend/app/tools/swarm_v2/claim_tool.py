"""Agent #43 — Flight Delay & Crisis Compensation (/claim).

Deterministic rule engine for Israeli Aviation Services Law (חוק טיבי) and
EU Regulation 261/2004, strict 5MB magic-byte media guard, and bilingual
HITL-gated demand letter templates (never auto-sends).
"""
import hashlib
import html
import re
from typing import Any, Optional

from .schemas import ClaimRequest, ClaimResponse, StatutoryCompensation, sanitize_text

MAX_MEDIA_BYTES = 5 * 1024 * 1024
EUR_TO_ILS_EST = 4.0
DISCLAIMER_HE = "הערכה סטטוטורית בלבד ואינה מהווה ייעוץ משפטי רשמי."
DISCLAIMER_EN = "Statutory estimate only and NOT formal legal advice."
LEGAL_DISCLAIMER = f"{DISCLAIMER_HE} | {DISCLAIMER_EN}"

_FLIGHT_RE = re.compile(r"\b([A-Za-z]{2,3})\s?(\d{1,4})\b")
_HOURS_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:h|hr|hrs|hours?|ש|שעות)?\b", re.IGNORECASE)
_KM_RE = re.compile(r"(\d{1,5}(?:,\d{3})?)\s*(?:km|ק\"?מ)?\b", re.IGNORECASE)
_PNR_RE = re.compile(r"\b(?:PNR|ref|הזמנה)[:\s#]*[A-Z0-9]{6}\b", re.IGNORECASE)
_PASSPORT_RE = re.compile(r"\b(?:passport|דרכון)[:\s#]*[A-Z0-9]{6,9}\b", re.IGNORECASE)


def redact_claim_pii(text: str) -> str:
    """Redact passport numbers and 6-char PNRs before any logging or display."""
    cleaned = _PNR_RE.sub("[REDACTED_PNR]", sanitize_text(text, 2000))
    return _PASSPORT_RE.sub("[REDACTED_PASSPORT]", cleaned)


def validate_media_bytes(data: bytes, max_bytes: int = MAX_MEDIA_BYTES) -> tuple[bool, str]:
    """Validate uploaded image bytes via strict magic-byte check and size cap."""
    if not isinstance(data, (bytes, bytearray)) or len(data) == 0:
        return False, "empty_media"
    if len(data) > max_bytes:
        return False, "media_too_large"
    raw = bytes(data)
    if raw.startswith(b"\xff\xd8\xff"):
        return True, "image/jpeg"
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return True, "image/png"
    if len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return True, "image/webp"
    return False, "unsupported_media_type"


def parse_claim_command(text: str) -> dict[str, Any]:
    """Parse `/claim <flight_no> <delay_hours> [distance_km]` command text."""
    body = re.sub(r"^\s*/claim(?:@\w+)?\s*", "", sanitize_text(text, 240), flags=re.IGNORECASE)
    low = body.lower()
    cancelled = any(k in low for k in ("cancel", "ביטול", "בוטלה"))
    extraordinary = any(k in low for k in ("extraordinary", "weather", "כוח עליון", "מזג אוויר"))
    flight_no = "LY001"
    fm = _FLIGHT_RE.search(body)
    if fm:
        flight_no = f"{fm.group(1).upper()}{fm.group(2)}"
        body = (body[:fm.start()] + " " + body[fm.end():]).strip()
    nums = [t for t in re.split(r"[\s,|]+", body) if re.match(r"^\d", t)]
    delay_hours = float(hm.group(1)) if (nums and (hm := _HOURS_RE.match(nums[0]))) else 0.0
    distance_km = max(1.0, float(km.group(1).replace(",", ""))) if (len(nums) >= 2 and (km := _KM_RE.match(nums[1]))) else 3300.0
    return {
        "flight_no": flight_no,
        "delay_hours": min(168.0, max(0.0, delay_hours)),
        "distance_km": min(20000.0, max(1.0, distance_km)),
        "cancelled": cancelled,
        "extraordinary_circumstances": extraordinary,
    }


def _israel_tibi_tier(distance_km: float) -> int:
    return 1440 if distance_km <= 2000.0 else (2310 if distance_km <= 4500.0 else 3460)


def _eu261_tier(distance_km: float) -> int:
    return 250 if distance_km <= 1500.0 else (400 if distance_km <= 3500.0 else 600)


def _eval_israel_law(req: ClaimRequest) -> StatutoryCompensation:
    amount = _israel_tibi_tier(req.distance_km)
    if not req.israel_departure_or_arrival:
        return StatutoryCompensation(regime="ISRAEL_TIBI", eligible=False, amount=0, currency="ILS", reason="הטיסה אינה ממריאה מישראל או נוחתת בה.")
    if req.extraordinary_circumstances:
        return StatutoryCompensation(regime="ISRAEL_TIBI", eligible=False, amount=0, currency="ILS", reason="נסיבות מיוחדות (כוח עליון) פוטרות מפיצוי כספי; חובת סיוע (מזון/שתייה/לינה) נותרת בעינה.")
    if req.cancelled or req.delay_hours >= 8.0:
        return StatutoryCompensation(regime="ISRAEL_TIBI", eligible=True, amount=amount, currency="ILS", reason=f"זכאות משוערת לפיצוי חוק טיבי (עיכוב {req.delay_hours:.1f}ש / ביטול, {req.distance_km:.0f} ק\"מ).")
    if req.delay_hours >= 5.0:
        return StatutoryCompensation(regime="ISRAEL_TIBI", eligible=False, amount=0, currency="ILS", reason="עיכוב >= 5 שעות: זכאות לסיוע, השבת תמורה או כרטיס חלופי (פיצוי כספי קבוע מ-8ש).")
    if req.delay_hours >= 2.0:
        return StatutoryCompensation(regime="ISRAEL_TIBI", eligible=False, amount=0, currency="ILS", reason="עיכוב >= 2 שעות: זכאות למזון, שתייה ושירותי תקשורת בלבד.")
    return StatutoryCompensation(regime="ISRAEL_TIBI", eligible=False, amount=0, currency="ILS", reason="עיכוב מתחת ל-2 שעות אינו מקים זכאות לפי חוק טיבי.")


def _eval_eu261(req: ClaimRequest) -> StatutoryCompensation:
    amount = _eu261_tier(req.distance_km)
    if not req.eu_carrier_or_departure:
        return StatutoryCompensation(regime="EU261", eligible=False, amount=0, currency="EUR", reason="Flight neither departed EU nor operated by an EU carrier.")
    if req.extraordinary_circumstances:
        return StatutoryCompensation(regime="EU261", eligible=False, amount=0, currency="EUR", reason="Extraordinary circumstances exempt cash payout; Art. 9 duty of care still applies.")
    if req.cancelled or req.delay_hours >= 3.0:
        return StatutoryCompensation(regime="EU261", eligible=True, amount=amount, currency="EUR", reason=f"Eligible under EU261 (delay {req.delay_hours:.1f}h / cancelled, {req.distance_km:.0f} km). 50% reduction may apply if rerouted within thresholds.")
    return StatutoryCompensation(regime="EU261", eligible=False, amount=0, currency="EUR", reason="Arrival delay below 3 hours does not trigger EU261 cash compensation.")


def draft_claim_letter(
    claim: ClaimResponse | dict[str, Any],
    passenger_name: str = "[Passenger Name]",
    flight_date: str = "[DD/MM/YYYY]",
) -> dict[str, Any]:
    """Generate PII-safe bilingual Hebrew/English airline demand letter (never auto-sends)."""
    data = claim.model_dump() if hasattr(claim, "model_dump") else dict(claim)
    safe_name = sanitize_text(passenger_name, 120) or "[Passenger Name]"
    safe_date = sanitize_text(flight_date, 32) or "[DD/MM/YYYY]"
    flight_no = sanitize_text(str(data.get("flight_no", "")), 16).upper()
    il_amt = int((data.get("israel_law") or {}).get("amount", 0))
    eu_amt = int((data.get("eu261") or {}).get("amount", 0))
    body_he = (
        f"לכבוד מחלקת שירות הלקוחות,\n"
        f"אני, {safe_name}, דורש/ת פיצוי סטטוטורי בגין טיסה {flight_no} מתאריך {safe_date}.\n"
        f"לפי חוק שירותי תעופה (חוק טיבי): {il_amt:,} ₪ | לפי EU261: €{eu_amt:,}.\n"
        f"מספר הזמנה (PNR): [PNR] | דרכון: [Passport]\n\nהערה: {DISCLAIMER_HE}"
    )
    body_en = (
        f"Dear Customer Relations,\n"
        f"I, {safe_name}, formally request statutory compensation for flight {flight_no} on {safe_date}.\n"
        f"Estimated entitlement — Israeli Aviation Services Law: {il_amt:,} ILS | EU Reg. 261/2004: €{eu_amt:,}.\n"
        f"Booking Reference: [PNR] | Passport: [Passport]\n\nNote: {DISCLAIMER_EN}"
    )
    return {
        "claim_id": str(data.get("claim_id", "")),
        "subject_he": f"דרישת פיצוי סטטוטורי — טיסה {flight_no} ({safe_date})",
        "subject_en": f"Statutory Compensation Claim — Flight {flight_no} ({safe_date})",
        "body_he": body_he, "body_en": body_en, "disclaimer": LEGAL_DISCLAIMER,
        "hitl_required": True, "auto_sent": False,
    }


def evaluate_flight_claim(req: ClaimRequest | dict[str, Any]) -> ClaimResponse:
    """Evaluate flight delay/cancellation under both Israeli law and EU261."""
    parsed = req if isinstance(req, ClaimRequest) else ClaimRequest.model_validate(req)
    flight_no = parsed.flight_no.upper()
    digest = hashlib.sha256(
        f"{flight_no}|{parsed.delay_hours}|{parsed.distance_km}|{parsed.cancelled}|{parsed.extraordinary_circumstances}".encode("utf-8")
    ).hexdigest()[:10]
    claim_id = f"clm_{digest}"
    il_comp, eu_comp = _eval_israel_law(parsed), _eval_eu261(parsed)
    recommended: Optional[str] = None
    if il_comp.eligible and eu_comp.eligible:
        recommended = "EU261" if (eu_comp.amount * EUR_TO_ILS_EST) >= il_comp.amount else "ISRAEL_TIBI"
    elif il_comp.eligible:
        recommended = "ISRAEL_TIBI"
    elif eu_comp.eligible:
        recommended = "EU261"
    letter = draft_claim_letter(
        {"claim_id": claim_id, "flight_no": flight_no, "israel_law": il_comp.model_dump(), "eu261": eu_comp.model_dump()},
        passenger_name=parsed.passenger_name or "[Passenger Name]",
        flight_date=parsed.flight_date or "[DD/MM/YYYY]",
    )
    return ClaimResponse(
        claim_id=claim_id, flight_no=flight_no, delay_hours=parsed.delay_hours, distance_km=parsed.distance_km,
        israel_law=il_comp, eu261=eu_comp, recommended_regime=recommended,  # type: ignore[arg-type]
        demand_letter_he=letter["body_he"], demand_letter_en=letter["body_en"],
        disclaimer=LEGAL_DISCLAIMER, hitl_required=True,
    )


def format_claim_card_html(claim: ClaimResponse) -> tuple[str, dict[str, Any]]:
    """Build Telegram HTML summary card and HITL draft button (never auto-sends)."""
    cid = html.escape(claim.claim_id)
    text = (
        f"⚖️ <b>בדיקת פיצוי — טיסה {html.escape(claim.flight_no)}</b>\n"
        f"• עיכוב: {claim.delay_hours:.1f}ש | מרחק: {claim.distance_km:,.0f} ק\"מ\n"
        f"• <b>חוק טיבי (ישראל):</b> {claim.israel_law.amount:,} ₪ — {html.escape(claim.israel_law.reason)}\n"
        f"• <b>EU261 (אירופה):</b> €{claim.eu261.amount:,} — {html.escape(claim.eu261.reason)}\n"
        f"⚠️ <i>{html.escape(claim.disclaimer)}</i>"
    )
    return text, {"inline_keyboard": [[{"text": "נסח מכתב תביעה (HITL)", "callback_data": f"cl_draft:{cid}"}]]}
