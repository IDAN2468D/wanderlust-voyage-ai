---
name: blender-city-tour-video
description: 'Builds schema-validated, zero-RCE 3D city tour video plans and renders hardware-friendly MP4 clips via headless Blender 5.3 (local or authenticated Windows GPU Worker bridge) with OSM bmesh caching (spec codename: Agent #40; 37th registered agent, 17th MCP tool).'
license: MIT
---

# Blender 3D City Tour Video Generator (spec codename: Agent #40)

> Registry totals (verified on branch): **37** agents in `.agents/agents.json` (+1 over 36 on `origin/main`) and **17** `@mcp.tool()` tools in `backend/app/mcp/travel_mcp_server.py` (+1 over 16 on `origin/main`). `Agent #40` / `MCP Tool #20` are spec codenames retained for traceability.

## Protocol Flow
1. Accept explicit, on-demand video-tour requests (`POST /api/v1/tour-videos`, MCP tool `generate_blender_city_tour_video`, or Telegram `/tourvideo [preview|cinematic]`). **Never auto-render on itinerary edits.**
2. Convert destination stops and landmarks into a strict Pydantic v2 `TourVideoPlan` JSON (`build_tour_video_plan`) with geocoded coordinates, sanitized 3D text labels (`sanitize_3d_label`), camera timings, lighting preset, and canonical SHA-256 `plan_hash`.
3. Fetch OpenStreetMap building footprints within a `400m-600m` radius (capped at `<= 600` buildings/stop) cached under `backend/data/city_cache/`, falling back deterministically to a procedural skyline on Overpass timeout or HTTP 429.
4. Dispatch headless `Blender 5.3` execution in dual mode:
   - **Local mode:** Direct `blender.exe` when `BLENDER_BIN_PATH` exists (`asyncio.Semaphore(1)`, `BELOW_NORMAL_PRIORITY_CLASS` on Windows, capped `--threads`, `--python-exit-code 1`, `300s` timeout).
   - **Worker mode:** Authenticated HTTP proxy (`X-Worker-Secret`, verified with `hmac.compare_digest`) to `BLENDER_WORKER_URL` with chunked `StreamingResponse` MP4 streaming.
   - **Offline mode:** `GET /api/v1/tour-videos/capabilities` returns HTTP `200` with `{"available": false, "mode": "offline", "reason": "worker_offline"}`, and `POST` returns structured HTTP `503`.
5. Deduplicate repeated `(plan, profile)` renders via SHA-256 cache (`backend/data/tour_videos/`, 7-day TTL) and parse both `Video append frame <N>` and `Fra:<N>` stdout lines for live `progress_pct`.

## Render Profiles (RTX 5060 Laptop GPU)
- `preview` (default): `1280x720`, `24fps`, `BLENDER_EEVEE`, `16` samples.
- `cinematic`: `1920x1080`, `24fps`, `BLENDER_EEVEE`, `32` samples.
- `ultra_cycles` (opt-in): `1920x1080`, `24fps`, `CYCLES` (`OPTIX` + OptiX Denoiser + adaptive `0.05` + `use_persistent_data=True`).

## Security & Deployment Hygiene
- **Zero-RCE:** The LLM **never** generates executable Python/`bpy` code; only static JSON plans pass to version-controlled scripts.
- **Zero Docker/Render Bloat:** Never add `Blender` or `bpy` to `backend/requirements.txt` or `backend/Dockerfile`.
- **Telegram Delivery:** `/tourvideo [preview|cinematic]` replies in Hebrew RTL, polls render progress, enforces `<= 50MB` MP4 cap, and sends via `sendVideo` (with clean Hebrew offline notice when unavailable).

## Key Modules
- `backend/app/api/blender_tour_schemas.py` — Pydantic v2 contracts.
- `backend/app/services/blender_profiles.py` — Hardware presets, thread cap, and worker/bin resolvers.
- `backend/app/services/osm_city_cache.py` — Overpass `400m-600m` cache + procedural fallback.
- `backend/app/tools/blender_tour_tools.py` — Agent #40 planner, sanitizer, and MCP wrapper.
- `backend/app/services/blender_tour_service.py` — Dual-mode async dispatcher, SHA-256 cache, and streaming.
- `backend/app/api/blender_tour_routes.py` — FastAPI `/api/v1/tour-videos` router.
- `backend/app/bot/tour_video_handler.py` — Telegram `/tourvideo` command handler.
- `backend/scripts/blender/` — Static headless `bpy` scripts and `:8095` GPU worker.
- `frontend/components/track-h/BlenderCityTourCard.tsx` — On-demand Hebrew RTL video card.
