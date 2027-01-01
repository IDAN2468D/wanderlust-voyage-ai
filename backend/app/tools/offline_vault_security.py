"""Integrity hashing, PII scrubbing, date normalization, and HTML fallback rendering."""

import hashlib
import html
import json
import re
from typing import Any, Dict, Optional

from app.api.offline_vault_schemas import OfflineSurvivalPack

MAX_PACK_BYTES = 262144  # 256 KB hard cap
_CARD_RE = re.compile(r"\b(?:\d[ -]?){13,19}\b")
_PASSPORT_RE = re.compile(
    r"(?i)(?:passport(?:\s+(?:number|no\.?))?|מספר\s+דרכון|דרכון)\s*[:#=-]?\s*(?=[A-Z0-9-]*\d)[A-Z0-9-]{6,12}"
)
_TOKEN_RE = re.compile(
    r"(?i)(?:bearer\s+[A-Za-z0-9._-]+|eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{6,})"
)
_PII_MARKER_RE = re.compile(r"(?i)(?:cvv|pin)\s*[:#=-]?\s*\d{3,6}")


def scrub_pii_text(value: str) -> str:
    """Remove accidental card PANs, passport numbers, CVVs, or auth tokens."""
    if not value:
        return ""
    cleaned = _TOKEN_RE.sub("[REDACTED_TOKEN]", value)
    cleaned = _PASSPORT_RE.sub("[REDACTED_DOC]", cleaned)
    cleaned = _CARD_RE.sub("[REDACTED_CARD]", cleaned)
    cleaned = _PII_MARKER_RE.sub("[REDACTED_CODE]", cleaned)
    return cleaned.strip()


def has_pii_leak(serialized: str) -> bool:
    """Detect forbidden sensitive patterns inside a serialized vault payload."""
    return bool(
        _TOKEN_RE.search(serialized)
        or _CARD_RE.search(serialized)
        or _PASSPORT_RE.search(serialized)
        or _PII_MARKER_RE.search(serialized)
    )


def format_date_dmy(date_str: Optional[str]) -> str:
    """Normalize ISO YYYY-MM-DD or existing DD/MM/YYYY into Israeli DD/MM/YYYY."""
    if not date_str:
        return ""
    raw = date_str.strip()[:10]
    if re.fullmatch(r"\d{2}/\d{2}/\d{4}", raw):
        return raw
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        y, m, d = raw.split("-")
        return f"{d}/{m}/{y}"
    return scrub_pii_text(date_str.strip()[:24])


def canonical_json(data: Dict[str, Any]) -> str:
    """Serialize deterministically for hashing and byte-size measurement."""
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def compute_pack_checksum(pack_dict: Dict[str, Any]) -> str:
    """Compute SHA-256 over canonical JSON excluding checksum and byte-size fields."""
    payload = {k: v for k, v in pack_dict.items() if k not in ("sha256_checksum", "payload_bytes")}
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


def verify_pack_checksum(pack_dict: Dict[str, Any]) -> bool:
    """Verify that a serialized OfflineSurvivalPack matches its SHA-256 checksum."""
    expected = pack_dict.get("sha256_checksum")
    if not isinstance(expected, str) or len(expected) != 64:
        return False
    return compute_pack_checksum(pack_dict) == expected.lower()


def render_offline_pack_html(pack: OfflineSurvivalPack) -> str:
    """Render a minimal, escaped, self-contained RTL printable HTML survival card."""
    cards_html = "".join(
        f"<section class='card'><h3>{html.escape(c.title_he)}</h3>"
        f"<p dir='{'rtl' if c.language_code == 'ar' else 'ltr'}' lang='{html.escape(c.language_code)}' class='big'>{html.escape(c.local_instruction)}</p>"
        f"<p dir='{'rtl' if c.language_code == 'ar' else 'ltr'}'>{html.escape(c.local_destination_name)} — {html.escape(c.local_address)}</p>"
        f"<p class='muted'>{html.escape(c.hebrew_translation)}</p></section>"
        for c in pack.taxi_cards
    )
    e = pack.emergency_contacts
    return (
        f"<!doctype html><html lang='he' dir='rtl'><head><meta charset='utf-8'/>"
        f"<title>Offline Vault — {html.escape(pack.destination_he)}</title>"
        f"<style>body{{font-family:sans-serif;background:#FAF8F5;color:#111827;padding:24px;max-width:720px;margin:auto}}"
        f".card{{background:#fff;border:1px solid #e5e7eb;border-radius:16px;padding:16px;margin:12px 0}}"
        f".big{{font-size:24px;font-weight:700}}.muted{{color:#4b5563;font-size:14px}}</style></head><body>"
        f"<h1>כספת אופליין — {html.escape(pack.destination_he)}</h1>"
        f"<p>{html.escape(pack.date_range_formatted)} | SHA-256: <code dir='ltr'>{pack.sha256_checksum[:16]}…</code></p>"
        f"<section class='card'><h2>חירום ({html.escape(e.country_name_he)})</h2>"
        f"<p>משטרה: <b dir='ltr'>{html.escape(e.police)}</b> | אמבולנס: <b dir='ltr'>{html.escape(e.ambulance)}</b> | "
        f"שגרירות: <b dir='ltr'>{html.escape(e.israeli_embassy_phone)}</b></p></section>{cards_html}</body></html>"
    )
