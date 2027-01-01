"""Pydantic v2 contracts for Aircraft & Smart Seat Intelligence Advisor (Agent #58)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

SeatPriority = Literal[
    "legroom",
    "quiet_sleep",
    "window_view",
    "couple_two_seater",
    "fast_exit",
]

FlightDirection = Literal[
    "westbound_europe_us",
    "eastbound_asia",
    "short_haul",
]

SeatVerdict = Literal["BEST_PICK", "AVOID"]


class SeatAdvisorRequest(BaseModel):
    """Input payload for fleet-aware seat zone recommendation."""

    model_config = ConfigDict(extra="forbid")

    aircraft_or_flight: str = Field(..., min_length=2, max_length=60)
    priority: SeatPriority = "quiet_sleep"
    direction: FlightDirection = "westbound_europe_us"
    travel_date: Optional[str] = Field(default=None, max_length=10)

    @field_validator("aircraft_or_flight")
    @classmethod
    def _strip_query(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("aircraft_or_flight must contain at least 2 characters")
        return cleaned

    @field_validator("travel_date")
    @classmethod
    def _validate_dmy_date(cls, value: Optional[str]) -> Optional[str]:
        if value is None or value == "":
            return None
        cleaned = value.strip()
        try:
            datetime.strptime(cleaned, "%d/%m/%Y")
        except ValueError as exc:
            raise ValueError("travel_date must be a valid DD/MM/YYYY date") from exc
        return cleaned


class SeatZoneRecommendation(BaseModel):
    """Single recommended or avoided seat zone with Hebrew rationale."""

    rows_label: str
    verdict: SeatVerdict
    reason_he: str


class SeatAdvisorResponse(BaseModel):
    """Output contract matching frontend Zod schema and SSE stage payload."""

    aircraft_model: str
    cabin_layout: str
    has_wifi: bool
    power_outlets: str
    recommended_side_he: str
    best_seats: list[SeatZoneRecommendation]
    avoid_seats: list[SeatZoneRecommendation]
    disclaimer_he: str
    seat_pitch_label: str = "30-31 in / 76-79 cm"
    fallback_used: bool = False
