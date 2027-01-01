# Design: Hotel 3D Sun, Noise & Walkability Digital Twin (Agent #48)

## Architecture & Modularity (`<= 200 LOC` per File)
1. `backend/app/api/hotel_twin_schemas.py` (`<= 120 LOC`): Pydantic v2 schemas for request, acoustic/slope metrics, and Blender scene JSON.
2. `backend/app/tools/hotel_twin_tools.py` (`<= 200 LOC`): Queries Nominatim/Overpass (`300m` radius, 5s timeout) for bars/clubs/highways/metro/Chabad, computes solar altitude/azimuth for `check_in_date`, and falls back deterministically when offline.
3. `backend/scripts/blender/render_hotel_twin.py` (`<= 195 LOC`): Static Blender 5.3 script reading validated JSON (`encoding="utf-8-sig"`), building hotel block + surrounding OSM massing, animating sun lamp sweep across 08:00–19:00, adding emissive acoustic/walk rings, and rendering 144 frames (`720p`, `24fps`, `media_type="VIDEO"`).
4. `backend/app/api/hotel_twin_routes.py` (`<= 160 LOC`): FastAPI routes proxying to `BLENDER_WORKER_URL` with 3s health probe and instant `webgl_fallback`.
5. `frontend/components/track-h/HotelTwinCard.tsx` (`<= 195 LOC`): Editorial V6 RTL card showing Quietness/Walkability/Sun gauges, MP4 player, or Three.js fallback.

## Hardware & Deployment Guardrails
- **RTX 5060 Laptop:** Shares `asyncio.Semaphore(1)` in `local_worker.py`, `creationflags=BELOW_NORMAL_PRIORITY_CLASS`, capped threads (`os.cpu_count() // 2`), `<= 2.5GB VRAM`, hard `180s` timeout.
- **Render & Vercel:** Zero Blender dependency on Render; Three.js canvas loaded via `next/dynamic(..., { ssr: false })` to guarantee zero SSR hydration issues.
