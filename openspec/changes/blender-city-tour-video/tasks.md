# Tasks: Blender 3D City Tour Video Generator (spec codename: Agent #40)

## 1. Schemas, Hardware Profiles & OSM City Cache
- [x] 1.1 Create `backend/app/api/blender_tour_schemas.py` (`<= 140 LOC`) with Pydantic v2 contracts (`TourStop`, `TourVideoPlan`, `RenderProfile`, `TourVideoRequest`, `TourVideoJobStatus`).
- [x] 1.2 Create `backend/app/services/blender_profiles.py` (`<= 120 LOC`) defining `preview` (`720p/24fps/EEVEE 16`), `cinematic` (`1080p/24fps/EEVEE 32`), and `ultra_cycles` (`1080p/24fps/OPTIX 32 + Persistent Data`), plus `BLENDER_BIN_PATH` / `BLENDER_WORKER_URL` / `BLENDER_WORKER_SECRET` and CPU thread-cap helpers.
- [x] 1.3 Create `backend/app/services/osm_city_cache.py` (`<= 180 LOC`) with Overpass API `400m–600m` radius query, `<= 600` building cap, disk caching in `backend/data/city_cache/`, and deterministic procedural skyline fallback.

## 2. Static Data-Driven Blender 5.3 Scripts & Local GPU Worker
- [x] 2.1 Create `backend/scripts/blender/city_geometry_builder.py` (`<= 195 LOC`) using `bmesh` single-mesh batching per city, glowing landmark pins, sanitized 3D labels, and lightweight procedural shaders (zero 4K textures).
- [x] 2.2 Create `backend/scripts/blender/render_city_tour.py` (`<= 195 LOC`) loading validated `--plan` and `--geo` JSON files (`utf-8-sig`), animating 3D flight arcs + `Track To` camera, configuring `BLENDER_EEVEE` + `image_settings.media_type = "VIDEO"`, and rendering `MP4 (H.264)` sized `<= 50MB`.
- [x] 2.3 Create `backend/scripts/blender/local_worker.py` (`<= 200 LOC`) exposing `:8095` HTTP GPU Worker (`GET /health`, `POST /render`, `GET /jobs/{id}`, `GET /jobs/{id}/file`) protected by `hmac.compare_digest` on `X-Worker-Secret`, hosting `Semaphore(1)`, `BELOW_NORMAL_PRIORITY_CLASS`, `--python-exit-code 1`, `Video append frame` + `Fra:` progress regex, and SSD cache.
- [x] 2.4 Run a local `Blender 5.3` smoke benchmark on `RTX 5060 Laptop GPU` (`preview` 3-city tour, 1,200 buildings, 360 frames) — verified `56.63s`, `2,441 MiB` delta VRAM, `61°C` peak GPU temp, `2.42 MB` playable MP4.

## 3. Async Render Service, Agent #40, Render/K8s Wiring, MCP & Telegram
- [x] 3.1 Implement `backend/app/tools/blender_tour_tools.py` (`<= 195 LOC`) for Agent #40 (`blender_tour_agent`) generating strictly validated `TourVideoPlan` JSON (zero executable code generation).
- [x] 3.2 Implement `backend/app/services/blender_tour_service.py` (`<= 200 LOC`) with dual-mode dispatch (local `blender.exe` or `httpx` streaming proxy to `BLENDER_WORKER_URL` with `X-Worker-Secret`), `asyncio.Semaphore(1)`, `BELOW_NORMAL_PRIORITY_CLASS`, `stdout` `Fra:` parser, `300s` timeout + cleanup, `SHA-256` cache, and `7-day` TTL janitor.
- [x] 3.3 Implement `backend/app/api/blender_tour_routes.py` (`<= 170 LOC`) exposing `GET /api/v1/tour-videos/capabilities`, `POST /api/v1/tour-videos`, `GET /api/v1/tour-videos/{job_id}`, and `GET /api/v1/tour-videos/{job_id}/file` (chunked `StreamingResponse` safe for Render `512MB` RAM); mount in `backend/app/main.py`.
- [x] 3.4 Wire deployment env vars without adding `bpy`/Blender to Docker or `requirements.txt`: add `BLENDER_WORKER_URL` + `BLENDER_WORKER_SECRET` (`sync: false`) to `render.yaml`, and add `BLENDER_WORKER_URL: "http://host.docker.internal:8095"` (`wanderlust-config`) + `BLENDER_WORKER_SECRET: ""` (`wanderlust-secrets`) to `k8s/01-config-and-secrets.yaml`.
- [x] 3.5 Register `blender_tour_agent` (spec codename: Agent #40) in `orchestrator.py` (SSE `[STAGE: BLENDER_CITY_TOUR]`), `.agents/agents.json` (verified total: **37** registered agents, +1 over 36 on `origin/main`), `.agents/Skills/blender-city-tour-video/SKILL.md`, and `travel_mcp_server.py` (`generate_blender_city_tour_video`, spec codename: MCP tool #20; verified total: **17** `@mcp.tool()` tools, +1 over 16 on `origin/main`).
- [x] 3.6 Add `/tourvideo [preview|cinematic]` command in `backend/app/bot/telegram_service.py` (delegating to `backend/app/bot/tour_video_handler.py`) to queue renders and send the resulting MP4 via `sendVideo`.

## 4. Frontend On-Demand Video Card (Next.js RTL)
- [x] 4.1 Create `frontend/lib/validators/tourVideoSchemas.ts` (`<= 100 LOC`) and Next.js proxy routes under `frontend/app/api/tour-videos/`.
- [x] 4.2 Build `frontend/components/track-h/BlenderCityTourCard.tsx` (`<= 195 LOC`) in Hebrew RTL with profile selector (`Preview 720p` / `Cinematic 1080p`), on-demand generate button, live progress bar, HTML5 video player, MP4 download, and clean offline state when `capabilities.available === false`; wire into `TripResultView.tsx`.

## 5. Verification & Hygiene
- [x] 5.1 Add `backend/tests/test_blender_tour.py` covering Pydantic plan validation, `SHA-256` cache hit (`0ms`), OSM fallback on network error, `Semaphore(1)` serialization, `Fra:` / `Video append frame` progress parser, `BELOW_NORMAL` flags, `X-Worker-Secret` auth, graceful Render offline handling, chunked MP4 streaming, MCP tool registration, and Telegram `/tourvideo` offline reply.
- [x] 5.2 Run `ruff check`, `pytest`, `<= 200 LOC` module check, `cmd /c npx tsc --noEmit`, and `cmd /c npm run build` on a fresh feature branch (`feat/blender-city-tour-video`) before opening PR. (Note: `pytest --noconftest` passed `8/8`; global Python lacks `sqlalchemy` required by `conftest.py`.)
