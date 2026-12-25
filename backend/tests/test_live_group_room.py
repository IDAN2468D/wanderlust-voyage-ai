"""Tests for Zero-Signup Live Group Trip Room & Activity Feed."""
import asyncio
import json
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.group_room_routes import router as room_router
from app.core.security import create_access_token
from app.db.database import get_session_factory, init_db
from app.db.models import Base, SavedTripModel, TripVoteModel
from app.db.room_models import GroupRoomModel, RoomActivityEventModel, SharedPackingItemModel  # noqa: F401
from app.services.group_room_service import _rate_buckets, room_event_bus


@pytest.fixture()
def room_client():
    """Isolated FastAPI app mounting only the room router against pytest SQLite DB."""
    init_db()
    factory = get_session_factory()
    Base.metadata.create_all(bind=factory().get_bind())
    _rate_buckets.clear()
    with factory() as db:
        if not db.query(SavedTripModel).filter(SavedTripModel.session_id == "sess_room_test").first():
            payload = {
                "duration_days": 5,
                "breakdown": {"flights": 600, "accommodation": 800, "activities": 200},
                "structured_days": [
                    {"day_number": 1, "date_formatted": "2026-10-15", "title": "Acropolis Walk"},
                    {"day_number": 2, "date_formatted": "2026-10-16", "title": "Plaka Food Tour"},
                ],
                "packing_checklist": [
                    {"item": "דרכונים", "category": "documents"},
                    {"item": "נעלי הליכה", "category": "clothing"},
                ],
            }
            db.add(SavedTripModel(
                session_id="sess_room_test", user_id="usr_owner_1", destination="Athens",
                start_date="2026-10-15", duration_days=5, total_budget=2500.0,
                plan_payload_json=json.dumps(payload, ensure_ascii=False),
            ))
            db.commit()
    app = FastAPI()
    app.include_router(room_router, prefix="/api")
    with patch(
        "app.services.group_room_service._fetch_frankfurter_rates",
        new=AsyncMock(return_value={"USD": 1.0, "ILS": 3.80, "EUR": 0.90, "GBP": 0.78}),
    ):
        yield TestClient(app)


def _auth_header(user_id: str) -> dict:
    tok = create_access_token({"sub": f"{user_id}@test.local", "user_id": user_id, "role": "user"})
    return {"Authorization": f"Bearer {tok}"}


def test_create_snapshot_multi_currency_and_zero_signup(room_client: TestClient):
    res = room_client.post(
        "/api/v1/rooms", json={"session_id": "sess_room_test", "travelers_count": 4},
        headers=_auth_header("usr_owner_1"),
    )
    assert res.status_code == 201, res.text
    created = res.json()
    assert created["share_path"] == f"/room/{created['token']}"
    assert created["destination"] == "Athens"

    token = created["token"]
    snap_ils = room_client.get(f"/api/v1/rooms/{token}?currency=ILS")
    assert snap_ils.status_code == 200
    data_ils = snap_ils.json()
    assert data_ils["start_date_display"] == "15/10/2026"
    assert data_ils["itinerary_days"][0]["date_formatted"] == "15/10/2026"
    assert len(data_ils["packing_items"]) == 2
    assert data_ils["activity_feed"][0]["event_type"] == "room_created"

    data_usd = room_client.get(f"/api/v1/rooms/{token}?currency=USD").json()
    assert data_usd["currency"] == "USD"
    assert data_ils["split_summary"]["per_person_average"] == pytest.approx(
        data_usd["split_summary"]["per_person_average"] * 3.80, rel=0.02
    )


def test_guest_vote_packing_toggle_and_feed_ordering(room_client: TestClient):
    token = room_client.post(
        "/api/v1/rooms", json={"session_id": "sess_room_test", "travelers_count": 2},
        headers=_auth_header("usr_owner_1"),
    ).json()["token"]
    item_id = room_client.get(f"/api/v1/rooms/{token}").json()["packing_items"][0]["item_id"]

    vote_res = room_client.post(
        f"/api/v1/rooms/{token}/vote",
        json={"guest_name": "דני", "item_type": "day", "item_id": "day_1", "item_label": "Acropolis Walk", "vote": 1},
    )
    assert vote_res.status_code == 201, vote_res.text
    assert "דני" in vote_res.json()["event"]["summary"]

    pack_res = room_client.patch(
        f"/api/v1/rooms/{token}/packing/{item_id}", json={"guest_name": "נועה", "is_checked": True},
    )
    assert pack_res.status_code == 200, pack_res.text
    assert pack_res.json()["item"]["is_checked"] is True
    assert pack_res.json()["item"]["updated_by"] == "נועה"

    feed = room_client.get(f"/api/v1/rooms/{token}/feed").json()["events"]
    assert [e["event_type"] for e in feed] == ["packing_toggle", "vote", "room_created"]
    with get_session_factory()() as db:
        assert db.query(TripVoteModel).filter(TripVoteModel.voter_name == "דני").count() >= 1


def test_revoke_permissions_and_gone_responses(room_client: TestClient):
    token = room_client.post(
        "/api/v1/rooms", json={"session_id": "sess_room_test", "travelers_count": 2},
        headers=_auth_header("usr_owner_1"),
    ).json()["token"]
    item_id = room_client.get(f"/api/v1/rooms/{token}").json()["packing_items"][0]["item_id"]

    assert room_client.delete(f"/api/v1/rooms/{token}", headers=_auth_header("usr_other")).status_code == 403
    assert room_client.delete(f"/api/v1/rooms/{token}", headers=_auth_header("usr_owner_1")).json()["is_revoked"] is True

    assert room_client.get(f"/api/v1/rooms/{token}").status_code == 410
    assert room_client.get(f"/api/v1/rooms/{token}/feed").status_code == 410
    assert room_client.get(f"/api/v1/rooms/{token}/events").status_code == 410
    assert room_client.post(
        f"/api/v1/rooms/{token}/vote",
        json={"guest_name": "דני", "item_type": "day", "item_id": "day_1", "vote": 1},
    ).status_code == 410
    assert room_client.patch(
        f"/api/v1/rooms/{token}/packing/{item_id}", json={"guest_name": "דני", "is_checked": True},
    ).status_code == 410
    assert room_client.get("/api/v1/rooms/nonexistent-token-xyz").status_code == 404


def test_sse_event_bus_delivery(room_client: TestClient):
    token = room_client.post(
        "/api/v1/rooms", json={"session_id": "sess_room_test", "travelers_count": 2},
        headers=_auth_header("usr_owner_1"),
    ).json()["token"]
    queue = room_event_bus.subscribe(token)
    try:
        res = room_client.post(
            f"/api/v1/rooms/{token}/vote",
            json={"guest_name": "מיכל", "item_type": "activity", "item_id": "act_1", "vote": -1},
        )
        assert res.status_code == 201
        delivered = asyncio.run(asyncio.wait_for(queue.get(), timeout=1.0))
        assert delivered["event_type"] == "vote"
        assert delivered["actor_name"] == "מיכל"
        assert delivered["payload"]["vote"] == -1
    finally:
        room_event_bus.unsubscribe(token, queue)
