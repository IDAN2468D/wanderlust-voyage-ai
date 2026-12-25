"""Pydantic v2 schemas for Agent #34 — Proactive Visa & Passport Entry Compliance.

Privacy-by-design: never accepts, requires, or persists passport numbers or ID scans.
"""
from datetime import date
from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator

VisaStatus = Literal["visa_free", "eta_required", "evisa_required", "visa_required", "passport_invalid"]
ComplianceSeverity = Literal["ok", "info", "warning", "critical"]
CurrencyCode = Literal["USD", "EUR", "ILS"]
LanguageCode = Literal["he", "en"]
ValidityAnchor = Literal["return_date", "departure_date", "entry_date"]

_PASSPORT_ALIASES: Dict[str, str] = {
    "IL": "IL", "ISR": "IL", "ISRAEL": "IL", "ישראל": "IL",
    "US": "US", "USA": "US", "UNITED STATES": "US", 'ארה"ב': "US", "ארהב": "US",
    "UK": "UK", "GB": "UK", "GBR": "UK", "BRITAIN": "UK", "UNITED KINGDOM": "UK", "בריטניה": "UK",
    "EU": "EU", "EUROPE": "EU", "אירופה": "EU", "אירופי": "EU",
    "DE": "EU", "DEU": "EU", "FR": "EU", "FRA": "EU", "IT": "EU", "ITA": "EU",
    "ES": "EU", "ESP": "EU", "NL": "EU", "NLD": "EU", "PT": "EU", "PRT": "EU",
    "GR": "EU", "GRC": "EU", "PL": "EU", "POL": "EU", "AT": "EU", "AUT": "EU",
    "BE": "EU", "BEL": "EU", "CZ": "EU", "CZE": "EU", "HU": "EU", "HUN": "EU",
    "RO": "EU", "ROU": "EU", "BG": "EU", "BGR": "EU",
    "SE": "EU", "DK": "EU", "FI": "EU", "IE": "EU", "HR": "EU",
}


def normalize_passport_code(raw: str) -> str:
    """Normalize a nationality string to IL / EU / US / UK (or upper code)."""
    cleaned = (raw or "").strip().upper().replace("״", '"')
    return _PASSPORT_ALIASES.get(cleaned, cleaned or "IL")


class FeeBreakdown(BaseModel):
    """Estimated government authorization fee in USD, EUR, and ILS."""

    usd: float = Field(ge=0)
    eur: float = Field(ge=0)
    ils: float = Field(ge=0)
    display_currency: CurrencyCode = "ILS"
    display_amount: float = Field(ge=0)
    display_formatted: str


class VisaCheckRequest(BaseModel):
    """Privacy-first compliance check request (no passport number or document ID)."""

    nationalities: List[str] = Field(
        default_factory=lambda: ["IL"], min_length=1, max_length=5,
        description="Traveler passport codes (e.g., ['IL'], ['IL', 'EU'], ['US'], ['UK']).",
    )
    passport_expiry_date: Optional[date] = Field(
        default=None, description="Primary passport expiry date (ISO YYYY-MM-DD). Optional.",
    )
    passport_expiries: Optional[Dict[str, date]] = Field(
        default=None, description="Optional per-passport expiry dates keyed by nationality code.",
    )
    destinations: List[str] = Field(
        ..., min_length=1, max_length=12,
        description="List of cities or countries in English or Hebrew.",
    )
    departure_date: Optional[date] = Field(default=None)
    return_date: Optional[date] = Field(default=None)
    currency: CurrencyCode = Field(default="ILS")
    language: LanguageCode = Field(default="he")

    @field_validator("nationalities")
    @classmethod
    def _clean_nationalities(cls, values: List[str]) -> List[str]:
        normalized: List[str] = []
        for v in values:
            code = normalize_passport_code(v)
            if code and code not in normalized:
                normalized.append(code)
        if not normalized:
            raise ValueError("At least one valid passport nationality is required.")
        return normalized

    @field_validator("destinations")
    @classmethod
    def _clean_destinations(cls, values: List[str]) -> List[str]:
        cleaned = [v.strip() for v in values if v and v.strip()]
        if not cleaned:
            raise ValueError("At least one destination is required.")
        return cleaned

    @field_validator("passport_expiries")
    @classmethod
    def _clean_expiries(cls, values: Optional[Dict[str, date]]) -> Optional[Dict[str, date]]:
        return {normalize_passport_code(k): v for k, v in values.items()} if values else None

    @model_validator(mode="after")
    def _validate_dates(self) -> "VisaCheckRequest":
        if self.departure_date and self.return_date and self.return_date < self.departure_date:
            raise ValueError("return_date cannot be earlier than departure_date.")
        return self


class DestinationComplianceItem(BaseModel):
    """Per-destination entry rule, passport validity check, fee, and official portal link."""

    input_destination: str
    country_code: str
    country_name_en: str
    country_name_he: str
    selected_passport: str
    alternate_passport_note_en: Optional[str] = None
    alternate_passport_note_he: Optional[str] = None
    status: VisaStatus
    visa_category: VisaStatus
    severity: ComplianceSeverity
    program_name: str
    program_name_he: str
    max_stay_days: int = Field(ge=0)
    passport_validity_months: int = Field(ge=0)
    validity_anchor: ValidityAnchor = "return_date"
    passport_valid: Optional[bool] = None
    provided_expiry_date: Optional[str] = None
    required_min_expiry_date: Optional[str] = None
    lead_time_days: int = Field(ge=0)
    lead_time_warning: bool = False
    lead_time_note_en: str
    lead_time_note_he: str
    fee: FeeBreakdown
    official_url: str
    is_schengen: bool = False
    digital_arrival_card: Optional[str] = None
    summary_en: str
    summary_he: str
    last_verified_date: str
    source_mode: Literal["versioned_ruleset", "fallback_default"] = "versioned_ruleset"


class VisaComplianceResponse(BaseModel):
    """Strict response contract for POST /api/v1/compliance/visa-check."""

    status: str = "ok"
    overall_status: VisaStatus
    overall_severity: ComplianceSeverity
    nationalities: List[str]
    currency: CurrencyCode
    departure_date: Optional[str] = None
    return_date: Optional[str] = None
    has_critical_issue: bool = False
    recommended_passport_summary_en: str
    recommended_passport_summary_he: str
    items: List[DestinationComplianceItem]
    fx_rates: Dict[str, float]
    last_verified_date: str
    ruleset_version: str
    fallback_used: bool = False
    disclaimer_en: str
    disclaimer_he: str
    privacy_notice_en: str
    privacy_notice_he: str
