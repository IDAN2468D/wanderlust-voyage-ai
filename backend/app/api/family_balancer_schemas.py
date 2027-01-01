"""Pydantic v2 contracts for Family & Multi-Generational Accessibility Balancer (Agent #56)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

AgeGroup = Literal[
    "toddler_0_3",
    "kid_4_11",
    "teen_12_17",
    "adult",
    "senior_65_plus",
]

FrictionLevel = Literal["EASY", "MODERATE", "HIGH_FRICTION"]

FAMILY_BALANCER_DISCLAIMER_HE = (
    "המלצת קצב ונגישות אינפורמטיבית בלבד ואינה מהווה הערכה רפואית. "
    "חובה לאמת נגישות, זמינות מעליות וכניסות ללא מדרגות ישירות מול האתר לפני ההגעה."
)


class FamilyBalanceRequest(BaseModel):
    """Input payload for POST /api/v1/trips/family-balance."""

    model_config = ConfigDict(extra="forbid")

    city: str = Field(..., min_length=2, max_length=80)
    age_groups: list[AgeGroup] = Field(..., min_length=1, max_length=12)
    needs_stroller_or_step_free: bool = False
    planned_activities: list[str] = Field(..., min_length=1, max_length=12)
    trip_date: Optional[str] = Field(default=None, description="Optional DD/MM/YYYY date")

    @field_validator("city")
    @classmethod
    def _strip_city(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("city must contain at least 2 non-space characters")
        return cleaned

    @field_validator("planned_activities")
    @classmethod
    def _clean_activities(cls, items: list[str]) -> list[str]:
        cleaned = [item.strip() for item in items if item and item.strip()]
        if not cleaned:
            raise ValueError("planned_activities must include at least one non-empty item")
        return cleaned[:12]

    @field_validator("trip_date")
    @classmethod
    def _validate_trip_date(cls, value: Optional[str]) -> Optional[str]:
        if value is None or not value.strip():
            return None
        cleaned = value.strip()
        datetime.strptime(cleaned, "%d/%m/%Y")
        return cleaned


class ActivityAccessibilityFlag(BaseModel):
    """Accessibility friction assessment for a single itinerary activity."""

    model_config = ConfigDict(extra="forbid")

    activity: str
    friction_level: FrictionLevel
    note_he: str
    step_free_alternative_he: Optional[str] = None


class FamilyBalanceResponse(BaseModel):
    """Output contract for mixed-age pacing, rest windows, and venue flags."""

    model_config = ConfigDict(extra="forbid")

    city: str
    recommended_max_walk_km: float = Field(..., ge=1.0, le=15.0)
    mandatory_rest_window: str
    pacing_score: int = Field(..., ge=0, le=100)
    activity_flags: list[ActivityAccessibilityFlag]
    family_checklist_he: list[str]
    disclaimer_he: str = FAMILY_BALANCER_DISCLAIMER_HE
