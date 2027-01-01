# Tasks: Airline Baggage Tetris & Carry-On Vision Auditor (Agent #54)

## Phase 1: Backend Schemas & Airline Baggage Engine
- [x] 1.1 Create `backend/app/api/baggage_auditor_schemas.py` (`<= 95 LOC`, `extra="forbid"`).
- [x] 1.2 Create `backend/app/tools/airline_baggage_data.py` (`<= 170 LOC`) covering 15 major TLV carriers.
- [x] 1.3 Create `backend/app/tools/baggage_auditor_tools.py` (`<= 200 LOC`) with sorted-axis check, gate-fine savings math, RAM-only photo guard, and offline fallback.

## Phase 2: FastAPI, MCP & Telegram Integration
- [x] 2.1 Create `backend/app/api/baggage_auditor_routes.py` (`<= 140 LOC`) and mount in `main.py`.
- [x] 2.2 Register Agent #54 (`[STAGE: BAGGAGE_AUDITOR]`) in `.agents/agents.json` and MCP Tool #34 (`audit_airline_baggage_rules`) in `backend/app/mcp/travel_mcp_server.py`.
- [x] 2.3 Create `backend/app/bot/handlers/baggage_handler.py` (`<= 145 LOC`) and register `/baggage` in `telegram_service.py`.

## Phase 3: Editorial Luxury UI V6 Frontend
- [x] 3.1 Create `frontend/lib/schemas/baggageAuditorSchemas.ts` and Next.js proxy `frontend/app/api/baggage/audit/route.ts`.
- [x] 3.2 Create `frontend/components/track-h/BaggageAuditorCard.tsx` (`<= 195 LOC`, Editorial V6 RTL + `dir="ltr"` cm/kg specs).

## Phase 4: Verification & Git Hygiene
- [x] 4.1 Add offline `pytest` suite `backend/tests/test_baggage_auditor.py` (>= 8 tests covering Wizz Air, Ryanair, El Al, rotated dimensions, borderline, MCP, Telegram `/baggage`).
- [x] 4.2 Run `pytest`, `tsc.cmd --noEmit`, verify `<= 200 LOC`, and open PR `feat/airline-baggage-vision-auditor`.
