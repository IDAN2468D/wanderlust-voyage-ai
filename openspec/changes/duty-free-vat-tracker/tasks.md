# Tasks: Smart Duty-Free, VAT Refund & Customs Threshold Tracker (Agent #52)

## Phase 1: Backend Schemas & VAT/Customs Engine
- [x] 1.1 Create `backend/app/api/vat_tracker_schemas.py` (`<= 115 LOC`).
- [x] 1.2 Create `backend/app/tools/vat_rules_data.py` (`<= 160 LOC`) with top 20 destination VAT rules and offline FX table.
- [x] 1.3 Create `backend/app/tools/duty_free_vat_tools.py` (`<= 200 LOC`) implementing per-receipt VAT eligibility, net refund in `₪`, Israeli Customs `$200/person` threshold classifier, and airport checklist.

## Phase 2: FastAPI, MCP & Telegram Integration
- [x] 2.1 Create `backend/app/api/vat_tracker_routes.py` (`<= 150 LOC`) and mount in `main.py`.
- [x] 2.2 Register Agent #52 (`[STAGE: VAT_CUSTOMS_TRACKER]`) in `.agents/agents.json` and MCP Tool #32 (`calculate_duty_free_vat_refund`) in `mcp_server.py`.
- [x] 2.3 Create `backend/app/bot/handlers/vat_tracker_handler.py` (`<= 145 LOC`), wire `/vat` in `telegram_service.py`, and add 1-tap `add_vat:` button on `/receipt` Vision cards.

## Phase 3: Editorial Luxury UI V6 Frontend
- [x] 3.1 Create `frontend/lib/schemas/vatTrackerSchemas.ts` and Next.js proxy `frontend/app/api/shopping/vat-tracker/route.ts`.
- [x] 3.2 Create `frontend/components/track-h/DutyFreeVatTrackerCard.tsx` (`<= 195 LOC`) with Light/Dark Editorial V6 RTL styling and `$200` customs progress bar.

## Phase 4: Verification & Git Hygiene
- [x] 4.1 Add offline `pytest` suite `backend/tests/test_duty_free_vat_tracker.py` (>= 8 tests covering Italy/Japan/UK VAT rules, `$200` customs thresholds, offline FX fallback, MCP, and Telegram `/vat`).
- [x] 4.2 Run `pytest`, `npx tsc --noEmit`, verify `<= 200 LOC`, and open PR `feat/duty-free-vat-tracker`.
