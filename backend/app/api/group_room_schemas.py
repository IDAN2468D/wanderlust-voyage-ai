"""
Pydantic contracts for Zero-Signup Live Group Trip Room & Activity Feed API.
"""
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

RoomCurrency = Literal["USD", "EUR", "ILS"]
VoteItemType = Literal["flight", "hotel", "activity", "day", "proposal"]


class PackingItemSeed(BaseModel):
    label: str = Field(..., min_length=1, max_length=200)
    category: str = Field(default="general", max_length=64)
    assigned_to: Optional[str] = Field(default=None, max_length=128)


class CreateRoomRequest(BaseModel):
    session_id: str = Field(..., min_length=2, max_length=128)
    title: Optional[str] = Field(default=None, max_length=255)
    destination: Optional[str] = Field(default=None, max_length=255)
    travelers_count: int = Field(default=2, ge=1, le=30)
    expires_in_days: Optional[int] = Field(default=30, ge=1, le=365)
    packing_items: Optional[List[PackingItemSeed]] = None


class CreateRoomResponse(BaseModel):
    token: str
    share_path: str
    session_id: str
    title: str
    destination: str
    travelers_count: int
    created_at_display: str
    expires_at_display: Optional[str] = None


class GuestVoteRequest(BaseModel):
    guest_name: str = Field(..., min_length=1, max_length=80)
    guest_id: Optional[str] = Field(default=None, max_length=64)
    item_type: VoteItemType = Field(default="activity")
    item_id: str = Field(..., min_length=1, max_length=128)
    item_label: Optional[str] = Field(default=None, max_length=160)
    vote: Literal[-1, 1] = Field(default=1)
    comment: Optional[str] = Field(default=None, max_length=400)


class PackingItemToggleRequest(BaseModel):
    guest_name: str = Field(..., min_length=1, max_length=80)
    is_checked: bool
    assigned_to: Optional[str] = Field(default=None, max_length=128)


class PackingItemResponse(BaseModel):
    item_id: str
    label: str
    category: str
    is_checked: bool
    assigned_to: Optional[str] = None
    updated_by: Optional[str] = None
    updated_at_display: str


class RoomActivityEvent(BaseModel):
    event_id: str
    room_token: str
    event_type: str
    actor_name: str
    summary: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    created_at_iso: str
    created_at_display: str


class RoomVoteSummary(BaseModel):
    voter_name: str
    item_type: str
    item_id: str
    vote: int
    comment: Optional[str] = None
    created_at_display: str


class RoomItineraryDay(BaseModel):
    day_number: int
    date_formatted: str
    title: str
    summary: Optional[str] = None


class RoomPerPersonShare(BaseModel):
    name: str
    age_group: str = "adult"
    share_pct: float
    share_amount: float
    share_usd: float
    share_ils: float
    share_eur: float


class RoomSplitSummary(BaseModel):
    travelers_count: int
    rooms_needed: int
    currency: RoomCurrency
    rates_source: str
    fx_rates: Dict[str, float]
    group_total: float
    per_person_average: float
    per_person: List[RoomPerPersonShare] = Field(default_factory=list)


class RoomSnapshotResponse(BaseModel):
    token: str
    session_id: str
    title: str
    destination: str
    start_date_display: Optional[str] = None
    duration_days: int
    travelers_count: int
    is_revoked: bool
    created_at_display: str
    currency: RoomCurrency
    fx_rates: Dict[str, float]
    itinerary_days: List[RoomItineraryDay] = Field(default_factory=list)
    votes: List[RoomVoteSummary] = Field(default_factory=list)
    packing_items: List[PackingItemResponse] = Field(default_factory=list)
    activity_feed: List[RoomActivityEvent] = Field(default_factory=list)
    split_summary: RoomSplitSummary
    poll_interval_seconds: int = 10


class RoomFeedResponse(BaseModel):
    events: List[RoomActivityEvent]
    total: int
    server_time_iso: str
