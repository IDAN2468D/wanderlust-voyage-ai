# Design: Blender 3D City Tour Video Generator (spec codename: Agent #40)

## Context
Rendering 3D city tours on a developer laptop (`Windows 11`, `NVIDIA GeForce RTX 5060 Laptop GPU`, `8GB VRAM`, `Blender 5.3`) requires balancing visual quality against thermal load, VRAM ceiling, and desktop responsiveness—while keeping production deployments on **Render** (`render.yaml`, `runtime: python`, `512MB` RAM, ephemeral disk) and **Kubernetes** (`k8s/04-backend.yaml`, `1Gi` Pod limit) lean and crash-free. This design enforces strict hardware guardrails, `bmesh` geometry batching, two-layer caching, a native Windows HTTP GPU Worker bridge, and zero-RCE data-driven scene construction while keeping every file under `200 LOC`.

## Goals / Non-Goals
- **Goals:**
  - **Low VRAM & Fast Renders:** Target `<= 2.5GB VRAM` and `15–30s` render time for a 15-second `720p/24fps` preview (`~35–55s` for `1080p/24fps`) using `BLENDER_EEVEE` on the RTX 5060.
  - **Quiet Multitasking:** Execute `blender.exe` with `BELOW_NORMAL_PRIORITY_CLASS`, capped `--threads` (`max(2, os.cpu_count() // 2)`), and `asyncio.Semaphore(1)` so Antigravity IDE, Chrome, and Docker stay smooth.
  - **Zero RCE Security:** Agent #40 outputs only a `Pydantic v2` JSON plan (`TourVideoPlan`); static, version-controlled `bpy` scripts construct the scene deterministically.
  - **Zero Docker / Render Bloat:** Keep `Blender 5.3` native on Windows (`BLENDER_BIN_PATH`) or behind `local_worker.py` (`BLENDER_WORKER_URL`), never adding `Blender` or `bpy` to `backend/requirements.txt` or the FastAPI Docker image.
  - **Strict `<= 200 LOC` per module** across backend, Blender scripts, and frontend.
- **Non-Goals:**
  - Real-time 60fps interactive Blender viewport streaming.
  - Downloading `Google Photorealistic 3D Tiles` or 4K PBR texture packs.
  - Auto-triggering Blender renders on every itinerary edit (strictly on-demand).

## Hardware & Render Profile Matrix (RTX 5060 Laptop GPU)
| Profile | Resolution | FPS | Engine | Samples | Expected VRAM | Target Render Time (15s clip) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `preview` (default) | `1280x720` | `24` | `BLENDER_EEVEE` | `16` | `~1.5 GB` | `12–25s` |
| `cinematic` | `1920x1080` | `24` | `BLENDER_EEVEE` | `32` | `~2.2 GB` | `25–50s` |
| `ultra_cycles` (opt-in) | `1920x1080` | `24` | `CYCLES (OPTIX)` | `32` + Denoise + `Persistent Data` | `~3.5 GB` | `60–120s` |

## Data Flow & Caching Architecture
1. **Plan & Hash:** Client calls `POST /api/v1/tour-videos` with `trip_id` (or explicit `stops[]`) and `profile` (`preview` | `cinematic` | `ultra_cycles`). Agent #40 builds and validates `TourVideoPlan` JSON. Service computes `plan_hash = sha256(canonical_json(plan))`.
2. **Layer 2 Cache (Video Hash):** If `backend/data/tour_videos/{plan_hash}.mp4` exists on the Worker/local SSD within TTL (`7 days`), return `status: "completed"` immediately (`0ms` render).
3. **Layer 1 Cache (City Geometry):** `osm_city_cache.py` checks `backend/data/city_cache/{city_slug}_{lat}_{lon}.json`. On miss, queries `Overpass API` for building footprints within `400m–600m` radius (capped at `<= 600` buildings per stop); on timeout/offline, generates deterministic procedural skyline JSON.
4. **Headless Render Execution:** Under `asyncio.Semaphore(1)`, `local_worker.py` (or direct `blender_tour_service.py` on native Windows) invokes:
   `blender.exe --background --factory-startup --threads <N> --python render_city_tour.py -- --plan <plan.json> --geo <geo.json> --out <out.mp4>`
   - Launches with `creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS` on Windows.
   - Parses `Fra:<current>` from `stdout` in real time to update `progress_pct` (`0..100`).
   - Enforces `300s` timeout and terminates the full process tree on timeout/cancellation.
5. **Scene Construction (`bpy` Static Scripts):**
   - `city_geometry_builder.py` merges all buildings per stop into **one `bmesh` object** (10x faster than per-building objects), applies lightweight procedural glass/stone/emissive-window materials, and places glowing landmark pins + sanitized 3D text titles.
   - `render_city_tour.py` animates a stylized 3D globe arc between cities, smoothly flies the camera along a `BezierCurve` with a `Track To` constraint, lights the scene with `Nishita Sky`, and encodes `MP4 (H.264, medium/fast preset)` sized `<= 50MB` (Telegram-compatible).

## Module Breakdown (`<= 200 LOC` per file)
1. `backend/app/api/blender_tour_schemas.py` (`<= 140 LOC`): Pydantic v2 models (`TourStop`, `TourVideoPlan`, `TourVideoRequest`, `TourVideoJobStatus`, `RenderProfile`).
2. `backend/app/services/blender_profiles.py` (`<= 120 LOC`): RTX 5060 hardware presets, thread-cap calculation, and `BLENDER_BIN_PATH` / `BLENDER_WORKER_URL` + `BLENDER_WORKER_SECRET` resolver.
3. `backend/app/services/osm_city_cache.py` (`<= 180 LOC`): Overpass API `400m–600m` fetcher, local JSON disk cache, and deterministic procedural skyline fallback.
4. `backend/app/tools/blender_tour_tools.py` (`<= 195 LOC`): Agent #40 scene/camera planner, coordinate resolver, label sanitizer (strips control chars/quotes), and MCP wrapper.
5. `backend/app/services/blender_tour_service.py` (`<= 200 LOC`): Async job store & dual-mode dispatcher — runs local `blender.exe` when native on Windows, or proxies via `httpx` (`X-Worker-Secret` + chunked MP4 streaming) to `BLENDER_WORKER_URL` when running in Docker/K8s/Render.
6. `backend/app/api/blender_tour_routes.py` (`<= 170 LOC`): FastAPI router (`GET /api/v1/tour-videos/capabilities`, `POST /api/v1/tour-videos`, `GET /api/v1/tour-videos/{job_id}`, `GET /api/v1/tour-videos/{job_id}/file` with `StreamingResponse`).
7. `backend/scripts/blender/local_worker.py` (`<= 195 LOC`): Lightweight Windows-native HTTP GPU Worker (`:8095`) verifying `X-Worker-Secret` via `hmac.compare_digest`, enforcing `Semaphore(1)` + `BELOW_NORMAL_PRIORITY_CLASS`, storing the two-layer cache on local SSD, and streaming MP4s back to K8s or Render.
8. `backend/scripts/blender/city_geometry_builder.py` (`<= 195 LOC`): Static `bpy`/`bmesh` single-mesh city generator, landmark pins, and procedural shaders.
9. `backend/scripts/blender/render_city_tour.py` (`<= 195 LOC`): Static `bpy` entry point configuring `EEVEE`/`OPTIX`, `24fps` `BezierCurve` camera, `Nishita Sky`, and `FFMPEG/H264` output.
10. `frontend/lib/validators/tourVideoSchemas.ts` (`<= 100 LOC`) & `frontend/app/api/tour-videos/[...path]/route.ts` (`<= 90 LOC`): Zod schemas and Next.js proxy.
11. `frontend/components/track-h/BlenderCityTourCard.tsx` (`<= 195 LOC`): On-demand RTL card with profile pills, live progress bar, HTML5 `<video>` preview, MP4 download, and graceful offline state.

## Deployment Matrix (Windows Native, Kubernetes & Render)
| Environment | Backend Runtime | Blender Execution Mode | Env Vars | Video Storage / RAM Safety |
| :--- | :--- | :--- | :--- | :--- |
| **Local Dev (Windows)** | Native Python / `start.bat` | Direct `blender.exe` or `local_worker.py` | `BLENDER_BIN_PATH` | Local SSD `backend/data/tour_videos/` (`7-day` TTL) |
| **Local Kubernetes (`k8s/`)** | `wanderlust-backend:local` (`1Gi` limit) | HTTP bridge to Windows `local_worker.py` | `k8s/01-config-and-secrets.yaml`: `BLENDER_WORKER_URL="http://host.docker.internal:8095"`, `BLENDER_WORKER_SECRET=""` (patched locally) | Worker SSD cache + chunked `StreamingResponse` (zero Blender in Docker image) |
| **Render (`render.yaml`)** | `runtime: python` (`512MB` RAM, ephemeral disk) | Optional HTTPS Tunnel (`cloudflared` / Tailscale Funnel) to Windows `local_worker.py`, or graceful offline fallback | `render.yaml`: `BLENDER_WORKER_URL` (`sync: false`), `BLENDER_WORKER_SECRET` (`sync: false`) | Zero disk reliance on Render; `httpx` chunked streaming keeps RAM flat; zero `bpy` in `requirements.txt` |

## Localization & Deployment
- **RTL & Hebrew Support:** UI labels in Hebrew RTL (`dir="rtl"`); 3D scene callout text supports English/transliterated landmark names by default with optional RTL-shaped Hebrew font path (`BLENDER_FONT_PATH`) so 3D text never renders reversed.
- **Graceful Offline Behavior:** When neither `BLENDER_BIN_PATH` nor a reachable `BLENDER_WORKER_URL` is available (e.g., Render while the laptop is offline), `GET /api/v1/tour-videos/capabilities` returns `{"available": false, "reason": "worker_offline"}` with HTTP `200`, and `POST /api/v1/tour-videos` returns a structured `503` without crashing or failing health checks.
