# blender-city-tour-video Specification

## Purpose
Generate hardware-friendly, cinematic 3D city tour MP4 videos of a traveler's multi-city vacation itinerary using local Headless `Blender 5.3`, optimized for an `NVIDIA GeForce RTX 5060 Laptop GPU` (`8GB VRAM`) with quiet background scheduling, `bmesh` OSM geometry batching, two-layer caching, strict data-driven security, and clean Render + Kubernetes compatibility.

## ADDED Requirements

### Requirement: Zero-RCE Data-Driven Scene Planning (Agent #40)
The system SHALL convert trip destinations and landmarks into a `Pydantic v2`-validated `TourVideoPlan` JSON via Agent #40 (`blender_tour_agent`), containing only structured coordinates, city names, sanitized text callouts, camera timings, and lighting presets. The system SHALL NEVER execute LLM-generated Python or `bpy` code.

#### Scenario: Multi-city vacation plan validated into TourVideoPlan
- **WHEN** a client sends `POST /api/v1/tour-videos` with stops `["Paris - Eiffel Tower", "Rome - Colosseum", "Athens - Acropolis"]` and `profile: "preview"`
- **THEN** Agent #40 outputs a schema-validated `TourVideoPlan` JSON with geocoded coordinates, sanitized 3D labels, and `24fps` frame counts, and passes only static JSON file paths to `render_city_tour.py`.

### Requirement: RTX 5060 Hardware Profiles & Quiet Background Execution
The system SHALL default to `preview` (`1280x720`, `24fps`, `BLENDER_EEVEE`, `16` samples) and support `cinematic` (`1920x1080`, `24fps`, `BLENDER_EEVEE`, `32` samples) and opt-in `ultra_cycles` (`1080p`, `24fps`, `CYCLES` `OPTIX` + `OptiX Denoiser` + `use_persistent_data=True`). On Windows, `blender.exe` SHALL launch with `subprocess.BELOW_NORMAL_PRIORITY_CLASS`, a capped `--threads` count (`<= 60%` of logical cores), a `300s` hard timeout with process-tree cleanup, and `asyncio.Semaphore(1)` limiting concurrent renders to 1.

#### Scenario: Concurrent render requests do not overload the laptop
- **WHEN** two users submit `POST /api/v1/tour-videos` within the same second
- **THEN** the first job enters `rendering` with `BELOW_NORMAL_PRIORITY_CLASS`, the second job remains `queued` behind `asyncio.Semaphore(1)` until the first completes, and both return `job_id` immediately without blocking FastAPI.

### Requirement: Focused OSM `bmesh` Geometry & Deterministic Fallback
The system SHALL fetch OpenStreetMap building footprints only within a `400m–600m` radius around each stop (capped at `<= 600` buildings), cache them under `backend/data/city_cache/`, and merge each city's buildings into a single `bmesh` mesh with lightweight procedural shaders so VRAM stays `<= 2.5GB`. If Overpass API is unreachable or rate-limited, the system SHALL fall back to a deterministic procedural skyline without failing the render.

#### Scenario: Overpass API timeout during render preparation
- **WHEN** `osm_city_cache.py` receives an HTTP `429` or timeout from Overpass API for a city not in cache
- **THEN** the service generates a deterministic procedural skyline JSON for that stop, logs a warning, and completes the Blender render normally.

### Requirement: Two-Layer Caching, Real-Time Progress & Render/K8s Worker Bridge
The system SHALL compute a `SHA-256` hash over the canonical `TourVideoPlan` + render profile and return an existing cached MP4 in `0ms` when present within the `7-day` TTL. During active renders, the service SHALL parse `Fra:<N>` lines from Blender `stdout` to expose `progress_pct` (`0..100`) via `GET /api/v1/tour-videos/{job_id}`. When deployed on Render (`render.yaml`) or Kubernetes (`k8s/`), the backend SHALL remain free of Blender/`bpy` dependencies, dispatch render jobs to `BLENDER_WORKER_URL` with constant-time verified `X-Worker-Secret` (`BLENDER_WORKER_SECRET`), and stream MP4 files in chunks (`StreamingResponse`) to stay within Render's `512MB` RAM limit. When neither `BLENDER_BIN_PATH` nor a reachable `BLENDER_WORKER_URL` is available, `GET /api/v1/tour-videos/capabilities` SHALL return `{"available": false, "reason": "worker_offline"}` cleanly.

#### Scenario: Repeated request for the same itinerary and profile
- **WHEN** a client requests a `preview` video for an identical trip plan already rendered 2 hours earlier
- **THEN** `POST /api/v1/tour-videos` returns `status: "completed"`, `cached: true`, and a ready MP4 URL without spawning `blender.exe`.

#### Scenario: Render deployment while local Windows GPU Worker is offline
- **WHEN** the Render-hosted backend receives `GET /api/v1/tour-videos/capabilities` while `BLENDER_WORKER_URL` is unset or unreachable
- **THEN** the endpoint returns HTTP `200` with `available: false` and `reason: "worker_offline"`, and the Next.js `BlenderCityTourCard` renders a clean offline state without errors.

### Requirement: On-Demand UI & Telegram `/tourvideo` Delivery
The system SHALL render videos strictly on demand (never automatically on itinerary edits), expose `BlenderCityTourCard.tsx` in Hebrew RTL with profile toggles and live progress, register MCP tool `generate_blender_city_tour_video` (spec codename: MCP tool #20; verified total: **17** `@mcp.tool()` tools in `travel_mcp_server.py` and **37** registered agents in `.agents/agents.json`), and support Telegram `/tourvideo` delivering an `MP4 (H.264)` file `<= 50MB` via `sendVideo`.

#### Scenario: User triggers `/tourvideo preview` in Telegram
- **WHEN** a Telegram user sends `/tourvideo preview` for their active trip
- **THEN** the bot replies with a Hebrew progress notice, waits for the async job to finish, and sends the rendered `720p/24fps` MP4 (`<= 50MB`) via `sendVideo`.
