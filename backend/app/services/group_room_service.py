"""Service layer for Zero-Signup Live Group Trip Room & Activity Feed."""
import asyncio
import json
import secrets
import time
import uuid
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Any, Deque, Dict, List, Optional, Set, Tuple
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.api.group_room_schemas import CreateRoomRequest, CreateRoomResponse, GuestVoteRequest, PackingItemResponse, PackingItemToggleRequest, RoomActivityEvent, RoomCurrency, RoomItineraryDay, RoomPerPersonShare, RoomSnapshotResponse, RoomSplitSummary, RoomVoteSummary
from app.db.models import SavedTripModel, TripVoteModel
from app.db.room_models import GroupRoomModel, RoomActivityEventModel, SharedPackingItemModel, ensure_room_tables
from app.tools.budget_tools import EXCHANGE_RATES, _fetch_frankfurter_rates
from app.tools.group_split_tools import compute_group_cost_split

DEFAULT_PACKING: List[Tuple[str, str]] = [("דרכונים בתוקף + ביטוח נסיעות", "documents"), ("מטען נייד ומתאם לחשמל", "electronics"), ("תרופות אישיות וערכת עזרה ראשונה", "health"), ("בגדים מותאמים למזג האוויר", "clothing"), ("כרטיסי טיסה ואישורי מלון שמורים", "documents")]


class RoomEventBus:
    """In-process asyncio.Queue pub/sub keyed by room_token (swappable for Redis later)."""

    def __init__(self) -> None:
        self._subs: Dict[str, Set[asyncio.Queue]] = defaultdict(set)

    def subscribe(self, room_token: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=100)
        self._subs[room_token].add(q)
        return q

    def unsubscribe(self, room_token: str, q: asyncio.Queue) -> None:
        subs = self._subs.get(room_token)
        if subs:
            subs.discard(q)
            if not subs:
                self._subs.pop(room_token, None)

    def publish(self, room_token: str, event: Dict[str, Any]) -> int:
        delivered = 0
        for q in list(self._subs.get(room_token, ())):
            try:
                q.put_nowait(event)
                delivered += 1
            except asyncio.QueueFull:
                try:
                    q.get_nowait()
                    q.put_nowait(event)
                    delivered += 1
                except asyncio.QueueEmpty:
                    pass
        return delivered


room_event_bus = RoomEventBus()
_rate_buckets: Dict[str, Deque[float]] = defaultdict(deque)
_fx_cache: Tuple[float, Dict[str, float], str] = (0.0, dict(EXCHANGE_RATES), "deterministic_fallback")
_utcnow = lambda: datetime.now(timezone.utc)  # noqa: E731
_as_utc = lambda dt: _utcnow() if dt is None else (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc))  # noqa: E731
format_il_datetime = lambda dt: _as_utc(dt).strftime("%d/%m/%Y %H:%M")  # noqa: E731
format_il_date = lambda v: (lambda r: f"{r[8:10]}/{r[5:7]}/{r[0:4]}" if len(r) >= 10 and r[4] == "-" and r[7] == "-" else r)(str(v or "").strip())  # noqa: E731


def check_write_rate_limit(key: str, max_calls: int = 30, window_seconds: int = 60) -> None:
    now, bucket = time.monotonic(), _rate_buckets[key]
    while bucket and now - bucket[0] > window_seconds:
        bucket.popleft()
    if len(bucket) >= max_calls:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="בוצעו יותר מדי פעולות בזמן קצר")
    bucket.append(now)


async def resolve_fx_rates() -> Tuple[Dict[str, float], str]:
    global _fx_cache
    ts, cached, source = _fx_cache
    if ts > 0 and time.monotonic() - ts < 600:
        return cached, source
    live = await _fetch_frankfurter_rates("USD")
    _fx_cache = (time.monotonic(), live, "frankfurter") if live else (time.monotonic(), dict(EXCHANGE_RATES), "deterministic_fallback")
    return _fx_cache[1], _fx_cache[2]


def _json_dict(raw: Optional[str]) -> Dict[str, Any]:
    try:
        parsed = json.loads(raw or "{}")
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        return {}


def _ev_dto(r: RoomActivityEventModel) -> RoomActivityEvent:
    return RoomActivityEvent(event_id=r.event_id, room_token=r.room_token, event_type=r.event_type, actor_name=r.actor_name, summary=r.summary, payload=_json_dict(r.payload_json), created_at_iso=_as_utc(r.created_at).isoformat(), created_at_display=format_il_datetime(r.created_at))


def _append_event(db: Session, room: GroupRoomModel, ev_type: str, actor: str, summary: str, payload: Optional[Dict[str, Any]] = None) -> RoomActivityEvent:
    row = RoomActivityEventModel(event_id=f"evt_{uuid.uuid4().hex[:12]}", room_token=room.token, session_id=room.session_id, event_type=ev_type, actor_name=actor.strip()[:80], summary=summary, payload_json=json.dumps(payload or {}, ensure_ascii=False), created_at=_utcnow())
    db.add(row)
    db.commit()
    db.refresh(row)
    ev = _ev_dto(row)
    room_event_bus.publish(room.token, ev.model_dump())
    return ev


def create_room(db: Session, payload: CreateRoomRequest, owner_user_id: Optional[str]) -> CreateRoomResponse:
    ensure_room_tables(db.get_bind())
    trip = db.query(SavedTripModel).filter(SavedTripModel.session_id == payload.session_id).first()
    dest = (payload.destination or (trip.destination if trip else "") or "Trip").strip()
    token = secrets.token_urlsafe(24)
    exp = _utcnow() + timedelta(days=payload.expires_in_days) if payload.expires_in_days else None
    room = GroupRoomModel(token=token, session_id=payload.session_id, owner_user_id=owner_user_id, title=(payload.title or f"טיול משותף: {dest}").strip(), destination=dest, travelers_count=payload.travelers_count, is_revoked=False, expires_at=exp, created_at=_utcnow())
    db.add(room)
    trip_items = _json_dict(trip.plan_payload_json if trip else None).get("packing_checklist") or []
    seeds = [(i.label, i.category, i.assigned_to) for i in (payload.packing_items or [])] or [(str(x.get("item") or x.get("label") or x), str(x.get("category", "general")), None) for x in trip_items[:8] if x] or [(lbl, cat, None) for lbl, cat in DEFAULT_PACKING]
    for lbl, cat, assignee in seeds:
        db.add(SharedPackingItemModel(item_id=f"pk_{uuid.uuid4().hex[:8]}", room_token=token, label=lbl.strip()[:200], category=cat.strip()[:64] or "general", assigned_to=assignee))
    db.commit()
    db.refresh(room)
    _append_event(db, room, "room_created", "מארגן הטיול", f"חדר הטיול המשותף עבור {dest} נפתח")
    return CreateRoomResponse(token=token, share_path=f"/room/{token}", session_id=room.session_id, title=room.title, destination=room.destination, travelers_count=room.travelers_count, created_at_display=format_il_datetime(room.created_at), expires_at_display=format_il_datetime(room.expires_at) if room.expires_at else None)


def get_active_room(db: Session, token: str) -> GroupRoomModel:
    ensure_room_tables(db.get_bind())
    room = db.query(GroupRoomModel).filter(GroupRoomModel.token == token).first()
    if not room:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="חדר הטיול לא נמצא")
    if room.is_revoked or (room.expires_at and _as_utc(room.expires_at) < _utcnow()):
        raise HTTPException(status_code=status.HTTP_410_GONE, detail="קישור השיתוף בוטל או פג תוקפו")
    return room


def revoke_room(db: Session, token: str, requester_user_id: Optional[str]) -> Dict[str, Any]:
    room = get_active_room(db, token)
    if room.owner_user_id and room.owner_user_id != "guest_user" and requester_user_id != room.owner_user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="רק מארגן הטיול יכול לבטל את הקישור")
    room.is_revoked, room.revoked_at = True, _utcnow()
    db.commit()
    return {"token": token, "is_revoked": True, "event": _append_event(db, room, "room_revoked", "מארגן הטיול", "קישור השיתוף בוטל על ידי מארגן הטיול").model_dump()}


def get_feed_since(db: Session, token: str, since_iso: Optional[str] = None) -> List[RoomActivityEvent]:
    get_active_room(db, token)
    q = db.query(RoomActivityEventModel).filter(RoomActivityEventModel.room_token == token)
    if since_iso:
        try:
            q = q.filter(RoomActivityEventModel.created_at > _as_utc(datetime.fromisoformat(since_iso.replace("Z", "+00:00"))))
        except ValueError:
            pass
    return [_ev_dto(r) for r in q.order_by(RoomActivityEventModel.created_at.desc(), RoomActivityEventModel.id.desc()).limit(60).all()]


def _build_split(trip: Optional[SavedTripModel], travelers: int, currency: RoomCurrency, fx: Dict[str, float], source: str) -> RoomSplitSummary:
    data = _json_dict(trip.plan_payload_json if trip else None)
    bd = data.get("breakdown") or {}
    raw = json.loads(compute_group_cost_split(travelers=travelers, flight_cost_per_trip=float(bd.get("flights") or 550.0), hotel_cost_total=float(bd.get("accommodation") or 700.0), activities_cost_total=float(bd.get("activities") or 150.0), duration_days=int(trip.duration_days if trip else (data.get("duration_days") or 7)), fx_ils_rate=fx["ILS"], fx_eur_rate=fx["EUR"]))
    rate, total = fx.get(currency, 1.0), round(float(raw["group_total_usd"]) * fx.get(currency, 1.0), 2)
    people = [RoomPerPersonShare(name=p["name"], age_group=p["age_group"], share_pct=p["share_pct"], share_amount=round(float(p["share_usd"]) * rate, 2), share_usd=p["share_usd"], share_ils=p["share_ils"], share_eur=p["share_eur"]) for p in raw.get("per_person", [])]
    return RoomSplitSummary(travelers_count=raw["travelers_count"], rooms_needed=raw["rooms_needed"], currency=currency, rates_source=source, fx_rates=fx, group_total=total, per_person_average=round(total / max(1, raw["travelers_count"]), 2), per_person=people)


async def get_room_snapshot(db: Session, token: str, currency: RoomCurrency = "ILS") -> RoomSnapshotResponse:
    room = get_active_room(db, token)
    trip = db.query(SavedTripModel).filter(SavedTripModel.session_id == room.session_id).first()
    fx, src = await resolve_fx_rates()
    days = [RoomItineraryDay(day_number=int(d.get("day_number", i + 1)), date_formatted=format_il_date(d.get("date_formatted")) or f"יום {i + 1}", title=str(d.get("title") or f"יום {i + 1}"), summary=d.get("summary")) for i, d in enumerate((_json_dict(trip.plan_payload_json if trip else None).get("structured_days") or [])[:21])]
    votes = db.query(TripVoteModel).filter(TripVoteModel.session_id == room.session_id).order_by(TripVoteModel.id.desc()).all()
    packing = db.query(SharedPackingItemModel).filter(SharedPackingItemModel.room_token == token).order_by(SharedPackingItemModel.id.asc()).all()
    events = db.query(RoomActivityEventModel).filter(RoomActivityEventModel.room_token == token).order_by(RoomActivityEventModel.created_at.desc(), RoomActivityEventModel.id.desc()).limit(60).all()
    return RoomSnapshotResponse(token=room.token, session_id=room.session_id, title=room.title, destination=room.destination, start_date_display=format_il_date(trip.start_date) if trip and trip.start_date else None, duration_days=trip.duration_days if trip else max(1, len(days)), travelers_count=room.travelers_count, is_revoked=room.is_revoked, created_at_display=format_il_datetime(room.created_at), currency=currency, fx_rates=fx, itinerary_days=days, votes=[RoomVoteSummary(voter_name=v.voter_name, item_type=v.item_type, item_id=v.item_id, vote=v.vote, comment=v.comment, created_at_display=format_il_datetime(v.created_at)) for v in votes], packing_items=[PackingItemResponse(item_id=p.item_id, label=p.label, category=p.category, is_checked=p.is_checked, assigned_to=p.assigned_to, updated_by=p.updated_by, updated_at_display=format_il_datetime(p.updated_at)) for p in packing], activity_feed=[_ev_dto(e) for e in events], split_summary=_build_split(trip, room.travelers_count, currency, fx, src))


def record_guest_vote(db: Session, token: str, payload: GuestVoteRequest) -> Dict[str, Any]:
    room, guest = get_active_room(db, token), payload.guest_name.strip()
    row = TripVoteModel(session_id=room.session_id, voter_name=guest, item_type=payload.item_type, item_id=payload.item_id.strip(), vote=payload.vote, comment=payload.comment)
    db.add(row)
    db.commit()
    db.refresh(row)
    ev = _append_event(db, room, "vote", guest, f"{guest} הצביע/ה {'בעד' if payload.vote == 1 else 'נגד'} עבור {payload.item_label or payload.item_id}", {"item_type": payload.item_type, "item_id": payload.item_id, "vote": payload.vote})
    return {"vote": RoomVoteSummary(voter_name=row.voter_name, item_type=row.item_type, item_id=row.item_id, vote=row.vote, comment=row.comment, created_at_display=format_il_datetime(row.created_at)).model_dump(), "event": ev.model_dump()}


def toggle_packing_item(db: Session, token: str, item_id: str, payload: PackingItemToggleRequest) -> Dict[str, Any]:
    room, guest = get_active_room(db, token), payload.guest_name.strip()
    item = db.query(SharedPackingItemModel).filter(SharedPackingItemModel.room_token == token, SharedPackingItemModel.item_id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="פריט הציוד לא נמצא")
    item.is_checked, item.updated_by, item.updated_at = payload.is_checked, guest, _utcnow()
    if payload.assigned_to is not None:
        item.assigned_to = payload.assigned_to.strip()[:128] or None
    db.commit()
    db.refresh(item)
    ev = _append_event(db, room, "packing_toggle", guest, f"{guest} {'סימן/ה כנארז' if item.is_checked else 'ביטל/ה סימון'}: {item.label}", {"item_id": item.item_id, "is_checked": item.is_checked})
    return {"item": PackingItemResponse(item_id=item.item_id, label=item.label, category=item.category, is_checked=item.is_checked, assigned_to=item.assigned_to, updated_by=item.updated_by, updated_at_display=format_il_datetime(item.updated_at)).model_dump(), "event": ev.model_dump()}
