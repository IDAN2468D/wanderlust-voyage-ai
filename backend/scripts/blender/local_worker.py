"""Native Windows Local GPU Worker (:8095) for Blender 5.3 city tour renders.

Bridges Kubernetes (`http://host.docker.internal:8095`) and Render (HTTPS tunnel)
to local Blender 5.3 + RTX 5060 Laptop GPU without bundling Blender into Docker.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import os
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

DEFAULT_BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
BLENDER_BIN = os.getenv("BLENDER_BIN_PATH", DEFAULT_BLENDER)
WORKER_SECRET = os.getenv("BLENDER_WORKER_SECRET", "")
SCRIPT_DIR = Path(__file__).resolve().parent
RENDER_SCRIPT = SCRIPT_DIR / "render_city_tour.py"
HOTEL_TWIN_SCRIPT = SCRIPT_DIR / "render_hotel_twin.py"
DATA_DIR = SCRIPT_DIR.parent.parent / "data" / "tour_videos"
CACHE_TTL_SEC = 7 * 24 * 3600
RENDER_TIMEOUT_SEC = 900
HOTEL_TWIN_TIMEOUT_SEC = 180
FRAME_RE = re.compile(r"(?:Video append frame |Fra:)(\d+)")

app = FastAPI(title="Wanderlust Blender 5.3 GPU Worker", version="1.0.0")
_render_sem = asyncio.Semaphore(1)
_jobs: dict[str, dict[str, Any]] = {}


class WorkerRenderRequest(BaseModel):
    plan: dict[str, Any] = Field(..., description="Validated TourVideoPlan JSON")
    geo: dict[str, Any] = Field(default_factory=dict, description="City geometry JSON")


class WorkerHotelTwinRequest(BaseModel):
    scene: dict[str, Any] = Field(..., description="Validated HotelTwinSceneJSON (Zero-RCE)")


def _verify_secret(x_worker_secret: str | None) -> None:
    if not WORKER_SECRET:
        return
    if not x_worker_secret or not hmac.compare_digest(x_worker_secret, WORKER_SECRET):
        raise HTTPException(status_code=401, detail="Invalid worker secret")


def _cleanup_old_cache() -> None:
    if not DATA_DIR.exists():
        return
    cutoff = time.time() - CACHE_TTL_SEC
    for f in DATA_DIR.glob("*.mp4"):
        if f.stat().st_mtime < cutoff:
            f.unlink(missing_ok=True)


def _plan_hash(plan: dict[str, Any]) -> str:
    provided = str(plan.get("plan_hash") or "").strip()
    if len(provided) >= 20 and all(c in "0123456789abcdef" for c in provided.lower()):
        return provided.lower()[:20]
    stable = {k: v for k, v in plan.items() if k != "plan_id"}
    canonical = json.dumps(stable, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:20]


async def _run_blender_job(job_id: str, plan: dict[str, Any], geo: dict[str, Any], mp4: Path) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    plan_file = DATA_DIR / f"{job_id}_plan.json"
    geo_file = DATA_DIR / f"{job_id}_geo.json"
    plan_file.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    geo_file.write_text(json.dumps(geo, ensure_ascii=False), encoding="utf-8")

    prof = plan.get("profile_config", {})
    raw_frames = max(48, int(prof.get("fps", 24)) * int(plan.get("duration_sec", 15)))
    total_frames = min(raw_frames, 144) if prof.get("engine") == "CYCLES" else min(raw_frames, 240)
    threads = max(2, (os.cpu_count() or 8) // 2)
    flags = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0)

    cmd = [
        BLENDER_BIN,
        "--background",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--threads",
        str(threads),
        "--python",
        str(RENDER_SCRIPT),
        "--",
        "--plan",
        str(plan_file),
        "--geo",
        str(geo_file),
        "--out",
        str(mp4),
    ]

    async with _render_sem:
        _jobs[job_id]["status"] = "rendering"
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            creationflags=flags,
        )
        try:
            async def _read_progress() -> None:
                assert proc.stdout is not None
                async for raw in proc.stdout:
                    line = raw.decode("utf-8", errors="ignore")
                    match = FRAME_RE.search(line)
                    if match:
                        cur = int(match.group(1))
                        _jobs[job_id]["progress_pct"] = min(99, int(cur * 100 / total_frames))

            await asyncio.wait_for(_read_progress(), timeout=RENDER_TIMEOUT_SEC)
            rc = await proc.wait()
            if rc != 0 or not mp4.exists():
                mp4.unlink(missing_ok=True)
                _jobs[job_id].update({"status": "failed", "error": f"Blender exited with {rc}"})
            else:
                _jobs[job_id].update({"status": "completed", "progress_pct": 100, "file": str(mp4)})
        except TimeoutError:
            proc.kill()
            await proc.wait()
            mp4.unlink(missing_ok=True)
            _jobs[job_id].update({"status": "failed", "error": "Render timed out"})
        finally:
            plan_file.unlink(missing_ok=True)
            geo_file.unlink(missing_ok=True)
            _cleanup_old_cache()


@app.get("/health")
async def health() -> dict[str, Any]:
    available = Path(BLENDER_BIN).exists() and RENDER_SCRIPT.exists()
    return {"status": "ok" if available else "unavailable", "blender_available": available}


@app.post("/render")
async def enqueue_render(
    req: WorkerRenderRequest,
    x_worker_secret: str | None = Header(default=None),
) -> dict[str, Any]:
    _verify_secret(x_worker_secret)
    if not Path(BLENDER_BIN).exists():
        raise HTTPException(status_code=503, detail="Blender executable not found on worker")

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    h = _plan_hash(req.plan)
    cached_mp4 = DATA_DIR / f"tour_{h}.mp4"
    job_id = uuid.uuid4().hex[:12]

    if cached_mp4.exists() and (time.time() - cached_mp4.stat().st_mtime) < CACHE_TTL_SEC:
        _jobs[job_id] = {
            "job_id": job_id,
            "status": "completed",
            "progress_pct": 100,
            "cached": True,
            "file": str(cached_mp4),
        }
        return _jobs[job_id]

    _jobs[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "progress_pct": 0,
        "cached": False,
        "file": str(cached_mp4),
    }
    asyncio.create_task(_run_blender_job(job_id, req.plan, req.geo, cached_mp4))
    return _jobs[job_id]


@app.post("/render-hotel-twin")
async def enqueue_hotel_twin(
    req: WorkerHotelTwinRequest,
    x_worker_secret: str | None = Header(default=None),
) -> dict[str, Any]:
    _verify_secret(x_worker_secret)
    if req.scene.get("schema_version") != "1.0":
        raise HTTPException(status_code=400, detail="Invalid HotelTwinSceneJSON schema_version")
    if not Path(BLENDER_BIN).exists() or not HOTEL_TWIN_SCRIPT.exists():
        raise HTTPException(status_code=503, detail="Hotel twin Blender renderer unavailable")
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    job_id = uuid.uuid4().hex[:12]
    mp4 = DATA_DIR / f"hotel_twin_{job_id}.mp4"
    _jobs[job_id] = {"job_id": job_id, "status": "queued", "progress_pct": 0, "cached": False, "file": str(mp4)}

    async def _run_twin() -> None:
        scene_file = DATA_DIR / f"{job_id}_scene.json"
        scene_file.write_text(json.dumps(req.scene, ensure_ascii=True), encoding="utf-8")
        threads = max(2, (os.cpu_count() or 8) // 2)
        flags = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0)
        cmd = [
            BLENDER_BIN, "--background", "--factory-startup", "--python-exit-code", "1",
            "--threads", str(threads), "--python", str(HOTEL_TWIN_SCRIPT),
            "--", "--scene", str(scene_file), "--out", str(mp4),
        ]
        async with _render_sem:
            _jobs[job_id]["status"] = "rendering"
            proc = await asyncio.create_subprocess_exec(
                *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT, creationflags=flags
            )
            try:
                async def _read() -> None:
                    assert proc.stdout is not None
                    async for raw in proc.stdout:
                        m = FRAME_RE.search(raw.decode("utf-8", errors="ignore"))
                        if m:
                            _jobs[job_id]["progress_pct"] = min(99, int(int(m.group(1)) * 100 / 144))

                await asyncio.wait_for(_read(), timeout=HOTEL_TWIN_TIMEOUT_SEC)
                rc = await proc.wait()
                if rc != 0 or not mp4.exists():
                    mp4.unlink(missing_ok=True)
                    _jobs[job_id].update({"status": "failed", "error": f"Blender exited with {rc}"})
                else:
                    _jobs[job_id].update({"status": "completed", "progress_pct": 100, "file": str(mp4)})
            except TimeoutError:
                proc.kill()
                await proc.wait()
                mp4.unlink(missing_ok=True)
                _jobs[job_id].update({"status": "failed", "error": "Hotel twin render timed out"})
            finally:
                scene_file.unlink(missing_ok=True)
                _cleanup_old_cache()

    asyncio.create_task(_run_twin())
    return {k: v for k, v in _jobs[job_id].items() if k != "file"}


@app.get("/jobs/{job_id}")
async def get_job(job_id: str, x_worker_secret: str | None = Header(default=None)) -> dict[str, Any]:
    _verify_secret(x_worker_secret)
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {k: v for k, v in job.items() if k != "file"}


@app.get("/jobs/{job_id}/file")
async def get_job_file(job_id: str, x_worker_secret: str | None = Header(default=None)) -> FileResponse:
    _verify_secret(x_worker_secret)
    job = _jobs.get(job_id)
    if not job or job.get("status") != "completed":
        raise HTTPException(status_code=404, detail="Rendered file not ready")
    mp4 = Path(job["file"])
    if not mp4.exists():
        raise HTTPException(status_code=404, detail="Rendered file missing")
    return FileResponse(mp4, media_type="video/mp4", filename=mp4.name)


if __name__ == "__main__":
    import logging

    import uvicorn

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if sys.stdout is None or sys.stderr is None:
        log_fh = (DATA_DIR / "worker.log").open("a", encoding="utf-8", buffering=1)
        sys.stdout = log_fh
        sys.stderr = log_fh
        logging.basicConfig(stream=log_fh, level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
        uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("BLENDER_WORKER_PORT", "8095")), log_config=None)
    else:
        uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("BLENDER_WORKER_PORT", "8095")))
