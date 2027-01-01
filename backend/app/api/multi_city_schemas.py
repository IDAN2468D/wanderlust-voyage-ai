"""Strict Pydantic v2 schemas for Agent #47 — Multi-City Open-Jaw Optimizer."""

from typing import Dict, List, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


CurrencyCode = Literal["ILS", "USD", "EUR"]
TransitMode = Literal["high_speed_rail", "internal_flight"]
RouteStrategy = Literal["open_jaw_rail", "open_jaw_mixed", "round_trip_hub"]


class MultiCityRequest(BaseModel):
    """Input contract for multi-city sequencing and rail-vs-flight optimization."""

    model_config = ConfigDict(extra="forbid")

    origin_iata: str = Field(default="TLV", min_length=3, max_length=3)
    cities: List[str] = Field(..., min_length=2, max_length=5)
    start_date: str = Field(..., pattern=r"^\d{2}/\d{2}/\d{4}$")
    total_days: int = Field(..., ge=3, le=30)
    travelers: int = Field(default=2, ge=1, le=10)
    checked_bags: int = Field(default=1, ge=0, le=10)
    currency: CurrencyCode = "ILS"
    prefer_rail: bool = True

    @field_validator("origin_iata")
    @classmethod
    def _upper_iata(cls, v: str) -> str:
        clean = v.strip().upper()
        if not clean.isalpha() or len(clean) != 3:
            raise ValueError("origin_iata must be a 3-letter IATA code")
        return clean

    @field_validator("cities")
    @classmethod
    def _clean_cities(cls, v: List[str]) -> List[str]:
        cleaned = [c.strip() for c in v if c and c.strip()]
        if len(cleaned) < 2:
            raise ValueError("At least 2 distinct cities are required")
        return cleaned


class InterCityLegOption(BaseModel):
    """Single rail or internal-flight option for an inter-city segment."""

    model_config = ConfigDict(extra="forbid")

    from_city: str
    to_city: str
    mode: TransitMode
    operator: str
    transit_minutes: int = Field(..., ge=10)
    door_to_door_minutes: int = Field(..., ge=35)
    base_price_ils: float = Field(..., ge=0)
    baggage_fee_ils: float = Field(..., ge=0)
    total_price_ils: float = Field(..., ge=0)
    co2_kg: float = Field(..., ge=0)
    recommended: bool
    rationale_he: str
    depart_date_dmy: str = Field(default="", max_length=12)


class MultiCityOptimizationResponse(BaseModel):
    """Optimized multi-city order, open-jaw savings, and leg-by-leg options."""

    model_config = ConfigDict(extra="forbid")

    ordered_cities: List[str]
    open_jaw_inbound_iata: str
    open_jaw_outbound_iata: str
    open_jaw_total_ils: float = Field(..., ge=0)
    round_trip_plus_backtrack_ils: float = Field(..., ge=0)
    savings_ils: float
    recommended_strategy: RouteStrategy
    legs: List[InterCityLegOption]
    suggested_nights_per_city: Dict[str, int]
    fallback_used: bool = True
    currency: CurrencyCode = "ILS"
    fx_rates: Dict[str, float] = Field(default_factory=lambda: {"ILS": 1.0, "USD": 0.2717, "EUR": 0.25})
    start_date: str = ""
    end_date: str = ""
    total_co2_saved_kg: float = 0.0
    total_door_to_door_minutes: int = 0
