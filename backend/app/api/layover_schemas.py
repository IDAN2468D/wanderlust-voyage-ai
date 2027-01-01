"""Pydantic v2 schemas for Agent #38 — Smart Layover & Airport Lounge Navigator.

Privacy-by-design: accepts credit-card program tier slugs only — never PAN, CVV,
expiry dates, or cardholder PII.
"""
from __future__ import annotations

import re
from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator

CurrencyCode = Literal["ILS", "USD", "EUR"]
LanguageCode = Literal["he", "en"]
LayoverVerdict = Literal["stay_in_airport", "safe_city_excursion"]
DutyFreeVerdict = Literal["worthwhile", "overpriced", "neutral"]
SourceMode = Literal["versioned_ruleset", "fallback_default"]

SUPPORTED_CARD_PROGRAMS = (
    "max_executive",
    "isracard_top",
    "amex_platinum",
    "diners_club",
    "cal_fix",
    "priority_pass",
    "mastercard_world_elite",
    "dragonpass",
    "fly_card_premium",
)

_PAN_LIKE_RE = re.compile(r"\d[\d\s\-]{11,}\d")
_HHMM_RE = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")


class MoneyAmount(BaseModel):
    """Multi-currency guest fee estimate (ILS / USD / EUR)."""

    ils: float = Field(ge=0)
    usd: float = Field(ge=0)
    eur: float = Field(ge=0)
    display_currency: CurrencyCode = "ILS"
    display_amount: float = Field(ge=0)
    display_formatted: str


class LoungeMatch(BaseModel):
    """Single airport lounge with card entitlement matching and amenities."""

    id: str
    name: str
    terminal: str
    airside: bool = True
    eligible: bool = False
    matched_cards: List[str] = Field(default_factory=list)
    accepted_cards: List[str] = Field(default_factory=list)
    entry_rule_he: str
    entry_rule_en: str
    guest_fee: MoneyAmount
    has_showers: bool = False
    has_sleep_pods: bool = False
    has_wifi: bool = True
    kosher_friendly: bool = False
    kosher_note_he: str = ""
    kosher_note_en: str = ""
    opening_hours: str = "24/7"
    walk_minutes_from_gate: int = Field(ge=1, le=45, default=6)


class LayoverStep(BaseModel):
    """Single timed step in a layover micro-itinerary (24h HH:mm)."""

    start_time: str
    end_time: str
    duration_minutes: int = Field(ge=1)
    title_he: str
    title_en: str
    detail_he: str
    detail_en: str
    category: Literal["immigration", "luggage", "transit", "city", "security", "lounge", "gate"]


class DutyFreeTip(BaseModel):
    """Worthwhile vs. overpriced Duty-Free category guidance."""

    category_he: str
    category_en: str
    verdict: DutyFreeVerdict
    note_he: str
    note_en: str


class TerminalTransferInfo(BaseModel):
    """Inter-terminal transfer duration and transit guidance."""

    from_terminal: str
    to_terminal: str
    estimated_minutes: int = Field(ge=1, le=120)
    mode_he: str
    mode_en: str
    tip_he: str
    tip_en: str


class LayoverOptimizeRequest(BaseModel):
    """Privacy-first layover & lounge optimization request."""

    airport_code: str = Field(..., min_length=2, max_length=60, description="IATA code (e.g., TLV, DXB, LHR).")
    layover_hours: float = Field(default=3.0, gt=0.25, le=48.0, description="Total time between flights in hours.")
    card_programs: List[str] = Field(
        default_factory=list,
        max_length=12,
        description="Tier/program slugs ONLY (never card numbers).",
    )
    arrival_time_hhmm: str = Field(default="10:00", description="Arrival time in 24h HH:mm format.")
    travel_date: Optional[str] = Field(default=None, description="Optional date (YYYY-MM-DD or DD/MM/YYYY).")
    from_terminal: Optional[str] = Field(default=None, max_length=12)
    to_terminal: Optional[str] = Field(default=None, max_length=12)
    currency: CurrencyCode = Field(default="ILS")
    language: LanguageCode = Field(default="he")

    @field_validator("airport_code")
    @classmethod
    def _clean_airport(cls, value: str) -> str:
        cleaned = (value or "").strip()
        if not cleaned:
            raise ValueError("airport_code is required.")
        return cleaned

    @field_validator("card_programs")
    @classmethod
    def _reject_pan_and_normalize(cls, values: List[str]) -> List[str]:
        cleaned: List[str] = []
        for raw in values:
            item = (raw or "").strip().lower().replace("-", "_").replace(" ", "_")
            if not item:
                continue
            if _PAN_LIKE_RE.search(raw):
                raise ValueError("Do not send credit card numbers. Use program tier slugs only.")
            if item not in cleaned:
                cleaned.append(item)
        return cleaned

    @field_validator("arrival_time_hhmm")
    @classmethod
    def _validate_hhmm(cls, value: str) -> str:
        trimmed = (value or "").strip()
        if not _HHMM_RE.match(trimmed):
            raise ValueError("arrival_time_hhmm must use 24h HH:mm format.")
        return trimmed


class LayoverOptimizeResponse(BaseModel):
    """Structured Agent #38 layover, lounge, and GO/STAY safety response."""

    status: str = "ok"
    airport_code: str
    airport_name_he: str
    airport_name_en: str
    city_he: str
    city_en: str
    layover_hours: float = Field(gt=0)
    layover_minutes: int = Field(gt=0)
    verdict: LayoverVerdict
    verdict_label_he: str
    verdict_label_en: str
    net_city_minutes: int
    net_city_hours: float
    immigration_buffer_minutes: int = Field(ge=0)
    transit_roundtrip_minutes: int = Field(ge=0)
    security_reentry_buffer_minutes: int = Field(ge=0)
    luggage_storage_he: str
    luggage_storage_en: str
    return_cutoff_hhmm: str
    date_formatted: str
    lounges: List[LoungeMatch]
    eligible_lounges_count: int = Field(ge=0)
    micro_itinerary: List[LayoverStep]
    terminal_transfer: TerminalTransferInfo
    duty_free_tips: List[DutyFreeTip]
    disclaimer_he: str
    disclaimer_en: str
    privacy_notice_he: str
    privacy_notice_en: str
    fallback_used: bool = False
    source_mode: SourceMode = "versioned_ruleset"
    ruleset_version: str
    last_verified_date: str
    fx_rates: Dict[str, float]
