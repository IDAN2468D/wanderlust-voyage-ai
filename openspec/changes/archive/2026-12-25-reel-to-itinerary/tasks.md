# Tasks: Reel-to-Itinerary & Walking Route Optimizer

## 1. Backend Schemas & Core Tools
- [x] 1.1 Define Pydantic models (`ReelExtractRequest`, `ExtractedStop`, `OptimizedWalkingDay`, `ReelExtractResponse`) in `backend/app/api/schemas.py` (or dedicated `reel_schemas.py <= 200 LOC`).
- [x] 1.2 Implement `backend/app/tools/route_optimizer_tools.py` (`<= 200 LOC`) with Haversine distance, nearest-neighbor + 2-opt ordering, meal-aware time slots (`DD/MM/YYYY`), and KML XML generator.
- [x] 1.3 Implement `backend/app/tools/reel_itinerary_tools.py` (`<= 200 LOC`) with URL parser (TikTok/Reels/Shorts), `google-genai` structured POI extraction, Nominatim 5s geocoding, and deterministic Render fallback mocks.

## 2. FastAPI SSE, MCP & Telegram Integration
- [x] 2.1 Add `POST /api/v1/reel-to-itinerary/extract` (with SSE stage events) and `POST /api/v1/reel-to-itinerary/export-kml` in a modular router registered in `backend/app/main.py`.
- [x] 2.2 Register `extract_itinerary_from_reel` tool in `backend/app/mcp/travel_mcp_server.py`.
- [x] 2.3 Wire Reel/TikTok/Short URL detection and `.kml` document reply into `backend/app/bot/media_handler.py` (`<= 200 LOC`).

## 3. Frontend Liquid Glass UI (RTL)
- [x] 3.1 Create Zod validators and TypeScript interfaces in `frontend/lib/validators/reelItinerarySchemas.ts`.
- [x] 3.2 Add Next.js proxy route `frontend/app/api/reel-to-itinerary/route.ts` supporting SSE pass-through.
- [x] 3.3 Build `frontend/components/track-h/ReelToItineraryModal.tsx` (`<= 200 LOC`) with Liquid Glass 4.0 Pro styling, live SSE step indicator, Hebrew RTL layout, `USD/EUR/ILS` currency toggle, and KML download button.

## 4. Verification & Hygiene
- [x] 4.1 Add unit + API tests in `backend/tests/test_reel_to_itinerary.py` covering live schema validation, 2-opt ordering, KML output, Telegram routing, and offline fallback.
- [x] 4.2 Run `pytest`, `flake8`, `<= 200 LOC` audit on new files, `npx tsc --noEmit`, and `npm run build` in `frontend/`.
