# Tasks: Bleisure Corporate Policy & Per-Diem Expense Splitter (Agent #57)

## Phase 1: Backend Schemas & Expense Splitter Engine
- [x] 1.1 Create `backend/app/api/bleisure_schemas.py` (`<= 110 LOC`, `extra="forbid"`).
- [x] 1.2 Create `backend/app/tools/bleisure_expense_tools.py` (`<= 200 LOC`) with per-diem/hotel cap enforcement, exact penny-balanced splits, and formula-safe UTF-8-BOM CSV export.

## Phase 2: FastAPI, MCP & Telegram Integration
- [x] 2.1 Create `backend/app/api/bleisure_routes.py` (`<= 150 LOC`) and mount in `main.py`.
- [x] 2.2 Register Agent #57 (`[STAGE: BLEISURE_SPLIT]`) in `.agents/agents.json` and MCP Tool #37 (`split_bleisure_corporate_expenses`) in `backend/app/mcp/travel_mcp_server.py`.
- [x] 2.3 Create `backend/app/bot/handlers/bleisure_handler.py` (`<= 140 LOC`) and register `/bleisure` in `telegram_service.py`.

## Phase 3: Editorial Luxury UI V6 Frontend
- [x] 3.1 Create `frontend/lib/schemas/bleisureSchemas.ts` and Next.js proxy `frontend/app/api/business/bleisure-split/route.ts`.
- [x] 3.2 Create `frontend/components/track-h/BleisureExpenseCard.tsx` (`<= 195 LOC`, Editorial V6 RTL + `tabular-nums`).

## Phase 4: Verification & Git Hygiene
- [x] 4.1 Add offline `pytest` suite `backend/tests/test_bleisure_split.py` (>= 8 tests covering caps, personal split, sum invariant, CSV injection guard, MCP, Telegram `/bleisure`).
- [x] 4.2 Run `pytest`, `tsc.cmd --noEmit`, verify `<= 200 LOC`, and open PR `feat/bleisure-per-diem-split`.
