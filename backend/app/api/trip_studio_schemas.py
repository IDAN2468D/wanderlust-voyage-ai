"""Strict Pydantic v2 contracts for Drag-and-Drop Trip Studio (Agent #59)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

StudioSlot = Literal["morning", "afternoon", "evening"]
StudioWeekday = Literal["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
ConflictSeverity = Literal["WARNING", "BLOCKER"]
ConflictCode = Literal["SHABBAT_CUTOFF", "BUDGET_OVERRUN", "DAY_OVERLOADED"]


class StudioActivityItem(BaseModel):
    """Single draggable itinerary activity card."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1, max_length=64)
    title: str = Field(..., min_length=1, max_length=140)
    slot: StudioSlot = "morning"
    cost_ils: float = Field(default=0.0, ge=0)
    requires_transport_or_ticket: bool = False
    lat: Optional[float] = Field(default=None, ge=-90, le=90)
    lon: Optional[float] = Field(default=None, ge=-180, le=180)


class StudioDayPlan(BaseModel):
    """Single day column containing ordered studio activities."""

    model_config = ConfigDict(extra="forbid")

    day_number: int = Field(..., ge=1, le=30)
    date_str: str = Field(..., pattern=r"^\d{2}/\d{2}/\d{4}$")  # DD/MM/YYYY
    weekday: StudioWeekday
    activities: list[StudioActivityItem] = Field(default_factory=list, max_length=12)

    @field_validator("date_str")
    @classmethod
    def validate_dd_mm_yyyy(cls, value: str) -> str:
        """Ensure date_str is a real calendar date in DD/MM/YYYY format."""
        try:
            datetime.strptime(value, "%d/%m/%Y")
        except ValueError as exc:
            raise ValueError(f"Invalid DD/MM/YYYY date: {value}") from exc
        return value


class TripStudioRecalcRequest(BaseModel):
    """Request payload for deterministic drag-and-drop itinerary recalculation."""

    model_config = ConfigDict(extra="forbid")

    shabbat_observant: bool = False
    budget_cap_ils: float = Field(default=10000.0, gt=0)
    days: list[StudioDayPlan] = Field(..., min_length=1, max_length=30)


class StudioConflictAlert(BaseModel):
    """Deterministic conflict or warning generated during recalculation."""

    model_config = ConfigDict(extra="forbid")

    day_number: int = Field(..., ge=0, le=30)
    severity: ConflictSeverity
    code: ConflictCode
    message_he: str = Field(..., min_length=1, max_length=300)


class TripStudioRecalcResponse(BaseModel):
    """Authoritative recalculated budget, transit, and conflict report."""

    model_config = ConfigDict(extra="forbid")

    total_cost_ils: float = Field(..., ge=0)
    budget_delta_ils: float
    daily_totals_ils: dict[int, float]
    daily_transit_minutes: dict[int, int]
    conflicts: list[StudioConflictAlert]
    is_valid: bool
