"""
FastAPI Router for Zero-Signup Live Group Trip Room & Activity Feed (`/api/v1/rooms/*`).
"""
import asyncio
import json
from datetime import datetime, timezone
from typing import Any, AsyncGenerator, Dict, Optional

from fastapi import APIRouter, Depends, Query, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.group_room_schemas import (
    CreateRoomRequest,
    CreateRoomResponse,
    GuestVoteRequest,
    PackingItemToggleRequest,
    RoomCurrency,
    RoomFeedResponse,
    RoomSnapshotResponse,
)
from app.core.security import get_current_user
from app.db.database import get_db
from app.services.group_room_service import (
    check_write_rate_limit,
    create_room,
    get_active_room,
    get_feed_since,
    get_room_snapshot,
    record_guest_vote,
    revoke_room,
    room_event_bus,
    toggle_packing_item,
)

router = APIRouter(prefix="/v1/rooms", tags=["Live Group Trip Room"])


def _client_key(request: Request, token: str) -> str:
    ip = request.client.host if request.client else "unknown"
    return f"{token}:{ip}"


@router.post("", response_model=CreateRoomResponse, status_code=status.HTTP_201_CREATED)
async def create_room_endpoint(
    payload: CreateRoomRequest,
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Create a revocable zero-signup share link for a trip session."""
    return create_room(db, payload, owner_user_id=current_user.get("user_id"))


@router.get("/{token}", response_model=RoomSnapshotResponse, status_code=status.HTTP_200_OK)
async def get_room_endpoint(
    token: str,
    currency: RoomCurrency = Query(default="ILS"),
    db: Session = Depends(get_db),
):
    """Fetch full collaborative room snapshot without requiring login or JWT."""
    return await get_room_snapshot(db, token, currency=currency)


@router.delete("/{token}", status_code=status.HTTP_200_OK)
async def revoke_room_endpoint(
    token: str,
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Revoke a share link so subsequent guest access returns HTTP 410."""
    return revoke_room(db, token, requester_user_id=current_user.get("user_id"))


@router.get("/{token}/feed", response_model=RoomFeedResponse, status_code=status.HTTP_200_OK)
async def get_room_feed_endpoint(
    token: str,
    since: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    """Polling fallback returning room activity events (optionally newer than `since` ISO timestamp)."""
    events = get_feed_since(db, token, since_iso=since)
    return RoomFeedResponse(
        events=events,
        total=len(events),
        server_time_iso=datetime.now(timezone.utc).isoformat(),
    )


@router.post("/{token}/vote", status_code=status.HTTP_201_CREATED)
async def cast_room_vote_endpoint(
    token: str,
    payload: GuestVoteRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Persist a companion vote (no login required) and broadcast via SSE."""
    check_write_rate_limit(_client_key(request, token))
    return record_guest_vote(db, token, payload)


@router.patch("/{token}/packing/{item_id}", status_code=status.HTTP_200_OK)
async def toggle_room_packing_endpoint(
    token: str,
    item_id: str,
    payload: PackingItemToggleRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Toggle a shared packing checklist item and broadcast via SSE."""
    check_write_rate_limit(_client_key(request, token))
    return toggle_packing_item(db, token, item_id, payload)


@router.get("/{token}/events", status_code=status.HTTP_200_OK)
async def stream_room_events_endpoint(
    token: str,
    request: Request,
    db: Session = Depends(get_db),
):
    """Stream real-time room activity updates over Server-Sent Events (SSE)."""
    get_active_room(db, token)
    queue = room_event_bus.subscribe(token)

    async def event_generator() -> AsyncGenerator[str, None]:
        try:
            connected = json.dumps({"type": "connected", "room_token": token})
            yield f"event: connected\ndata: {connected}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=20.0)
                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                    if event.get("event_type") == "room_revoked":
                        break
                except asyncio.TimeoutError:
                    yield ": heartbeat\n\n"
        finally:
            room_event_bus.unsubscribe(token, queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
