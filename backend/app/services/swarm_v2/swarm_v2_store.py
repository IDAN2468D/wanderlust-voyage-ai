"""SQLAlchemy models & repository for Telegram Super-Swarm V2 (Agents #41-#46).

SQLite & PostgreSQL compatible. Zero GPS cols (Agent #42), zero passport/PNR/card cols (Agent #43).
"""
import re
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Generator, Optional

from sqlalchemy import BigInteger, Boolean, Column, DateTime, Float, Integer, String, Text, UniqueConstraint
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.db.database import get_db_session, get_session_factory
from app.db.models import Base

_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_CARD_RE = re.compile(r"\b\d(?:[ -]?\d){12,18}\b")
_PASSPORT_RE = re.compile(r"(?i)\b(?:passport|דרכון)[:\s#-]*([A-Z0-9]{6,10})\b")
_PNR_RE = re.compile(r"(?i)\b(?:pnr|booking|locator|ref|הזמנה)[:\s#-]*([A-Z0-9]{6})\b")

def _utcnow() -> datetime:
    return datetime.now(timezone.utc)

def redact_pii(text: Optional[str], max_len: int = 2000) -> str:
    """Strip control chars and redact card, passport, and PNR tokens before storage/logging."""
    if not text:
        return ""
    return _PNR_RE.sub("[REDACTED_PNR]", _PASSPORT_RE.sub("[REDACTED_PASSPORT]", _CARD_RE.sub("[REDACTED_CARD]", _CTRL_RE.sub("", str(text)).strip())))[:max_len]

def _to_dict(row: Any) -> dict[str, Any]:
    return {c.name: getattr(row, c.name) for c in row.__table__.columns}

class SniperWatchModel(Base):
    __tablename__ = "sniper_watches"
    id = Column(Integer, primary_key=True, autoincrement=True)
    chat_id = Column(BigInteger, index=True, nullable=False)
    destination = Column(String(120), nullable=False)
    travel_month = Column(String(40), nullable=True)
    max_budget_usd = Column(Float, nullable=False)
    baseline_price_usd = Column(Float, nullable=False)
    last_price_usd = Column(Float, nullable=False)
    active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

class TripDiaryEntryModel(Base):
    __tablename__ = "trip_diary_entries"
    id = Column(Integer, primary_key=True, autoincrement=True)
    chat_id = Column(BigInteger, index=True, nullable=False)
    trip_id = Column(String(64), index=True, nullable=False)
    trip_title = Column(String(160), default="My Trip", nullable=False)
    entry_type = Column(String(24), default="note", nullable=False)
    caption_or_transcript = Column(Text, nullable=False)
    city = Column(String(120), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

class ShabbatReminderModel(Base):
    __tablename__ = "shabbat_reminders"
    __table_args__ = (UniqueConstraint("chat_id", "city", "candle_lighting_iso", name="uq_shabbat_chat_city_iso"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    chat_id = Column(BigInteger, index=True, nullable=False)
    city = Column(String(120), index=True, nullable=False)
    candle_lighting_iso = Column(String(64), nullable=False)
    reminded_at = Column(DateTime(timezone=True), nullable=True)
    active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

_SWARM_V2_MODELS = (SniperWatchModel, TripDiaryEntryModel, ShabbatReminderModel)

def ensure_swarm_v2_tables(bind: Optional[Engine] = None) -> None:
    """Create Swarm V2 tables lazily with checkfirst=True (no database.py edits needed)."""
    engine = bind if bind is not None else get_session_factory().kw.get("bind")
    if engine is None:
        with get_db_session() as db:
            engine = db.get_bind()
    for model in _SWARM_V2_MODELS:
        model.__table__.create(bind=engine, checkfirst=True)

@contextmanager
def _session() -> Generator[Session, None, None]:
    with get_db_session() as db:
        ensure_swarm_v2_tables(db.get_bind())
        yield db

def _find_by_id(db: Session, model: Any, row_id: int, chat_id: Optional[int] = None) -> Any:
    q = db.query(model).filter(model.id == row_id)
    return (q.filter(model.chat_id == chat_id) if chat_id is not None else q).first()

def _list_by_chat(model: Any, chat_id: int, active_only: bool = False) -> list[dict[str, Any]]:
    with _session() as db:
        q = db.query(model).filter(model.chat_id == chat_id)
        if active_only:
            q = q.filter(model.active.is_(True))
        return [_to_dict(r) for r in q.order_by(model.created_at.desc()).all()]

def create_sniper_watch(
    chat_id: int, destination: str, max_budget_usd: float, baseline_price_usd: float,
    travel_month: Optional[str] = None, last_price_usd: Optional[float] = None,
) -> dict[str, Any]:
    with _session() as db:
        base = float(baseline_price_usd)
        row = SniperWatchModel(
            chat_id=chat_id, destination=redact_pii(destination, 120),
            travel_month=redact_pii(travel_month, 40) or None,
            max_budget_usd=float(max_budget_usd), baseline_price_usd=base,
            last_price_usd=base if last_price_usd is None else float(last_price_usd), active=True,
        )
        db.add(row); db.commit(); db.refresh(row)
        return _to_dict(row)

def list_sniper_watches(chat_id: int, active_only: bool = False) -> list[dict[str, Any]]:
    return _list_by_chat(SniperWatchModel, chat_id, active_only)

def get_sniper_watch(watch_id: int, chat_id: Optional[int] = None) -> Optional[dict[str, Any]]:
    with _session() as db:
        row = _find_by_id(db, SniperWatchModel, watch_id, chat_id)
        return _to_dict(row) if row else None

def pause_sniper_watch(watch_id: int, chat_id: int) -> Optional[dict[str, Any]]:
    """Deactivate watch idempotently with strict chat_id ownership check."""
    with _session() as db:
        row = _find_by_id(db, SniperWatchModel, watch_id, chat_id)
        if not row:
            return None
        if row.active:
            row.active, row.updated_at = False, _utcnow()
            db.commit(); db.refresh(row)
        return _to_dict(row)

def update_sniper_watch_price(watch_id: int, new_price_usd: float, chat_id: Optional[int] = None) -> Optional[dict[str, Any]]:
    with _session() as db:
        row = _find_by_id(db, SniperWatchModel, watch_id, chat_id)
        if not row:
            return None
        row.last_price_usd, row.updated_at = float(new_price_usd), _utcnow()
        db.commit(); db.refresh(row)
        return _to_dict(row)

def add_diary_entry(
    chat_id: int, trip_id: str, entry_type: str, caption_or_transcript: str,
    trip_title: str = "My Trip", city: Optional[str] = None,
) -> dict[str, Any]:
    with _session() as db:
        row = TripDiaryEntryModel(
            chat_id=chat_id, trip_id=redact_pii(trip_id, 64),
            trip_title=redact_pii(trip_title, 160) or "My Trip",
            entry_type=redact_pii(entry_type, 24) or "note",
            caption_or_transcript=redact_pii(caption_or_transcript, 2000),
            city=redact_pii(city, 120) or None,
        )
        db.add(row); db.commit(); db.refresh(row)
        return _to_dict(row)

def list_diary_entries(chat_id: int, trip_id: Optional[str] = None) -> list[dict[str, Any]]:
    with _session() as db:
        q = db.query(TripDiaryEntryModel).filter(TripDiaryEntryModel.chat_id == chat_id)
        if trip_id:
            q = q.filter(TripDiaryEntryModel.trip_id == trip_id)
        return [_to_dict(r) for r in q.order_by(TripDiaryEntryModel.created_at.asc()).all()]

def list_diary_trips(chat_id: int) -> list[dict[str, Any]]:
    trips: dict[str, dict[str, Any]] = {}
    for e in list_diary_entries(chat_id):
        t = trips.setdefault(e["trip_id"], {"trip_id": e["trip_id"], "trip_title": e["trip_title"], "entry_count": 0, "cities": [], "latest_at": e["created_at"]})
        t["entry_count"] += 1; t["latest_at"] = e["created_at"]
        if e["city"] and e["city"] not in t["cities"]:
            t["cities"].append(e["city"])
    return list(trips.values())

def upsert_shabbat_reminder(chat_id: int, city: str, candle_lighting_iso: str, active: bool = True) -> dict[str, Any]:
    clean_city, clean_iso = redact_pii(city, 120), redact_pii(candle_lighting_iso, 64)
    with _session() as db:
        row = db.query(ShabbatReminderModel).filter(
            ShabbatReminderModel.chat_id == chat_id, ShabbatReminderModel.city == clean_city,
            ShabbatReminderModel.candle_lighting_iso == clean_iso,
        ).first()
        if row:
            row.active = active
        else:
            row = ShabbatReminderModel(chat_id=chat_id, city=clean_city, candle_lighting_iso=clean_iso, active=active)
            db.add(row)
        db.commit(); db.refresh(row)
        return _to_dict(row)

def list_shabbat_reminders(chat_id: int, active_only: bool = False) -> list[dict[str, Any]]:
    return _list_by_chat(ShabbatReminderModel, chat_id, active_only)

def mark_shabbat_reminded(reminder_id: int, chat_id: Optional[int] = None) -> Optional[dict[str, Any]]:
    with _session() as db:
        row = _find_by_id(db, ShabbatReminderModel, reminder_id, chat_id)
        if not row:
            return None
        row.reminded_at = _utcnow()
        db.commit(); db.refresh(row)
        return _to_dict(row)
