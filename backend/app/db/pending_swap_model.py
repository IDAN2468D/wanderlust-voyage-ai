"""SQLAlchemy persistence model for pending HITL disruption swaps (Agent #51, zero PII)."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, String

from app.db.database import Base


class PendingSwapModel(Base):
    """Stores pending/resolved indoor swap proposals strictly without PII."""

    __tablename__ = "pending_disruption_swaps"

    swap_id = Column(String(48), primary_key=True, index=True)
    trip_id = Column(String(80), nullable=False, index=True)
    owner_id = Column(String(64), nullable=True, index=True)
    city = Column(String(80), nullable=False)
    target_date = Column(String(16), nullable=False)  # DD/MM/YYYY
    trigger_type = Column(String(24), nullable=False)
    severity = Column(String(16), nullable=False)
    reason_he = Column(String(500), nullable=False)
    original_activity = Column(String(200), nullable=False)
    proposed_activity = Column(String(200), nullable=False)
    proposed_indoor = Column(Boolean, nullable=False, default=True)
    cost_delta_ils = Column(Float, nullable=False, default=0.0)
    shabbat_safe = Column(Boolean, nullable=False, default=True)
    status = Column(String(24), nullable=False, default="pending_hitl")
    fallback_used = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    resolved_at = Column(DateTime, nullable=True)
