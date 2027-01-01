# Tasks: Booking Fine-Print & Free-Cancellation Guardian (Agent #53)

## Phase 1: Backend Schemas & Fine-Print Engine
- [x] 1.1 Create `backend/app/api/fine_print_schemas.py` (`<= 100 LOC`, `extra="forbid"`).
- [x] 1.2 Create `backend/app/tools/fine_print_guardian_tools.py` (`<= 200 LOC`) with PII scrubber, fee/cancellation parser, `T-48h` math, and offline fallback.

## Phase 2: FastAPI, MCP & Telegram Integration
- [x] 2.1 Create `backend/app/api/fine_print_routes.py` (`<= 145 LOC`) and mount in `main.py`.
- [x] 2.2 Register Agent #53 (`[STAGE: FINE_PRINT_GUARDIAN]`) in `.agents/agents.json` and MCP Tool #33 (`audit_booking_fine_print`) in `backend/app/mcp/travel_mcp_server.py`.
- [x] 2.3 Create `backend/app/bot/handlers/fine_print_handler.py` (`<= 150 LOC`) and wire `/fineprint` + `fp_rem:` callback in `telegram_service.py`.

## Phase 3: Editorial Luxury UI V6 Frontend
- [x] 3.1 Create `frontend/lib/schemas/finePrintSchemas.ts` and Next.js proxy `frontend/app/api/bookings/fine-print-audit/route.ts`.
- [x] 3.2 Create `frontend/components/track-h/FinePrintAuditCard.tsx` (`<= 195 LOC`, Editorial V6 RTL + `dir="ltr"` currency badges).

## Phase 4: Verification & Git Hygiene
- [x] 4.1 Add offline `pytest` suite `backend/tests/test_fine_print_guardian.py` (>= 8 tests covering city tax, non-refundable, `T-48h`, PII redaction, MCP, Telegram `/fineprint`).
- [x] 4.2 Run `pytest`, `tsc.cmd --noEmit`, verify `<= 200 LOC`, and open PR `feat/booking-fine-print-guardian`.
