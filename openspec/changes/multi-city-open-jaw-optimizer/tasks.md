# Tasks: Multi-City Open-Jaw & Rail-vs-Flight Route Optimizer (Agent #47)

## Phase 1: Backend Schemas & Core Routing Engine
- [x] 1.1 Create `backend/app/api/multi_city_schemas.py` (`<= 120 LOC`) with Pydantic v2 contracts and `DD/MM/YYYY` validation.
- [x] 1.2 Create `backend/app/tools/rail_corridor_data.py` (`<= 180 LOC`) covering top European & Japanese high-speed rail corridors and hub IATAs.
- [x] 1.3 Create `backend/app/tools/multi_city_route_tools.py` (`<= 200 LOC`) implementing 2-opt city sequencing, Open-Jaw vs. Round-Trip math, and door-to-door Rail-vs-Flight scoring with offline fallback.

## Phase 2: FastAPI, Orchestrator, MCP & Telegram Integration
- [x] 2.1 Create `backend/app/api/multi_city_routes.py` (`<= 150 LOC`) and mount `/api/v1/routes/multi-city/optimize` in `backend/app/main.py`.
- [x] 2.2 Wire Agent #47 (`[STAGE: MULTI_CITY_ROUTE]`) into `orchestrator.py`, `.agents/agents.json` (38 agents on branch), and register `optimize_multi_city_open_jaw_route` (tool #24 on branch, +1 over `origin/main` 23) in `backend/app/mcp/travel_mcp_server.py`.
- [x] 2.3 Add `backend/app/bot/handlers/multi_city_handler.py` (`<= 140 LOC`) and register `/multicity` in `telegram_service.py`.

## Phase 3: Editorial Luxury UI V6 Frontend
- [x] 3.1 Create `frontend/lib/schemas/multiCitySchemas.ts` and Next.js proxy `frontend/app/api/routes/multi-city/optimize/route.ts`.
- [x] 3.2 Create `frontend/components/track-h/MultiCityRouteCard.tsx` (`<= 200 LOC`) with Light/Dark Editorial V6 styling, RTL flow, and `₪/$/€` tabular-nums.

## Phase 4: Verification & Git Hygiene
- [x] 4.1 Add offline `pytest` suite `backend/tests/test_multi_city_route.py` (10 tests covering Italy/Japan corridors, baggage math, fallback, MCP, and Telegram `/multicity`).
- [x] 4.2 Run `pytest`, `tsc.cmd --noEmit`, verify all new files `<= 200 LOC`, and open feature PR `feat/multi-city-open-jaw-optimizer`.
