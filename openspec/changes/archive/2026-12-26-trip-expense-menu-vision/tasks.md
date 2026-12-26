# Tasks: Multimodal Receipt & Menu Vision Scanner (Agent #36)

## 1. Backend Schemas & Agent #36 Core
- [x] 1.1 Create `backend/app/api/vision_scan_schemas.py` (`<= 200 LOC`) with strict Pydantic models for `menu` and `receipt` scan requests and responses.
- [x] 1.2 Implement `backend/app/tools/receipt_menu_vision_tools.py` (`<= 200 LOC`) with Gemini Vision extraction, kosher/allergen flagging, `ILS/USD/EUR` conversion, and deterministic fallback.

## 2. FastAPI, Orchestrator, MCP & Telegram Wiring
- [x] 2.1 Implement `backend/app/api/vision_scan_routes.py` (`<= 200 LOC`) with `POST /api/v1/vision/scan-menu-receipt`, 8 MB / MIME validation, and optional `live-group-trip-room` expense push; mount in `main.py`.
- [x] 2.2 Register Agent #36 (`receipt_menu_vision_agent`) in `orchestrator.py` (`[STAGE: RECEIPT_MENU_VISION]`), `.agents/agents.json`, `.agents/Skills/trip-expense-menu-vision/SKILL.md`, and `travel_mcp_server.py` (`scan_menu_or_receipt_image`).
- [x] 2.3 Add `/menu` and `/receipt` photo-caption routing in `backend/app/bot/media_handler.py` (`<= 200 LOC`).

## 3. Frontend Liquid Glass Scanner UI (RTL)
- [x] 3.1 Create Zod schemas and TypeScript types in `frontend/lib/validators/visionScanSchemas.ts` (`<= 200 LOC`).
- [x] 3.2 Add Next.js proxy route `frontend/app/api/vision/scan/route.ts` (`<= 200 LOC`).
- [x] 3.3 Build `frontend/components/track-h/ReceiptMenuScannerModal.tsx` (`<= 200 LOC`) with Liquid Glass 4.0 Pro RTL cards, allergen/kosher badges, and 1-click Group Room split push.

## 4. Verification & Hygiene
- [x] 4.1 Add `backend/tests/test_receipt_menu_vision.py` covering menu mode, receipt mode, group-room expense push, oversized/invalid MIME rejection, and deterministic fallback.
- [x] 4.2 Run `pytest`, `flake8`, `verify_agent_suite.py` (36 agents), `<= 200 LOC` check, `cmd /c npx tsc --noEmit`, and `cmd /c npm run build`.
