"""Strict Pydantic v2 schemas for Agent #39 — Offline PWA Trip Vault."""

from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


CardType = Literal["hotel", "airport", "custom"]
LanguageChoice = Literal["he", "en"]
PreferredCurrency = Literal["ILS", "USD", "EUR"]


class CurrencyQuickRow(BaseModel):
    """Single row of the offline currency quick-conversion cheat sheet."""

    model_config = ConfigDict(extra="forbid")

    local_amount: float = Field(..., ge=0)
    local_currency: str = Field(..., min_length=3, max_length=6)
    local_symbol: str = Field(..., min_length=1, max_length=8)
    ils_value: float = Field(..., ge=0)
    usd_value: float = Field(..., ge=0)
    eur_value: float = Field(..., ge=0)


class TaxiCard(BaseModel):
    """High-contrast bilingual Local-Script Taxi Card for zero-network drivers."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1, max_length=64)
    card_type: CardType
    title_he: str = Field(..., min_length=1, max_length=120)
    title_en: str = Field(..., min_length=1, max_length=120)
    language_code: str = Field(..., min_length=2, max_length=12)
    local_instruction: str = Field(..., min_length=1, max_length=240)
    local_destination_name: str = Field(..., min_length=1, max_length=180)
    local_address: str = Field(..., min_length=1, max_length=320)
    phonetic_guide: str = Field(default="", max_length=240)
    hebrew_translation: str = Field(..., min_length=1, max_length=240)
    english_translation: str = Field(..., min_length=1, max_length=240)
    estimated_fare_note: str = Field(default="", max_length=160)


class EmergencyContacts(BaseModel):
    """Local emergency numbers, Israeli Embassy, and Chabad info."""

    model_config = ConfigDict(extra="forbid")

    country_name_he: str = Field(..., min_length=1, max_length=100)
    country_name_en: str = Field(..., min_length=1, max_length=100)
    police: str = Field(..., min_length=1, max_length=32)
    ambulance: str = Field(..., min_length=1, max_length=32)
    fire: str = Field(..., min_length=1, max_length=32)
    general_sos: str = Field(..., min_length=1, max_length=32)
    israeli_embassy_name: str = Field(..., min_length=1, max_length=160)
    israeli_embassy_phone: str = Field(..., min_length=1, max_length=48)
    israeli_embassy_address: str = Field(..., min_length=1, max_length=260)
    chabad_info: str = Field(default="", max_length=220)
    israeli_foreign_ministry_24_7: str = Field(default="+972-2-5303155", max_length=32)


class VaultDaySummary(BaseModel):
    """Compact offline day summary formatted in Israeli DD/MM/YYYY."""

    model_config = ConfigDict(extra="forbid")

    day_number: int = Field(..., ge=1, le=60)
    date_formatted: str = Field(..., min_length=1, max_length=24)
    title: str = Field(..., min_length=1, max_length=160)
    highlights: List[str] = Field(default_factory=list, max_length=8)


class VaultBookingRef(BaseModel):
    """Sanitized booking confirmation reference (zero PII or card digits)."""

    model_config = ConfigDict(extra="forbid")

    label_he: str = Field(..., min_length=1, max_length=80)
    label_en: str = Field(..., min_length=1, max_length=80)
    provider: str = Field(default="", max_length=120)
    confirmation_code: str = Field(..., min_length=1, max_length=64)
    date_formatted: str = Field(default="", max_length=24)
    notes: str = Field(default="", max_length=200)


class CustomTaxiStop(BaseModel):
    """Optional custom stop for generating an extra Local-Script Taxi Card."""

    model_config = ConfigDict(extra="forbid")

    title_he: str = Field(..., min_length=1, max_length=100)
    title_en: str = Field(default="", max_length=100)
    name: str = Field(..., min_length=1, max_length=160)
    address: str = Field(..., min_length=1, max_length=280)


class OfflinePackRequest(BaseModel):
    """Input payload for compiling an OfflineSurvivalPack.

    Unknown fields (e.g. raw passport/card numbers) are ignored and never persisted.
    """

    model_config = ConfigDict(extra="ignore")

    trip_id: Optional[str] = Field(default=None, max_length=80)
    destination: str = Field(..., min_length=1, max_length=120)
    country_code: Optional[str] = Field(default=None, max_length=8)
    start_date: Optional[str] = Field(default=None, max_length=32)
    end_date: Optional[str] = Field(default=None, max_length=32)
    duration_days: int = Field(default=5, ge=1, le=45)
    travelers_count: int = Field(default=2, ge=1, le=20)
    hotel_name: Optional[str] = Field(default=None, max_length=180)
    hotel_address: Optional[str] = Field(default=None, max_length=320)
    hotel_confirmation_code: Optional[str] = Field(default=None, max_length=64)
    flight_number: Optional[str] = Field(default=None, max_length=32)
    flight_confirmation_code: Optional[str] = Field(default=None, max_length=64)
    airport_code: Optional[str] = Field(default=None, max_length=10)
    airport_name: Optional[str] = Field(default=None, max_length=160)
    day_summaries: List[VaultDaySummary] = Field(default_factory=list, max_length=45)
    booking_refs: List[VaultBookingRef] = Field(default_factory=list, max_length=20)
    custom_taxi_stops: List[CustomTaxiStop] = Field(default_factory=list, max_length=8)
    language: LanguageChoice = "he"
    preferred_currency: PreferredCurrency = "ILS"


class OfflineSurvivalPack(BaseModel):
    """Versioned, SHA-256 checksummed, PII-free Offline Survival Pack (<= 256 KB)."""

    model_config = ConfigDict(extra="forbid")

    schema_version: str = Field(default="1.0")
    pack_id: str = Field(..., min_length=1, max_length=80)
    generated_at: str = Field(..., min_length=1, max_length=40)
    generated_date_formatted: str = Field(..., min_length=1, max_length=24)
    destination: str = Field(..., min_length=1, max_length=120)
    destination_he: str = Field(..., min_length=1, max_length=120)
    country_code: str = Field(..., min_length=2, max_length=8)
    date_range_formatted: str = Field(..., min_length=1, max_length=64)
    duration_days: int = Field(..., ge=1, le=45)
    travelers_count: int = Field(..., ge=1, le=20)
    local_currency: str = Field(..., min_length=3, max_length=6)
    local_currency_symbol: str = Field(..., min_length=1, max_length=8)
    fx_rate_per_ils: float = Field(..., gt=0)
    fx_rate_per_usd: float = Field(..., gt=0)
    fx_rate_per_eur: float = Field(..., gt=0)
    emergency_contacts: EmergencyContacts
    currency_cheat_sheet: List[CurrencyQuickRow] = Field(..., min_length=1)
    taxi_cards: List[TaxiCard] = Field(..., min_length=1)
    booking_refs: List[VaultBookingRef] = Field(default_factory=list)
    itinerary_days: List[VaultDaySummary] = Field(default_factory=list)
    offline_tips_he: List[str] = Field(default_factory=list)
    offline_tips_en: List[str] = Field(default_factory=list)
    privacy_notice_he: str = Field(
        default="כספת נקייה ממידע רגיש: ללא מספרי דרכון, כרטיסי אשראי או טוקני התחברות."
    )
    privacy_notice_en: str = Field(
        default="Privacy-safe vault: zero passport numbers, payment cards, or auth tokens stored."
    )
    fallback_used: bool = Field(default=True)
    payload_bytes: int = Field(..., ge=1, le=262144)
    sha256_checksum: str = Field(..., min_length=64, max_length=64)


class OfflinePackVerifyResponse(BaseModel):
    """Integrity verification report for an OfflineSurvivalPack payload."""

    model_config = ConfigDict(extra="forbid")

    valid: bool
    schema_version: str
    checksum_match: bool
    size_ok: bool
    pii_clean: bool
    payload_bytes: int
