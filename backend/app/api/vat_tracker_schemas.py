"""Pydantic v2 schemas for Smart Duty-Free, VAT Refund & Customs Tracker (Agent #52)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

SupportedCurrency = Literal["EUR", "USD", "ILS", "JPY", "GBP", "AED", "THB"]
ReceiptCategory = Literal["fashion", "electronics", "cosmetics", "souvenirs", "other"]
CustomsStatus = Literal["GREEN_CHANNEL_SAFE", "APPROACHING_LIMIT", "RED_CHANNEL_DECLARE"]


class ShoppingReceiptItem(BaseModel):
    """Privacy-safe retail receipt entry (zero card digits or passport IDs allowed)."""

    model_config = ConfigDict(extra="forbid")

    merchant: str = Field(..., min_length=1, max_length=100)
    country_code: str = Field(..., min_length=2, max_length=2)
    amount_local: float = Field(..., gt=0, le=1_000_000)
    currency: SupportedCurrency
    purchase_date: str = Field(..., pattern=r"^\d{2}/\d{2}/\d{4}$")
    category: ReceiptCategory = "fashion"

    @field_validator("merchant")
    @classmethod
    def _strip_merchant(cls, value: str) -> str:
        clean = value.strip()
        if not clean:
            raise ValueError("merchant must not be empty")
        return clean

    @field_validator("country_code")
    @classmethod
    def _upper_country(cls, value: str) -> str:
        clean = value.strip().upper()
        if len(clean) != 2 or not clean.isalpha():
            raise ValueError("country_code must be a 2-letter ISO-2 code")
        return clean


class VatTrackerRequest(BaseModel):
    """Request payload for trip VAT refund and Israeli Customs $200 calculation."""

    model_config = ConfigDict(extra="forbid")

    trip_id: str = Field(..., min_length=1, max_length=80)
    travelers_count: int = Field(default=1, ge=1, le=10)
    receipts: list[ShoppingReceiptItem] = Field(..., min_length=1, max_length=50)

    @field_validator("trip_id")
    @classmethod
    def _strip_trip_id(cls, value: str) -> str:
        clean = value.strip()
        if not clean:
            raise ValueError("trip_id must not be empty")
        return clean


class ReceiptVatResult(BaseModel):
    """Per-receipt VAT eligibility and estimated net refund result."""

    model_config = ConfigDict(extra="forbid")

    merchant: str
    country_code: str
    amount_usd: float = Field(..., ge=0)
    amount_ils: float = Field(..., ge=0)
    vat_eligible: bool
    min_threshold_local: float = Field(..., ge=0)
    estimated_net_refund_ils: float = Field(..., ge=0)
    operator_note_he: str


class VatTrackerResponse(BaseModel):
    """Cumulative trip VAT refund summary and Israeli Customs channel status."""

    model_config = ConfigDict(extra="forbid")

    trip_id: str
    total_spend_usd: float = Field(..., ge=0)
    total_spend_ils: float = Field(..., ge=0)
    customs_allowance_usd: float = Field(..., ge=0)
    customs_status: CustomsStatus
    total_estimated_vat_refund_ils: float = Field(..., ge=0)
    receipt_results: list[ReceiptVatResult]
    airport_checklist_he: list[str]
    disclaimer_he: str
    fallback_used: bool = False
