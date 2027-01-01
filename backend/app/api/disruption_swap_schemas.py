"""Pydantic v2 contracts for Live Disruption Proactive Auto-Swapper (Agent #51)."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

TriggerType = Literal["HEAVY_RAIN", "EXTREME_HEAT", "TRANSIT_STRIKE", "NONE"]
SeverityLevel = Literal["LOW", "MEDIUM", "HIGH"]
SwapStatus = Literal["pending_hitl", "approved", "dismissed", "no_action_needed"]

DISRUPTION_DISCLAIMER_HE = (
    "המלצה תפעולית אינפורמטיבית בלבד — יש לוודא שעות פתיחה ומזג אוויר עדכני לפני יציאה. "
    "המסלול אינו משתנה ללא אישור ידני (HITL)."
)


class DisruptionCheckRequest(BaseModel):
    """Input payload for POST /api/v1/disruptions/evaluate-swap."""

    model_config = ConfigDict(extra="forbid")

    trip_id: str = Field(..., min_length=1, max_length=80)
    city: str = Field(..., min_length=2, max_length=80)
    target_date: str = Field(..., pattern=r"^\d{2}/\d{2}/\d{4}$")  # DD/MM/YYYY
    planned_activity: str = Field(..., min_length=2, max_length=160)
    is_outdoor: bool = True
    shabbat_observant: bool = False
    max_delta_ils: float = Field(default=150.0, ge=0.0)
    owner_id: Optional[str] = Field(default=None, max_length=64)
    rain_probability_override: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    temp_c_override: Optional[float] = Field(default=None, ge=-30.0, le=60.0)
    strike_override: Optional[bool] = None


class SwapProposal(BaseModel):
    """HITL swap proposal persisted before any itinerary mutation."""

    model_config = ConfigDict(extra="forbid")

    swap_id: str
    trip_id: str
    city: str
    target_date: str
    trigger_type: TriggerType
    severity: SeverityLevel
    reason_he: str
    original_activity: str
    proposed_activity: str
    proposed_indoor: bool
    cost_delta_ils: float
    shabbat_safe: bool = True
    status: SwapStatus
    fallback_used: bool = False
    owner_id: Optional[str] = None
    idempotent_replay: bool = False
    disclaimer_he: str = DISRUPTION_DISCLAIMER_HE


class SwapConfirmationRequest(BaseModel):
    """Explicit HITL confirmation payload for POST /api/v1/disruptions/confirm-swap/{swap_id}."""

    model_config = ConfigDict(extra="forbid")

    decision: Literal["approve", "dismiss"] = "approve"
    actor_id: Optional[str] = Field(default=None, max_length=64)


class SwapConfirmationResponse(BaseModel):
    """Idempotent HITL resolution result."""

    model_config = ConfigDict(extra="forbid")

    swap_id: str
    trip_id: str
    status: SwapStatus
    applied_to_itinerary: bool
    idempotent_replay: bool
    message_he: str
    proposal: SwapProposal


class ActiveScanResponse(BaseModel):
    """CronJob summary payload for POST /api/v1/disruptions/scan-active."""

    model_config = ConfigDict(extra="forbid")

    scanned_trips: int
    proposals_created: int
    fallback_used: bool = True
    run_date: str
