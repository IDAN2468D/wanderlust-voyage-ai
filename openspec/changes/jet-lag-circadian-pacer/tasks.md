# Tasks: Jet-Lag, Circadian & Chronotype Trip Pacing Engine (Agent #50)

## Phase 1: Backend Schemas & Circadian Engine
- [x] 1.1 Create `backend/app/api/circadian_schemas.py` (`<= 95 LOC`).
- [x] 1.2 Create `backend/app/tools/circadian_pacer_tools.py` (`<= 200 LOC`) with `zoneinfo` DST-aware delta math, eastward/westward schedules, Day 1–2 pacing rules, and `.ics` export.

## Phase 2: FastAPI, Orchestrator, MCP & Telegram Integration
- [x] 2.1 Create `backend/app/api/circadian_routes.py` (`<= 140 LOC`) and mount in `main.py`.
- [x] 2.2 Hook Agent #50 (`[STAGE: CIRCADIAN_PACER]`) into `orchestrator.py` for `|tz_delta| >= 4h`, `.agents/agents.json`, and MCP Tool #30 (`build_jet_lag_circadian_plan`) in `mcp_server.py` (`backend/app/mcp/travel_mcp_server.py`, #24 on branch).
- [x] 2.3 Add `backend/app/bot/handlers/circadian_handler.py` (`<= 120 LOC`) and register `/jetlag` in `telegram_service.py`.

## Phase 3: Editorial Luxury UI V6 Frontend
- [x] 3.1 Create `frontend/lib/schemas/circadianSchemas.ts` and Next.js proxy `frontend/app/api/wellness/jet-lag-plan/route.ts` (plus `/ics/route.ts`).
- [x] 3.2 Create `frontend/components/track-h/CircadianPacerTimeline.tsx` (`<= 195 LOC`) with Light/Dark Editorial V6 RTL styling and `.ics` export button.

## Phase 4: Verification & Git Hygiene
- [x] 4.1 Add offline `pytest` suite `backend/tests/test_circadian_pacer.py` (>= 8 tests covering Tokyo eastward, NYC westward, Rome minimal shift, `.ics` validity, MCP, and Telegram `/jetlag`).
- [x] 4.2 Run `pytest`, `npx tsc --noEmit`, verify `<= 200 LOC`, and open PR `feat/jet-lag-circadian-pacer`.
