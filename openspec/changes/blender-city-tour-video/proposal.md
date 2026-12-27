# Proposal: Blender 3D City Tour Video Generator (spec codename: Agent #40)

## Why
Travelers planning multi-city vacations in `wanderlust-voyage-ai` currently review itineraries as text cards, maps, and schedules, but lack an immersive visual preview of their actual trip route across cities and landmarks. Meanwhile, running a local **Blender 5.3** pipeline on a Windows laptop (`NVIDIA GeForce RTX 5060 Laptop GPU`, `8GB VRAM`) can easily cause thermal throttling, VRAM exhaustion (`OOM`), or IDE/browser lag if implemented naively with `Cycles CPU`, heavy `3D Tiles`, or unbounded concurrency.

Agent #40 (`blender_tour_agent`) turns any trip itinerary into a cinematic, hardware-friendly **3D city tour MP4 video** rendered locally via Headless `Blender 5.3`, engineered specifically for fast, quiet, low-VRAM execution (`~1.5–2.5GB VRAM`, `15–50s` render time) while remaining 100% safe against LLM code-execution risks.

## What Changes
- **Data-Driven Scene Planner (Agent #40):** Implement `backend/app/tools/blender_tour_tools.py` (`<= 200 LOC`) to convert trip destinations and landmarks into a strict `Pydantic v2`-validated `TourVideoPlan` JSON (ordered city stops, geocoded `lat/lon`, camera flight timing, time-of-day lighting preset, and sanitized 3D text callouts). The LLM **never** generates executable `bpy` Python code.
- **RTX 5060 Hardware Profiles & Quiet Execution (`backend/app/services/`):**
  - `blender_profiles.py` (`<= 120 LOC`): Three tuned presets — `preview` (`720p`, `24fps`, `BLENDER_EEVEE`, `16` samples, ~12–25s), `cinematic` (`1080p`, `24fps`, `BLENDER_EEVEE`, `32` samples, ~25–50s), and optional `ultra_cycles` (`1080p`, `24fps`, `CYCLES` + `OPTIX` + `OptiX Denoiser` + `32` samples + `Adaptive Sampling 0.05` + `use_persistent_data=True`).
  - `blender_tour_service.py` (`<= 200 LOC`): Async job manager with `asyncio.Semaphore(1)` (max 1 concurrent render), Windows `subprocess.BELOW_NORMAL_PRIORITY_CLASS`, CPU `--threads` cap (50%–60% logical cores), real-time `stdout` `Fra:` progress parsing, `300s` hard timeout with process-tree cleanup, and `SHA-256` video deduplication cache (`7-day` TTL).
- **Focused OSM Geometry & City Cache (`osm_city_cache.py` + static `bpy` scripts):**
  - `backend/app/services/osm_city_cache.py` (`<= 180 LOC`): Fetches building footprints/heights from OpenStreetMap (`Overpass API`) strictly within a `400m–600m` radius around each landmark, caches JSON under `backend/data/city_cache/`, and provides a deterministic procedural skyline fallback when offline or rate-limited.
  - `backend/scripts/blender/city_geometry_builder.py` (`<= 195 LOC`) & `render_city_tour.py` (`<= 195 LOC`): Static Headless `Blender 5.3` scripts using `bmesh` single-mesh batching per city, procedural low-VRAM shaders (no 4K textures), animated 3D globe/flight-arc transitions, `BezierCurve` + `Track To` camera flight, `Nishita Sky` lighting, and direct `MP4 (H.264 / FFmpeg)` output.
- **Native Windows Bridge (No Docker Bloat):** Support direct local `BLENDER_BIN_PATH` (`C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`) when running Backend natively, or an optional lightweight `BLENDER_WORKER_URL` (`http://host.docker.internal:8095`) when Backend runs inside Docker—avoiding a `+1.5GB` Blender Docker image and WSL2 OpenGL issues.
- **Async API, MCP Tool (`generate_blender_city_tour_video`, spec codename: #20), Telegram & On-Demand UI:**
  - `backend/app/api/blender_tour_routes.py` (`<= 170 LOC`): `POST /api/v1/tour-videos`, `GET /api/v1/tour-videos/{job_id}`, and `GET /api/v1/tour-videos/{job_id}/file` (range-streaming MP4).
  - Register `blender_tour_agent` (spec codename: Agent #40) in `orchestrator.py` (SSE `[STAGE: BLENDER_CITY_TOUR]`), `.agents/agents.json` (verified total: **37** registered agents, +1 over 36 on `origin/main`), `.agents/Skills/blender-city-tour-video/SKILL.md`, `travel_mcp_server.py` (`generate_blender_city_tour_video`, verified total: **17** `@mcp.tool()` tools, +1 over 16 on `origin/main`), and Telegram `/tourvideo` (`sendVideo`, capped `<= 50MB`).
  - `frontend/components/track-h/BlenderCityTourCard.tsx` (`<= 195 LOC`): On-demand RTL card with profile selector (`Preview 720p` / `Cinematic 1080p`), live progress bar, HTML5 video player, and MP4 download button (never auto-renders on itinerary edits).

### Scope Boundaries
- **In Scope:** Data-driven `TourVideoPlan` generation, OSM `400m–600m` `bmesh` city builder + procedural fallback, Headless `Blender 5.3` EEVEE/OptiX pipeline, quiet Windows execution (`BELOW_NORMAL` + `Semaphore(1)`), two-layer caching, async job API + SSE progress, MCP tool `generate_blender_city_tour_video` (17th registered tool), Telegram `/tourvideo`, and Next.js RTL video card.
- **Out of Scope:** Streaming `Google Photorealistic 3D Tiles` (excessive VRAM/API cost on 8GB laptop GPUs), executing LLM-generated Python/bpy code, or bundling Blender inside the primary production Render/Docker web image.

## Capabilities

### New Capabilities
- `blender-city-tour-video`: Hardware-optimized, data-driven 3D city tour MP4 generation powered by local Headless `Blender 5.3` (`EEVEE` / `OptiX`) with OSM `bmesh` geometry, quiet background scheduling, and two-layer caching.

### Modified Capabilities
- `travel-orchestrator`: Register Agent #40 (`blender_tour_agent`) emitting `[STAGE: BLENDER_CITY_TOUR]` for explicit video-tour requests.
- `telegram-swarm-bot`: Add `/tourvideo [profile]` command that queues a trip tour render and delivers the resulting MP4 via `sendVideo`.

## Impact
- **Backend:** New `blender_tour_schemas.py`, `blender_profiles.py`, `osm_city_cache.py`, `blender_tour_tools.py`, `blender_tour_service.py`, `blender_tour_routes.py`, plus static `backend/scripts/blender/` modules (all `<= 200 LOC`).
- **Frontend:** Zod validators (`tourVideoSchemas.ts`), Next.js proxy routes, and `BlenderCityTourCard.tsx` (`<= 195 LOC`, Hebrew RTL).
- **Hardware Comfort & Performance:** Keeps laptop GPU memory under `~2.5GB / 8GB VRAM`, renders 15s `720p/24fps` previews in `~15–30s`, and leaves CPU/UI responsive for concurrent IDE/browser work.
