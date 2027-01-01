"""Agent #55 — Zero-PII sanitizer, persona classifier & HMAC-SHA256 signer."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
from datetime import datetime, timezone
from typing import Any, Optional

from app.api.traveler_dna_schemas import (
    DNA_CONTEXT_URN,
    DNA_SCHEMA_VERSION,
    TravelerDnaInput,
    TravelerDnaPassport,
    TravelerDnaVerifyResponse,
    validate_il_date,
)

_CI_FALLBACK_SECRET = "wanderlust-traveler-dna-ci-v1-deterministic-key"
_CTRL_RE = re.compile(r"[\x00-\x1f\x7f]")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_CARD_RE = re.compile(r"\b\d(?:[ -]?\d){12,18}\b")
_PHONE_RE = re.compile(r"(?:\+?\d[\d\s\-()]{7,}\d)")
_PASSPORT_KW_RE = re.compile(
    r"(?i)\b(?:passport|id|tz|ssn|pnr|דרכון|ת[\"׳]?ז)[:\s#-]*[A-Z0-9]{5,12}\b"
)
_PASSPORT_ID_RE = re.compile(r"\b(?:[A-Z]{1,2}\d{6,9}|\d{8,10})\b")
_PII_PATTERNS = (_EMAIL_RE, _CARD_RE, _PASSPORT_KW_RE, _PASSPORT_ID_RE, _PHONE_RE)
_SAFE_TAG_MAX_LEN = 40


def _get_signing_secret() -> bytes:
    """Resolve HMAC key from TRAVELER_DNA_SECRET with deterministic CI fallback."""
    secret = os.getenv("TRAVELER_DNA_SECRET", "").strip()
    return (secret or _CI_FALLBACK_SECRET).encode("utf-8")


def has_pii_leak(text: str) -> bool:
    """Return True if text appears to contain email, phone, card, or ID digits."""
    return bool(text) and any(p.search(text) for p in _PII_PATTERNS)


def sanitize_tag(raw: str) -> str:
    """Remove control chars and scrub emails, cards, phones, and IDs from a tag."""
    cleaned = _CTRL_RE.sub("", str(raw or "")).strip()
    for pattern in _PII_PATTERNS:
        cleaned = pattern.sub("", cleaned)
    return re.sub(r"\s{2,}", " ", cleaned).strip(" ,;-|:/")[:_SAFE_TAG_MAX_LEN]


def sanitize_preferences(prefs: TravelerDnaInput) -> tuple[TravelerDnaInput, bool]:
    """Return a zero-PII copy of preferences and whether any PII was stripped."""
    stripped_any, clean_tags, seen = False, [], set()
    for tag in prefs.allergies_tags:
        stripped_any = stripped_any or has_pii_leak(tag)
        cleaned = sanitize_tag(tag)
        key = cleaned.lower()
        if cleaned and key not in seen and not has_pii_leak(cleaned):
            seen.add(key)
            clean_tags.append(cleaned)
    return prefs.model_copy(update={"allergies_tags": clean_tags[:10]}), stripped_any


def classify_persona_he(prefs: TravelerDnaInput) -> str:
    """Deterministically assign a Hebrew traveler persona label from scores."""
    if prefs.shabbat_observant and prefs.kosher_level == "strict_glatt":
        return "נופש כשר, שקט ומדויק" if prefs.quiet_sleep_priority >= 75 else "חוקר עירוני שומר שבת"
    if prefs.luxury_score >= 78 and prefs.quiet_sleep_priority >= 70:
        return "נופש בוטיק שקט"
    if prefs.culinary_score >= 80:
        return "מטייל קולינרי אנרגטי" if prefs.pace_score >= 65 else "אספן חוויות קולינריות"
    if prefs.pace_score >= 78 and prefs.max_daily_walk_km >= 10:
        return "חוקר עירוני בקצב גבוה"
    if prefs.pace_score <= 40 and prefs.quiet_sleep_priority >= 65:
        return "מטייל איטי ושלו"
    if prefs.luxury_score <= 35:
        return "נוסע חכם ופרקטי"
    return "חוקר עירוני מאוזן"


def _canonical_json(payload: dict[str, Any]) -> bytes:
    """Serialize payload canonically for tamper-evident HMAC-SHA256 signing."""
    return json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _unsigned_passport_body(passport: TravelerDnaPassport) -> dict[str, Any]:
    """Extract canonical signed fields excluding signature_sha256."""
    data = passport.model_dump(mode="json")
    data.pop("signature_sha256", None)
    return data


def compute_passport_signature(unsigned_body: dict[str, Any]) -> str:
    """Compute hex HMAC-SHA256 signature over canonical JSON body."""
    return hmac.new(_get_signing_secret(), _canonical_json(unsigned_body), hashlib.sha256).hexdigest()


def export_portable_traveler_dna(
    prefs: TravelerDnaInput | dict[str, Any],
    issued_at_date: Optional[str] = None,
) -> TravelerDnaPassport:
    """Sanitize preferences, classify persona, and return a signed DNA passport."""
    validated = prefs if isinstance(prefs, TravelerDnaInput) else TravelerDnaInput.model_validate(prefs)
    clean_prefs, _ = sanitize_preferences(validated)
    date_str = validate_il_date(issued_at_date) if issued_at_date else datetime.now(timezone.utc).strftime("%d/%m/%Y")
    body: dict[str, Any] = {
        "context_urn": DNA_CONTEXT_URN,
        "schema_version": DNA_SCHEMA_VERSION,
        "issued_at_date": date_str,
        "persona_label_he": classify_persona_he(clean_prefs),
        "preferences": clean_prefs.model_dump(mode="json"),
        "pii_stripped": True,
    }
    return TravelerDnaPassport(**body, signature_sha256=compute_passport_signature(body))


def verify_traveler_dna_passport(passport: TravelerDnaPassport) -> TravelerDnaVerifyResponse:
    """Verify HMAC-SHA256 signature, context URN, date format, and Zero-PII."""
    if passport.context_urn != DNA_CONTEXT_URN:
        return TravelerDnaVerifyResponse(
            valid=False,
            reason="invalid_context_urn",
            context_urn=passport.context_urn,
            issued_at_date=passport.issued_at_date,
        )
    if not passport.pii_stripped:
        return TravelerDnaVerifyResponse(
            valid=False,
            reason="pii_not_stripped",
            context_urn=passport.context_urn,
            issued_at_date=passport.issued_at_date,
            pii_clean=False,
        )
    expected = compute_passport_signature(_unsigned_passport_body(passport))
    if not hmac.compare_digest(expected, passport.signature_sha256):
        return TravelerDnaVerifyResponse(
            valid=False,
            reason="signature_mismatch",
            context_urn=passport.context_urn,
            issued_at_date=passport.issued_at_date,
        )
    if has_pii_leak(passport.persona_label_he) or any(has_pii_leak(t) for t in passport.preferences.allergies_tags):
        return TravelerDnaVerifyResponse(
            valid=False,
            reason="pii_detected",
            context_urn=passport.context_urn,
            issued_at_date=passport.issued_at_date,
            pii_clean=False,
        )
    return TravelerDnaVerifyResponse(
        valid=True,
        reason=None,
        context_urn=passport.context_urn,
        issued_at_date=passport.issued_at_date,
        pii_clean=True,
    )


def build_dna_stage_event(passport: TravelerDnaPassport) -> dict[str, Any]:
    """Build SSE telemetry event payload for [STAGE: TRAVELER_DNA]."""
    return {
        "stage": "TRAVELER_DNA",
        "persona_label_he": passport.persona_label_he,
        "pii_stripped": passport.pii_stripped,
        "issued_at_date": passport.issued_at_date,
    }


def to_jsonld_passport(passport: TravelerDnaPassport) -> dict[str, Any]:
    """Wrap a verified passport in a portable JSON-LD envelope for A2A handshakes."""
    return {
        "@context": {"@vocab": f"{DNA_CONTEXT_URN}#", "schema": "https://schema.org/"},
        "@type": "TravelerDnaPassport",
        **passport.model_dump(mode="json"),
    }
