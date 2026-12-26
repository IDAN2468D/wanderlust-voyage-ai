# Design: Multimodal Receipt & Menu Vision Scanner (Agent #36)

## Context
Existing vision capabilities (`vision_trip_tools.py`) focus on destination matching from travel photos. Agent #36 adds practical on-the-ground utility during the trip itself—combining Gemini Multimodal Vision with existing currency conversion (`budget_tools.py`) and group splitting (`live-group-trip-room`).

## Goals / Non-Goals
- **Goals:**
  - Single unified endpoint supporting `menu` and `receipt` modes with strict Pydantic/Zod contracts.
  - Zero disk writes (pure `bytes`/base64 in-memory processing for Render resilience).
  - Seamless bridge into `live-group-trip-room` expenses and Telegram `media_handler.py`.
  - Strict `<= 200 LOC` per new file.
- **Non-Goals:**
  - Long-term image storage or receipt archiving in PostgreSQL/S3.

## Architecture & Module Breakdown (`<= 200 LOC` per file)
1. `backend/app/api/vision_scan_schemas.py` (`<= 150 LOC`): Pydantic models (`MenuDishItem`, `ReceiptLineItem`, `VisionScanRequest`, `VisionScanResponse`).
2. `backend/app/tools/receipt_menu_vision_tools.py` (`<= 195 LOC`): Agent #36 Gemini Vision prompt runner, JSON schema parser, multi-currency conversion, and deterministic fallback fixtures.
3. `backend/app/api/vision_scan_routes.py` (`<= 170 LOC`): FastAPI router for `POST /api/v1/vision/scan-menu-receipt` with size/MIME guard and optional `room_code` expense push.
4. `frontend/lib/validators/visionScanSchemas.ts` (`<= 120 LOC`): Matching Zod schemas and TypeScript types.
5. `frontend/app/api/vision/scan/route.ts` (`<= 85 LOC`): Next.js proxy forwarding multipart/JSON requests safely.
6. `frontend/components/track-h/ReceiptMenuScannerModal.tsx` (`<= 195 LOC`): Liquid Glass 4.0 Pro RTL modal with camera/file dropzone, allergen/kosher badges, currency switcher (`₪/$/€`), and 1-click "הוסף לפיצול הקבוצתי" button.

## Localization, Security & Resilience
- **RTL & BiDi:** Hebrew dish summaries and dietary warnings rendered RTL; original foreign dish names isolated with `dir="ltr"` spans.
- **Privacy & Security:** No raw images persisted; MIME magic-byte verification prevents spoofed uploads; informational disclaimer displayed on all kosher/allergen tags.
- **Render/Vercel:** Zero OS-level OCR binaries (no Tesseract required—uses Gemini Vision + deterministic fallback).
