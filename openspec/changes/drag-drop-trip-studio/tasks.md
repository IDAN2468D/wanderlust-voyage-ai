# Tasks: Interactive Drag-and-Drop Trip Studio with Live Recalc (Agent #59)

## Phase 1: Backend Schemas & Recalc Engine
- [x] 1.1 Create `backend/app/api/trip_studio_schemas.py` (`<= 115 LOC`, `extra="forbid"`).
- [x] 1.2 Create `backend/app/tools/trip_studio_recalc_tools.py` (`<= 200 LOC`) implementing budget totals, Haversine transit estimates, overload check, and Shabbat cutoff validation.

## Phase 2: FastAPI & MCP Integration
- [x] 2.1 Create `backend/app/api/trip_studio_routes.py` (`<= 140 LOC`) and mount in `main.py`.
- [x] 2.2 Register Agent #59 (`[STAGE: TRIP_STUDIO_RECALC]`) in `.agents/agents.json` and MCP Tool #39 (`recalculate_drag_drop_itinerary`) in `backend/app/mcp/travel_mcp_server.py`.

## Phase 3: Editorial Luxury UI V6 Interactive Studio Frontend
- [x] 3.1 Create `frontend/lib/schemas/tripStudioSchemas.ts` and Next.js proxy `frontend/app/api/trips/studio/recalculate/route.ts`.
- [x] 3.2 Create `frontend/hooks/useTripStudioDnd.ts` (`<= 140 LOC`) with native DnD, mobile/keyboard move, Undo, and debounced recalc.
- [x] 3.3 Create `frontend/components/track-h/TripStudioBoard.tsx` (`<= 195 LOC`, Editorial V6 RTL + `tabular-nums` + conflict badges).

## Phase 4: Verification & Git Hygiene
- [x] 4.1 Add offline `pytest` suite `backend/tests/test_trip_studio_recalc.py` (>= 8 tests covering cross-day move recalc, Shabbat blocker, budget overrun, overload warning, Haversine transit, MCP).
- [x] 4.2 Run `pytest`, `tsc.cmd --noEmit`, verify `<= 200 LOC`, and open PR `feat/drag-drop-trip-studio`.
