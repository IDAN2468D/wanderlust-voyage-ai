# Tasks: Portable Traveler DNA & Signed A2A Preference Passport (Agent #55)

## Phase 1: Backend Schemas & Signing Engine
- [x] 1.1 Create `backend/app/api/traveler_dna_schemas.py` (`<= 95 LOC`, `extra="forbid"`).
- [x] 1.2 Create `backend/app/tools/traveler_dna_tools.py` (`<= 200 LOC`) with PII sanitizer, persona classifier, and HMAC-SHA256 sign/verify.

## Phase 2: FastAPI, MCP & Telegram Integration
- [x] 2.1 Create `backend/app/api/traveler_dna_routes.py` (`<= 145 LOC`) and mount in `main.py`.
- [x] 2.2 Register Agent #55 (`[STAGE: TRAVELER_DNA]`) in `.agents/agents.json` and MCP Tool #35 (`export_portable_traveler_dna`) in `backend/app/mcp/travel_mcp_server.py`.
- [x] 2.3 Create `backend/app/bot/handlers/traveler_dna_handler.py` (`<= 140 LOC`) and register `/dna` in `telegram_service.py`.

## Phase 3: Editorial Luxury UI V6 Frontend
- [x] 3.1 Create `frontend/lib/schemas/travelerDnaSchemas.ts` and Next.js proxy `frontend/app/api/profile/traveler-dna/route.ts`.
- [x] 3.2 Create `frontend/components/track-h/TravelerDnaCard.tsx` (`<= 195 LOC`, Editorial V6 RTL).

## Phase 4: Verification & Git Hygiene
- [x] 4.1 Add offline `pytest` suite `backend/tests/test_traveler_dna.py` (>= 8 tests covering sign/verify, tamper rejection, PII stripping, extra-field rejection, MCP, Telegram `/dna`).
- [x] 4.2 Run `pytest`, `tsc.cmd --noEmit`, verify `<= 200 LOC`, and open PR `feat/portable-traveler-dna`.
