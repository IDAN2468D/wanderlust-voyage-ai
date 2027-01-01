# Tasks: Smart Layover & Airport Lounge Navigator (Agent #38)

## 1. Backend Dataset, Schemas & Agent #38
- [x] 1.1 Create `backend/app/api/layover_schemas.py` (`<= 200 LOC`) with Pydantic v2 request/response contracts.
- [x] 1.2 Create `backend/app/tools/airport_lounge_data.py` (`<= 200 LOC`) covering TLV + top 20 global hubs, Israeli & international card-program mappings, transit buffers, and amenities.
- [x] 1.3 Implement `backend/app/tools/layover_lounge_tools.py` (`<= 200 LOC`) with lounge eligibility matching, leave-airport safety buffer math, `ILS/USD/EUR` guest fees, and timed micro-itinerary generation.

## 2. FastAPI, Orchestrator, MCP & Telegram Wiring
- [x] 2.1 Implement `backend/app/api/layover_routes.py` (`<= 200 LOC`) exposing `POST /api/v1/layover/optimize`; mount in `main.py`.
- [x] 2.2 Register Agent #38 (`layover_lounge_agent`) in `orchestrator.py` (SSE `[STAGE: LAYOVER_LOUNGE]`), `.agents/agents.json`, `.agents/Skills/layover-lounge-optimizer/SKILL.md`, and `travel_mcp_server.py` (`optimize_airport_layover_and_lounges`).
- [x] 2.3 Add `/lounge <IATA>` command handler in `backend/app/bot/telegram_service.py` / `backend/app/bot/layover_handler.py`.

## 3. Frontend Liquid Glass UI (RTL)
- [x] 3.1 Create Zod validators (`frontend/lib/validators/layoverSchemas.ts`) and Next.js proxy route (`frontend/app/api/layover/route.ts`).
- [x] 3.2 Build `frontend/components/track-h/LayoverLoungeCard.tsx` (`<= 200 LOC`) with Liquid Glass 4.0 Pro / Editorial Luxury V6 RTL styling, card-program chips, GO/STAY layover gauge, and lounge details; wire into `TripResultView.tsx`.

## 4. Verification & Hygiene
- [x] 4.1 Add `backend/tests/test_layover_lounge.py` covering TLV Israeli cards, short vs. long layover verdicts, unknown IATA graceful fallback, MCP tool, and Telegram `/lounge`.
- [x] 4.2 Run `pytest`, `verify_agent_suite.py` (38 agents), `<= 200 LOC` check, and `tsc --noEmit`. (`ruff`/`flake8` unavailable in environment; PEP 8 checked manually.)
