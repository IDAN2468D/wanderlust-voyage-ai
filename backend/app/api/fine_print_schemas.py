"""Pydantic v2 contracts for Booking Fine-Print & Free-Cancellation Guardian (Agent #53)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

BookingType = Literal["hotel", "car_rental", "activity", "flight"]
CurrencyCode = Literal["ILS", "USD", "EUR"]
PaidAtLocation = Literal["property_desk", "rental_counter", "card_hold", "prepaid"]
FeeSeverity = Literal["LOW", "MEDIUM", "HIGH"]

DISCLAIMER_HE = (
    "מידע אינפורמטיבי בלבד ואינו מהווה ייעוץ משפטי, צרכני או חוזי. "
    "הבדיקה מבוססת על פענוח אוטומטי של הטקסט שהוזן; יש לאמת את תנאי הביטול, "
    "העמלות והפיקדונות ישירות מול אישור ההזמנה הרשמי והספק."
)


def validate_dmy_datetime(value: Optional[str]) -> Optional[str]:
    """Validate optional DD/MM/YYYY HH:MM string using strict datetime.strptime."""
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    try:
        parsed = datetime.strptime(cleaned, "%d/%m/%Y %H:%M")
        return parsed.strftime("%d/%m/%Y %H:%M")
    except ValueError:
        parsed_day = datetime.strptime(cleaned, "%d/%m/%Y")
        return parsed_day.strftime("%d/%m/%Y 23:59")


class FinePrintAuditRequest(BaseModel):
    """Strict input contract for booking fine-print auditing (extra fields forbidden)."""

    model_config = ConfigDict(extra="forbid")

    booking_type: BookingType = "hotel"
    raw_text: str = Field(..., min_length=10, max_length=15000)
    nights_or_days: int = Field(default=3, ge=1, le=60)
    travelers: int = Field(default=2, ge=1, le=12)
    currency: CurrencyCode = "EUR"


class HiddenFeeItem(BaseModel):
    """Single hidden or desk-paid fee detected in booking terms."""

    label_he: str
    amount_local: float = Field(..., ge=0.0)
    currency: str
    amount_ils: float = Field(..., ge=0.0)
    paid_at: PaidAtLocation
    severity: FeeSeverity


class FinePrintAuditResponse(BaseModel):
    """Audit result containing risk score, cutoffs, hidden fees, traps, and disclaimer."""

    booking_type: str
    risk_score: int = Field(..., ge=0, le=100)
    free_cancellation_deadline: Optional[str] = None
    reminder_t48_date: Optional[str] = None
    is_non_refundable: bool = False
    hidden_fees: list[HiddenFeeItem] = Field(default_factory=list)
    total_hidden_fees_ils: float = Field(default=0.0, ge=0.0)
    traps_he: list[str] = Field(default_factory=list)
    disclaimer_he: str = DISCLAIMER_HE
    fallback_used: bool = False

    @field_validator("free_cancellation_deadline", "reminder_t48_date")
    @classmethod
    def _check_dmy_format(cls, v: Optional[str]) -> Optional[str]:
        return validate_dmy_datetime(v)
