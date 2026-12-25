# Tasks: Zero-Signup Live Group Trip Room & Activity Feed

## 1. Database Models & Schemas
- [x] 1.1 Add `GroupRoomModel`, `RoomActivityEventModel`, and `SharedPackingItemModel` to `backend/app/db/models.py` (with SQLite + PostgreSQL compatibility). *(Models created in `backend/app/db/room_models.py`; awaiting re-export in `backend/app/db/models.py` by `@integrator`.)*
- [x] 1.2 Define Pydantic schemas (`CreateRoomResponse`, `RoomSnapshotResponse`, `GuestVoteRequest`, `PackingItemToggleRequest`, `RoomActivityEvent`) in a modular schema file (`<= 200 LOC`).

## 2. Backend Service & SSE Router
- [x] 2.1 Implement `backend/app/services/group_room_service.py` (`<= 200 LOC`) with token generation/revocation, guest vote/packing mutations, `group_split_tools` integration, and in-memory `RoomEventBus`.
- [x] 2.2 Expose FastAPI endpoints (`POST /api/v1/rooms`, `GET /api/v1/rooms/{token}`, `DELETE /api/v1/rooms/{token}`, `POST /api/v1/rooms/{token}/vote`, `PATCH /api/v1/rooms/{token}/packing/{item_id}`, and `GET /api/v1/rooms/{token}/events` SSE) and register in `backend/app/main.py`. *(Router created in `backend/app/api/group_room_routes.py`; awaiting registration in `backend/app/main.py` by `@integrator`.)*

## 3. Frontend Room Page & Liquid Glass RTL Components
- [x] 3.1 Create Zod schemas and TypeScript types in `frontend/lib/validators/groupRoomSchemas.ts`.
- [x] 3.2 Build `frontend/components/track-h/RoomActivityFeed.tsx` (`<= 200 LOC`) and `frontend/components/track-h/SharedPackingList.tsx` (`<= 200 LOC`) with Liquid Glass 4.0 Pro styling and Hebrew RTL flow.
- [x] 3.3 Create `frontend/app/room/[token]/page.tsx` (`<= 200 LOC`) with guest name prompt, live SSE subscription + polling fallback, `DD/MM/YYYY` formatting, and `USD/EUR/ILS` split toggle, plus a "Share Room" button in `TripResultView.tsx`. *(Room page created; awaiting "Share Room" button wiring in `frontend/components/TripResultView.tsx` by `@integrator`.)*

## 4. Verification & Hygiene
- [x] 4.1 Add `backend/tests/test_live_group_room.py` covering token creation/revocation, guest voting, packing toggles, activity feed ordering, and SSE event delivery.
- [x] 4.2 Run `pytest`, `flake8`, `<= 200 LOC` audit, `npx tsc --noEmit`, and `npm run build` in `frontend/`.
