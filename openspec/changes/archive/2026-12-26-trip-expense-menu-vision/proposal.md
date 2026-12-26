# Proposal: Multimodal Receipt & Menu Vision Scanner (Agent #36)

## Why
Travelers abroad constantly face two friction points: deciphering foreign-language restaurant menus (especially checking for kosher ingredients, pork/shellfish, or allergens) and manually typing multi-currency restaurant/shopping receipts into group expense splitters. While Wanderlust already has `vision_trip_tools.py` for destination photo matching and `live-group-trip-room` for shared group expenses, it lacks a live OCR/Vision scanner for menus and receipts. Agent #36 (`receipt_menu_vision_agent`) closes this loop across Web, MCP, and Telegram.

## What Changes
- Implement Agent #36 (`backend/app/tools/receipt_menu_vision_tools.py`, `<= 200 LOC`) powered by Gemini Multimodal Vision (`google-genai`) with two modes:
  - **`menu_mode`**: Translates foreign menu photos into Hebrew/English, flags allergens (gluten, nuts, dairy, shellfish) and kosher compatibility warnings, and converts dish prices into `ILS (₪)`, `USD ($)`, and `EUR (€)`.
  - **`receipt_mode`**: Extracts merchant name, date (`DD/MM/YYYY`), itemized lines, tax/tip, and total, returning structured items ready for 1-click import into `live-group-trip-room` expense splitting.
- Expose `POST /api/v1/vision/scan-menu-receipt` (`backend/app/api/vision_scan_routes.py`, `<= 200 LOC`) with SSE progress stages (`[STAGE: RECEIPT_MENU_VISION]`), in-memory image validation (max 8 MB, JPEG/PNG/WebP), and deterministic offline fallback.
- Wire Telegram photo caption triggers (`/menu`, `/receipt`, `תפריט`, `קבלה`) in `backend/app/bot/media_handler.py` (`<= 200 LOC`) so travelers can snap and send photos directly from the restaurant table.
- Register Agent #36 in `orchestrator.py`, `.agents/agents.json` (total: 36 agents), `.agents/Skills/trip-expense-menu-vision/SKILL.md`, and `travel_mcp_server.py` (`scan_menu_or_receipt_image`, MCP tool #16).
- Build `frontend/components/track-h/ReceiptMenuScannerModal.tsx` (`<= 200 LOC`) with Liquid Glass 4.0 Pro RTL UI, allergen/kosher pills, currency converter, and "Push to Group Room Split" action.

### Scope Boundaries
- **In Scope:** In-memory photo upload (base64/multipart), menu translation + kosher/allergen flagging, itemized receipt parsing, multi-currency conversion (`ILS/USD/EUR`), 1-click push to `live-group-trip-room` expenses, Telegram `/menu` & `/receipt` photo hooks, and deterministic mock fallback.
- **Out of Scope:** Persisting raw user receipt images on disk (privacy & Render ephemeral filesystem safety), formal rabbinical kosher certification guarantees (must include informational disclaimer), or automated bank/credit-card syncing.

## Capabilities

### New Capabilities
- `trip-expense-menu-vision`: Multimodal menu translation (allergen & kosher awareness) and itemized receipt OCR with direct group-room expense ingestion.

### Modified Capabilities
- `live-group-trip-room`: Accept structured receipt expense payloads from Agent #36 into shared multi-currency split ledger.
- `telegram-swarm-bot`: Route `/menu` and `/receipt` photo captions to Agent #36 in `media_handler.py`.

## Impact
- **Backend:** New `vision_scan_schemas.py`, `receipt_menu_vision_tools.py`, and `vision_scan_routes.py` (all `<= 200 LOC`), plus Telegram & MCP hooks.
- **Frontend:** Zod validators (`visionScanSchemas.ts`), Next.js proxy route (`frontend/app/api/vision/scan/route.ts`), and `ReceiptMenuScannerModal.tsx` (`<= 200 LOC`).
- **Localization:** Full Hebrew RTL output, `DD/MM/YYYY` receipt dates, and live `₪ / $ / €` conversions.
