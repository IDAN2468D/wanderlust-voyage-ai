# Proposal: Zero-Signup Live Group Trip Room & Activity Feed

## Why
Group and family travel planning breaks down across scattered WhatsApp/Telegram threads because companions rarely want to create accounts just to vote on a hotel or check off a packing item. Upgrading Wanderlust Voyage AI's existing `TripVoteModel` and `group_split_agent` into a Zero-Signup Live Group Trip Room with a real-time Activity Feed turns a static itinerary into a collaborative live trip hub.

## What Changes
- Add signed, revocable guest-invite tokens (`GroupRoomModel`, `RoomActivityEventModel`, `SharedPackingItemModel`) in `backend/app/db/models.py` so companions can join via a single share link (`/room/[token]`) with only a display name (no password or signup).
- Add `backend/app/services/group_room_service.py` (`<= 200 LOC`) managing guest sessions, stop voting, stop proposals, shared packing checklist toggles, and a live Activity Feed ("who changed what and when").
- Expose FastAPI endpoints (`/api/v1/rooms/*`) plus an SSE live event stream (`GET /api/v1/rooms/{token}/events`) that broadcasts votes, checklist updates, and budget-split recalculations in real time.
- Build a modular Liquid Glass 4.0 Pro frontend page (`frontend/app/room/[token]/page.tsx`) and components (`RoomActivityFeed.tsx`, `SharedPackingList.tsx`, each `<= 200 LOC`) with full Hebrew RTL, `DD/MM/YYYY` timestamps, and `USD/EUR/ILS` expense-split badges.

### Scope Boundaries
- **In Scope:** Shareable guest-token trip rooms, display-name-only guest access, live SSE activity feed, stop voting & suggestions, shared packing checklist, budget-split integration, and Hebrew RTL/English LTR parity.
- **Out of Scope:** Full WebRTC voice/video calls, payment collection between friends, or replacing the authenticated owner's JWT permissions.

## Capabilities

### New Capabilities
- `live-group-trip-room`: Shareable zero-signup collaborative trip room with real-time SSE activity feed, companion voting, and shared packing checklist.

### Modified Capabilities
- `group-split-and-voting`: Connect existing `TripVoteModel` and `group_split_tools.py` to guest-accessible room tokens and live SSE updates.

## Impact
- **Backend:** New SQLAlchemy models (`GroupRoomModel`, `RoomActivityEventModel`, `SharedPackingItemModel`), `group_room_service.py`, FastAPI room router with SSE pub/sub, and Pydantic schemas.
- **Frontend:** New Next.js route `frontend/app/room/[token]/page.tsx`, Zod schemas (`groupRoomSchemas.ts`), and modular Liquid Glass RTL components (`<= 200 LOC`).
- **Localization & Currencies:** Native Hebrew RTL feed entries, `DD/MM/YYYY` dates, and per-person split totals in `USD ($)`, `EUR (€)`, or `ILS (₪)`.
