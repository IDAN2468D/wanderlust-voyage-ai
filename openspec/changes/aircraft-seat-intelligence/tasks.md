# Tasks: Aircraft & Smart Seat Intelligence Advisor (Agent #58)

## Phase 1: Backend Schemas & Fleet Seat Engine
- [x] 1.1 Create `backend/app/api/aircraft_seat_schemas.py` (`<= 90 LOC`, `extra="forbid"`).
- [x] 1.2 Create `backend/app/tools/aircraft_cabin_data.py` (`<= 180 LOC`) covering top 6 TLV fleet aircraft.
- [x] 1.3 Create `backend/app/tools/aircraft_seat_tools.py` (`<= 200 LOC`) with flight prefix resolver, priority ranking, and fallback.

## Phase 2: FastAPI, MCP & Telegram Integration
- [x] 2.1 Create `backend/app/api/aircraft_seat_routes.py` (`<= 140 LOC`) and mount in `main.py`.
- [x] 2.2 Register Agent #58 (`[STAGE: AIRCRAFT_SEATS]`) in `.agents/agents.json` and MCP Tool #38 (`recommend_aircraft_seats`) in `backend/app/mcp/travel_mcp_server.py`.
- [x] 2.3 Create `backend/app/bot/handlers/aircraft_seat_handler.py` (`<= 135 LOC`) and register `/seats` in `telegram_service.py`.

## Phase 3: Editorial Luxury UI V6 Frontend
- [x] 3.1 Create `frontend/lib/schemas/aircraftSeatSchemas.ts` and Next.js proxy `frontend/app/api/flights/seat-advisor/route.ts`.
- [x] 3.2 Create `frontend/components/track-h/AircraftSeatCard.tsx` (`<= 195 LOC`, Editorial V6 RTL + `dir="ltr"` row tags).

## Phase 4: Verification & Git Hygiene
- [x] 4.1 Add offline `pytest` suite `backend/tests/test_aircraft_seat_advisor.py` (>= 8 tests covering LY001 787-9, Wizz A321neo, Ryanair 737-800, unknown fallback, MCP, Telegram `/seats`).
- [x] 4.2 Run `pytest`, `tsc.cmd --noEmit`, verify `<= 200 LOC`, and open PR `feat/aircraft-seat-intelligence`.
