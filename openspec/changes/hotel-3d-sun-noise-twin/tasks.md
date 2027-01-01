# Tasks: Hotel 3D Sun, Noise & Walkability Digital Twin (Agent #48)

## Phase 1: Backend Schemas & Neighborhood Analyzer
- [x] 1.1 Create `backend/app/api/hotel_twin_schemas.py` (`<= 120 LOC` target; strict Pydantic v2 contracts & Zero-RCE scene validators).
- [x] 1.2 Create `backend/app/tools/hotel_twin_tools.py` (`<= 200 LOC`) implementing OSM acoustic POI scoring, DEM slope estimator, solar-angle math, and offline fallback.

## Phase 2: Blender 5.3 Analytical Script & Worker Integration
- [x] 2.1 Create `backend/scripts/blender/render_hotel_twin.py` (`<= 195 LOC`) with Zero-RCE JSON loader (`utf-8-sig`), sun-sweep animation, and acoustic ring overlays.
- [x] 2.2 Register `/render-hotel-twin` job handler in `backend/scripts/blender/local_worker.py` sharing `asyncio.Semaphore(1)` (`BELOW_NORMAL_PRIORITY_CLASS`, thread cap, 180s timeout).
- [x] 2.3 Create `backend/app/api/hotel_twin_routes.py` (`<= 160 LOC`), mount in `main.py`, register Agent #48 (`[STAGE: HOTEL_3D_TWIN]`), MCP Tool `generate_hotel_3d_neighborhood_twin` (24 total), and Telegram `/hoteltwin`.

## Phase 3: Editorial Luxury UI V6 Frontend
- [x] 3.1 Create `frontend/lib/schemas/hotelTwinSchemas.ts` and Next.js API proxy `frontend/app/api/hotels/3d-twin/route.ts`.
- [x] 3.2 Create `frontend/components/track-h/HotelTwinCard.tsx` (`<= 195 LOC`) with Light/Dark Editorial V6 gauges, MP4 playback, and `ssr: false` Three.js fallback (`HotelTwinWebGLCanvas.tsx`).

## Phase 4: Verification & Git Hygiene
- [x] 4.1 Add offline `pytest` suite `backend/tests/test_hotel_3d_twin.py` (`>= 8` tests covering noise/slope scoring, Zero-RCE JSON validation, WebGL fallback, MCP, and Telegram).
- [x] 4.2 Run `pytest`, `verify_agent_suite.py`, and `tsc.cmd --noEmit`; open feature PR `feat/hotel-3d-sun-noise-twin` (no live Blender render / no generated MP4s committed in CI/PR).
