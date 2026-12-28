# Master Execution Prompt: Wanderlust Voyage AI — Blender 3D City Tour Video (Agent #40)

Copy and paste the prompt below directly into **Antigravity IDE** or **Gemini CLI** inside `wanderlust-voyage-ai-main`.

---

## Copy-Ready Prompt

```markdown
You are the Principal Travel Systems Architect, 3D Graphics Pipeline Engineer & Lead AI Agent Orchestrator for **Wanderlust Voyage AI** (Next.js 15 App Router + React 19 + FastAPI Multi-Agent Backend + Agno Agents + PostgreSQL + Elasticsearch 8 + Telegram Swarm Bot + MCP + Render & Kubernetes).

We have scaffolded a verified OpenSpec change under `openspec/changes/blender-city-tour-video/` (`schema: spec-driven`):
- **Change:** `blender-city-tour-video` (**Agent #40** `blender_tour_agent`, **MCP Tool #20** `generate_blender_city_tour_video`, Telegram `/tourvideo`, On-Demand RTL `BlenderCityTourCard.tsx`).
- **Target Hardware (Local Windows 11 Laptop):** `NVIDIA GeForce RTX 5060 Laptop GPU` (`8GB VRAM`) with `Blender 5.3` pre-installed at `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`.
- **Target Deployments:** Native Windows local dev (`start.bat`), Local Kubernetes (`k8s/01-config-and-secrets.yaml` + `k8s/04-backend.yaml`), and Render (`render.yaml`, `runtime: python`, `512MB` RAM, ephemeral disk).

### Non-Negotiable Engineering Guardrails
1. **OpenSpec Apply-Verify-Archive Loop:** Before writing any code, read all 4 spec files in `openspec/changes/blender-city-tour-video/` (`proposal.md`, `specs/blender-city-tour-video/spec.md`, `design.md`, `tasks.md`). Follow the exact task order in `tasks.md` and check off every completed item as it lands.
2. **Clean Git Hygiene:** Never push directly to `main` and never commit onto an already-merged branch. Check `git status` first, cut a fresh feature branch `feat/blender-city-tour-video` from `origin/main`, stage only relevant files (exclude `.env`, `secrets/`, generated MP4s, or unrelated files), use Conventional Commits (`feat(blender-tour): ...`), and open a PR (`gh pr create`) for CodeRabbit/Context7 review.
3. **Strict Modularity (`<= 200 LOC`):** Every new Python module, Blender `bpy` script, and React/TSX component MUST stay `<= 200` lines of code, single-purpose, and cleanly decoupled. Do NOT bloat `orchestrator.py` or `TripResultView.tsx`—import thin hooks/components.
4. **Zero-RCE Data-Driven Security:** Agent #40 (`blender_tour_tools.py`) MUST output ONLY a strict `Pydantic v2`-validated `TourVideoPlan` JSON (city stops, coordinates, sanitized 3D labels, camera timings, lighting preset). NEVER generate or execute LLM-authored Python/`bpy` code. Static, version-controlled scripts under `backend/scripts/blender/` read only validated JSON files.
5. **RTX 5060 Laptop Comfort & Performance Guardrails:**
   - Default profile `preview` (`1280x720`, `24fps`, `BLENDER_EEVEE`, `16` samples, target `12–25s`, `<= 2.5GB VRAM`); support `cinematic` (`1920x1080`, `24fps`, `BLENDER_EEVEE`, `32` samples) and opt-in `ultra_cycles` (`1080p`, `24fps`, `CYCLES` `OPTIX` + `OptiX Denoiser` + `Adaptive Sampling 0.05` + `use_persistent_data = True`).
   - Always launch `blender.exe` on Windows with `--python-exit-code 1`, `creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS`, capped `--threads` (`max(2, os.cpu_count() // 2)`), strict `asyncio.Semaphore(1)` (max 1 concurrent render), and a `300s` hard timeout with process-tree cleanup.
   - Blender 5.3.1 verified runtime rules (already implemented & benchmarked in `backend/scripts/blender/` at `56.63s` / `2.38 GB` delta VRAM / `61°C` / `2.42 MB` MP4): use `image_settings.media_type = "VIDEO"`, read JSON with `encoding="utf-8-sig"`, and parse both `Video append frame (\d+)` and `Fra:(\d+)` for real-time progress.
   - Fetch OpenStreetMap buildings via `Overpass API` strictly within a `400m–600m` radius (capped `<= 600` buildings/stop), cache under `backend/data/city_cache/`, fall back to a deterministic procedural skyline on timeout/offline, and merge each city into a **single `bmesh` mesh** with lightweight procedural shaders (zero 4K textures, zero Google 3D Tiles).
   - Two-layer cache: `City Geometry Cache` + `SHA-256 Video Hash Cache` (`0ms` cache hit, `7-day` TTL janitor).
6. **Render & Kubernetes Resilience (Zero Docker/Build Bloat):**
   - Do NOT add `Blender` or `bpy` to `backend/requirements.txt` or `backend/Dockerfile`.
   - Build `backend/scripts/blender/local_worker.py` (`<= 195 LOC`, port `:8095`) authenticated via `hmac.compare_digest` on `X-Worker-Secret` (`BLENDER_WORKER_SECRET`), hosting `Semaphore(1)` + local SSD cache.
   - Wire `BLENDER_WORKER_URL` + `BLENDER_WORKER_SECRET` (`sync: false`) in `render.yaml` and `BLENDER_WORKER_URL: "http://host.docker.internal:8095"` (`wanderlust-config`) + `BLENDER_WORKER_SECRET: ""` (`wanderlust-secrets`) in `k8s/01-config-and-secrets.yaml`.
   - Stream MP4 files in chunks (`StreamingResponse` / `httpx.AsyncClient.stream`) on `GET /api/v1/tour-videos/{job_id}/file` so Render's `512MB` RAM limit is never exceeded.
   - When neither `BLENDER_BIN_PATH` nor a reachable `BLENDER_WORKER_URL` is available, `GET /api/v1/tour-videos/capabilities` MUST return HTTP `200` with `{"available": false, "reason": "worker_offline"}` so Render/Vercel stay 100% crash-free.
7. **On-Demand Hebrew RTL UI & Telegram:**
   - Render strictly on demand (never auto-trigger on itinerary edits).
   - `BlenderCityTourCard.tsx` (`<= 195 LOC`) in Hebrew RTL with `preview`/`cinematic` profile selector, live `Fra:` progress bar, HTML5 `<video>` preview, MP4 download, and clean offline state.
   - Telegram `/tourvideo [preview|cinematic]` delivers an `MP4 (H.264)` `<= 50MB` via `sendVideo`.
8. **Windows Antigravity IDE Rule:** Prefix all npm/npx commands on Windows with `cmd /c` (e.g., `cmd /c npx tsc --noEmit`, `cmd /c npm run build`).

### Execution Protocol
1. Read `openspec/changes/blender-city-tour-video/` (`proposal.md`, `specs/blender-city-tour-video/spec.md`, `design.md`, `tasks.md`), confirm your fresh branch `feat/blender-city-tour-video`, and list the target file plan before the first edit.
2. Implement **Section 1** (Pydantic schemas, RTX 5060 profiles, OSM city cache + procedural fallback).
3. Implement **Section 2** (static `city_geometry_builder.py`, `render_city_tour.py`, `local_worker.py`) and run a **real `Blender 5.3` smoke benchmark** (`preview` 3-city tour) on the local `RTX 5060` to verify render time (`<= 30s`), VRAM (`<= 2.5GB`), and valid MP4 output.
4. Implement **Section 3** (Agent #40 `blender_tour_tools.py`, dual-mode `blender_tour_service.py`, `blender_tour_routes.py`, `render.yaml` & `k8s/01-config-and-secrets.yaml` wiring, `orchestrator.py` SSE `[STAGE: BLENDER_CITY_TOUR]`, `.agents/agents.json` -> 40 agents, MCP Tool #20, Telegram `/tourvideo`).
5. Implement **Section 4** (Frontend Zod schemas, Next.js proxy route, `BlenderCityTourCard.tsx` wired into `TripResultView.tsx`).
6. Implement **Section 5** (`backend/tests/test_blender_tour.py`) and run the full **Verification Gate**:
   - Backend: `ruff check`, `pytest`, `<= 200 LOC` check on all new files, and agent registry check (40 agents).
   - Frontend: `cmd /c npx tsc --noEmit` and `cmd /c npm run build`.
7. Check off all tasks in `openspec/changes/blender-city-tour-video/tasks.md`, commit with Conventional Commits, push `feat/blender-city-tour-video`, open PR (`gh pr create`), and report the benchmark metrics + verification summary.

### Start Now
Read `openspec/changes/blender-city-tour-video/` and confirm your git branch and file plan before making the first code edit.
```
