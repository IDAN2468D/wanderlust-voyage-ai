"""
SQLAlchemy ORM models for Zero-Signup Live Group Trip Room & Activity Feed.
Portable across both PostgreSQL (Render) and SQLite (local/tests).
"""
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text
from sqlalchemy.engine import Engine

from app.db.models import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class GroupRoomModel(Base):
    __tablename__ = "group_rooms"

    token = Column(String(64), primary_key=True, index=True)
    session_id = Column(String(128), index=True, nullable=False)
    owner_user_id = Column(String(64), index=True, nullable=True)
    title = Column(String(255), default="", nullable=False)
    destination = Column(String(255), default="", nullable=False)
    travelers_count = Column(Integer, default=2, nullable=False)
    is_revoked = Column(Boolean, default=False, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)


class RoomActivityEventModel(Base):
    __tablename__ = "room_activity_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String(64), unique=True, index=True, nullable=False)
    room_token = Column(String(64), index=True, nullable=False)
    session_id = Column(String(128), index=True, nullable=False)
    event_type = Column(String(48), nullable=False)
    actor_name = Column(String(128), nullable=False)
    summary = Column(Text, nullable=False)
    payload_json = Column(Text, default="{}", nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)


class SharedPackingItemModel(Base):
    __tablename__ = "shared_packing_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    item_id = Column(String(64), unique=True, index=True, nullable=False)
    room_token = Column(String(64), index=True, nullable=False)
    label = Column(String(255), nullable=False)
    category = Column(String(64), default="general", nullable=False)
    is_checked = Column(Boolean, default=False, nullable=False)
    assigned_to = Column(String(128), nullable=True)
    updated_by = Column(String(128), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)


def ensure_room_tables(bind: Engine) -> None:
    """Create room tables idempotently if not yet created by metadata bootstrap."""
    for model in (GroupRoomModel, RoomActivityEventModel, SharedPackingItemModel):
        model.__table__.create(bind=bind, checkfirst=True)
