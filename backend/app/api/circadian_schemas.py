"""Pydantic v2 contracts for Jet-Lag, Circadian & Chronotype Pacing (Agent #50)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

Chronotype = Literal["early_bird", "balanced", "night_owl"]
ShiftDirection = Literal["eastward", "westward", "minimal"]


class CircadianPlanRequest(BaseModel):
    """Input payload for generating a circadian jet-lag adaptation plan."""

    origin_tz: str = Field(default="Asia/Jerusalem", min_length=2, max_length=64)
    destination_city: str = Field(..., min_length=2, max_length=80)
    destination_tz: Optional[str] = Field(default=None, max_length=64)
    departure_date: str = Field(
        ...,
        pattern=r"^\d{2}/\d{2}/\d{4}$",
        description="Departure date formatted as DD/MM/YYYY.",
    )
    arrival_local_hour: int = Field(default=10, ge=0, le=23)
    chronotype: Chronotype = "balanced"

    @field_validator("departure_date")
    @classmethod
    def validate_calendar_date(cls, value: str) -> str:
        """Ensure departure_date is a real calendar date in DD/MM/YYYY format."""
        try:
            datetime.strptime(value, "%d/%m/%Y")
        except ValueError as exc:
            raise ValueError("departure_date must be a valid calendar date (DD/MM/YYYY)") from exc
        return value


class CircadianWindow(BaseModel):
    """Daily light, caffeine, sleep, and itinerary pacing window."""

    day_label_he: str
    date_str: str = Field(..., pattern=r"^\d{2}/\d{2}/\d{4}$")
    seek_light_window: str
    avoid_light_window: str
    caffeine_cutoff_local: str
    target_sleep_local: str
    itinerary_pacing_tip_he: str


class CircadianPlanResponse(BaseModel):
    """Structured circadian adaptation schedule and Day 1-2 pacing rules."""

    destination_city: str
    origin_tz: str
    destination_tz: str
    chronotype: Chronotype
    tz_delta_hours: float
    direction: ShiftDirection
    estimated_adaptation_days: int = Field(..., ge=0, le=14)
    windows: list[CircadianWindow]
    day1_day2_rules_he: list[str]
    wellness_disclaimer_he: str
    fallback_used: bool = False
