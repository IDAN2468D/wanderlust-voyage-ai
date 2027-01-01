"""Pydantic v2 contracts for Agent #54 — Airline Baggage Tetris & Carry-On Vision Auditor."""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_BAGGAGE_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB RAM-only limit
ALLOWED_BAGGAGE_MIMES = frozenset({"image/jpeg", "image/png", "image/webp"})

FareTier = Literal["basic_personal", "cabin_priority", "checked_20kg"]
BaggageVerdict = Literal["PASS", "BORDERLINE", "GATE_FINE_RISK"]
BagTypeEstimate = Literal["underseat_backpack", "cabin_trolley", "oversized_checked"]


class BaggageAuditRequest(BaseModel):
    """Strict request contract for carry-on / checked baggage compliance auditing."""

    model_config = ConfigDict(extra="forbid")

    airline: str = Field(..., min_length=2, max_length=60)
    fare_tier: FareTier = "basic_personal"
    length_cm: float = Field(..., gt=5, le=160)
    width_cm: float = Field(..., gt=5, le=120)
    depth_cm: float = Field(..., gt=5, le=100)
    weight_kg: float = Field(..., gt=0.1, le=50)
    flight_date: Optional[str] = Field(default=None, description="Optional Israeli format DD/MM/YYYY")

    @field_validator("airline")
    @classmethod
    def _clean_airline(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("airline must contain at least 2 non-whitespace characters")
        return cleaned

    @field_validator("flight_date")
    @classmethod
    def _validate_ddmmyyyy(cls, value: Optional[str]) -> Optional[str]:
        if value is None or not value.strip():
            return None
        cleaned = value.strip()
        try:
            datetime.strptime(cleaned, "%d/%m/%Y")
        except ValueError as exc:
            raise ValueError("flight_date must strictly follow DD/MM/YYYY format") from exc
        return cleaned


class BaggageAuditResponse(BaseModel):
    """Response payload with sorted-axis audit, gate-fine savings, and Hebrew packing tips."""

    airline_normalized: str
    fare_tier: str
    allowed_dims_cm: str  # e.g. "40x30x20"
    allowed_weight_kg: float
    verdict: BaggageVerdict
    overflow_cm: list[float]
    overweight_kg: float
    online_upgrade_cost_ils: float
    gate_penalty_cost_ils: float
    potential_savings_ils: float
    online_upgrade_cost_eur: float = 0.0
    gate_penalty_cost_eur: float = 0.0
    online_upgrade_cost_usd: float = 0.0
    gate_penalty_cost_usd: float = 0.0
    bag_type_estimate: Optional[BagTypeEstimate] = None
    photo_warnings_he: list[str] = Field(default_factory=list)
    packing_tips_he: list[str]
    disclaimer_he: str
    rules_version: str = "2026-Q4"
    stored_to_disk: bool = False
    fallback_used: bool = False
