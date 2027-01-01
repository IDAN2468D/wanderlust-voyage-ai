"""Pydantic v2 schemas for Bleisure Corporate Policy & Per-Diem Expense Splitter (Agent #57)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

ExpenseCategory = Literal["flight", "hotel", "meal", "ground_transit", "leisure"]
PolicyStatus = Literal["COMPLIANT", "CAPPED_PARTIAL", "PERSONAL_ONLY"]


def validate_il_date(value: str) -> str:
    """Validate strict DD/MM/YYYY calendar date using datetime.strptime."""
    clean = value.strip()
    try:
        datetime.strptime(clean, "%d/%m/%Y")
    except ValueError as exc:
        raise ValueError("date_str must be a valid DD/MM/YYYY calendar date") from exc
    return clean


class BleisureExpenseItem(BaseModel):
    """Single expense entry in a bleisure (work + leisure) trip."""

    model_config = ConfigDict(extra="forbid")

    date_str: str = Field(..., pattern=r"^\d{2}/\d{2}/\d{4}$")
    category: ExpenseCategory
    description: str = Field(..., min_length=2, max_length=120)
    amount_ils: float = Field(..., gt=0)
    is_work_day: bool = True

    @field_validator("date_str")
    @classmethod
    def _check_calendar_date(cls, value: str) -> str:
        return validate_il_date(value)

    @field_validator("description")
    @classmethod
    def _strip_description(cls, value: str) -> str:
        clean = value.strip()
        if len(clean) < 2:
            raise ValueError("description must contain at least 2 non-space characters")
        return clean


class BleisureSplitRequest(BaseModel):
    """Corporate policy caps and itemized expenses for bleisure splitting."""

    model_config = ConfigDict(extra="forbid")

    trip_name: str = Field(..., min_length=2, max_length=100)
    daily_per_diem_ils: float = Field(default=320.0, gt=0)
    max_hotel_night_ils: float = Field(default=900.0, gt=0)
    items: list[BleisureExpenseItem] = Field(..., min_length=1, max_length=80)

    @field_validator("trip_name")
    @classmethod
    def _strip_trip_name(cls, value: str) -> str:
        clean = value.strip()
        if len(clean) < 2:
            raise ValueError("trip_name must contain at least 2 non-space characters")
        return clean


class BleisureSplitItemResult(BaseModel):
    """Calculated work-reimbursable vs. personal split for one expense."""

    model_config = ConfigDict(extra="forbid")

    date_str: str
    category: str
    description: str
    reimbursable_ils: float
    personal_ils: float
    policy_status: PolicyStatus
    note_he: str


class BleisureSplitResponse(BaseModel):
    """Aggregated bleisure split ledger with compliance totals and disclaimer."""

    model_config = ConfigDict(extra="forbid")

    trip_name: str
    total_trip_ils: float
    total_reimbursable_ils: float
    total_personal_ils: float
    policy_violations_count: int
    items: list[BleisureSplitItemResult]
    disclaimer_he: str
