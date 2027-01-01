# Proposal: Hotel 3D Sun, Noise & Walkability Digital Twin (Agent #48 + Blender 5.3 GPU)

## Why
Wanderlust Voyage AI already has a verified **Blender 5.3.1 + RTX 5060 GPU Worker** bridged to Render via Tailscale Funnel (`Agent #40`, v5 OSM + AWS DEM terrain + 2048px satellite). Currently, it generates promotional 3D city tour videos. Travelers booking a hotel face three real pain points that flat 2D maps hide: (1) **Noise traps** (bars, nightclubs, main arterial roads right below the window), (2) **Steep uphill walks** (e.g., Lisbon, Athens, Rome, Haifa/Jerusalem hills) hidden by flat distances, and (3) **Sunlight & shadow orientation** (whether the pool/balcony gets sun during their exact travel dates). Agent #48 (`hotel_3d_twin_agent`) turns the existing RTX 5060 Blender Worker into an analytical **3D Hotel & Neighborhood Decision Twin**.

## What Changes
- Implement Agent #48 (`backend/app/tools/hotel_twin_tools.py`, `<= 200 LOC`) analyzing a hotel's coordinates and travel dates (`DD/MM/YYYY`) against OpenStreetMap POIs (nightlife/bars/main roads for noise index, Metro/Chabad/kosher/attractions for walkability) and DEM elevation profiles (uphill slope % calculation).
- Extend the static, zero-RCE Blender 5.3 script suite (`backend/scripts/blender/render_hotel_twin.py`, `<= 195 LOC`) to accept a strict Pydantic-validated `HotelTwinSceneJSON` and render a **6-second 360° analytical turntable MP4** (or Three.js WebGL interactive fallback on Render when the GPU worker is offline) showing:
  - True solar azimuth/elevation shadow sweep across the hotel block for the trip's `DD/MM/YYYY` dates.
  - Color-coded OSM acoustic heat rings (quiet green vs. nightlife amber/red).
  - 3D walking-arc pins to nearest Metro, Chabad/Kosher spot, and top landmark with elevation gain in meters.
- Expose `POST /api/v1/hotels/3d-twin` and `GET /api/v1/hotels/3d-twin/{job_id}` in `backend/app/api/hotel_twin_routes.py` (`<= 175 LOC`) with SSE progress streaming `[STAGE: HOTEL_3D_TWIN]`.
- Register Agent #48 in `.agents/agents.json`, `backend/app/mcp_server.py` (`generate_hotel_3d_neighborhood_twin`, MCP Tool #28), and Telegram `/hoteltwin <hotel name, city>`.
- Build `frontend/components/track-h/HotelTwinCard.tsx` (`<= 195 LOC`) in Editorial Luxury UI V6 (RTL/LTR) displaying Noise Score, Walkability & Slope Grade, Sun Hours, MP4 player (when GPU worker returns video), and automatic Three.js WebGL fallback.

### Scope Boundaries
- **In Scope:** OSM acoustic POI scoring, DEM elevation/slope walkability, solar-angle shadow simulation for trip dates, zero-RCE JSON-driven Blender 5.3 turntable render (`<= 2.5GB VRAM`, `720p`, `BelowNormal` priority), Three.js WebGL fallback, MCP Tool #28, and Telegram `/hoteltwin`.
- **Out of Scope:** Indoor hotel room 3D scanning, live street decibel sensors, or executing LLM-generated Python/bpy code.

## Capabilities

### New Capabilities
- `hotel-3d-sun-noise-twin`: Analytical 3D hotel neighborhood twin scoring sunlight, nightlife noise, and DEM walking slopes with Blender 5.3 RTX 5060 + Three.js fallback.

### Modified Capabilities
- `blender-city-tour-video`: Reuse `local_worker.py` (`:8095` / Tailscale Funnel) semaphore queue (`Semaphore(1)`) for analytical hotel twin jobs.
- `travel-mcp-server`: Register `generate_hotel_3d_neighborhood_twin` (MCP Tool #28).

## Impact
- **Backend & GPU Worker:** New `hotel_twin_schemas.py`, `hotel_twin_tools.py`, `hotel_twin_routes.py`, and `backend/scripts/blender/render_hotel_twin.py` (all `<= 200 LOC`).
- **Frontend:** `hotelTwinSchemas.ts`, Next.js proxy route, and `HotelTwinCard.tsx` (`<= 195 LOC`, Editorial V6 Light/Dark + RTL).
- **Hardware & Security:** Strictly data-driven JSON input (Zero-RCE), capped `<= 2.5GB VRAM`, `300m` OSM radius, `BelowNormal` CPU priority on Windows RTX 5060, and instant WebGL/JSON fallback on Render.
