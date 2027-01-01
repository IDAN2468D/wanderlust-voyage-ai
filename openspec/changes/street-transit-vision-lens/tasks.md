# Tasks: Street Sign, Transit Machine & Product AR Vision Lens (Agent #49)

## Phase 1: Backend Schemas & Vision Engine
- [x] 1.1 Create `backend/app/api/street_lens_schemas.py` (`<= 90 LOC`).
- [x] 1.2 Create `backend/app/tools/street_vision_lens_tools.py` (`<= 200 LOC`) with magic-byte MIME check, `5MB` guard, Gemini Vision JSON parser, and offline fallbacks.

## Phase 2: FastAPI, MCP & Telegram Integration
- [x] 2.1 Create `backend/app/api/street_lens_routes.py` (`<= 140 LOC`) and mount `/api/v1/vision/street-lens` in `main.py`.
- [x] 2.2 Register Agent #49 (`[STAGE: STREET_VISION_LENS]`) in `.agents/agents.json` and MCP tool `analyze_street_transit_product_photo` in `backend/app/mcp/travel_mcp_server.py` (24 tools on this branch, +1 delta).
- [x] 2.3 Create `backend/app/bot/handlers/street_lens_handler.py` (`<= 150 LOC`) and wire `/lens` in `media_handler.py` and `telegram_service.py`.

## Phase 3: Editorial Luxury UI V6 Frontend
- [x] 3.1 Create `frontend/lib/schemas/streetLensSchemas.ts` and Next.js proxy `frontend/app/api/vision/street-lens/route.ts`.
- [x] 3.2 Create `frontend/components/track-h/StreetVisionLensModal.tsx` (`<= 195 LOC`) with mobile camera capture and RTL verdict cards; wire launcher in `TripResultView.tsx`.

## Phase 4: Verification & Git Hygiene
- [x] 4.1 Add offline `pytest` suite `backend/tests/test_street_vision_lens.py` (12 tests covering magic-byte rejection, size limit, all 4 categories, pharmacy disclaimer, MCP, and Telegram `/lens`).
- [x] 4.2 Run `pytest`, `verify_agent_suite.py` (38 agents), `tsc --noEmit`, verify `<= 200 LOC`, and open PR `feat/street-transit-vision-lens`. (`ruff` unavailable in environment.)
