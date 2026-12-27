"""Dual-mode async Blender 5.3 render service with Semaphore(1) and caching."""

from __future__ import annotations

import asyncio
import json
import logging
import re
import sys
import time
import uuid
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import httpx
from fastapi.responses import StreamingResponse

from app.api.blender_tour_schemas import (
    TourVideoCapabilities,
    TourVideoJobStatus,
    TourVideoPlan,
    TourVideoRequest,
)
from app.services.blender_profiles import (
    RENDER_PROFILES,
    get_cpu_thread_cap,
    get_windows_creation_flags,
    resolve_blender_bin,
    resolve_worker_config,
)
from app.services.osm_city_cache import fetch_city_geometry
from app.tools.blender_tour_tools import build_tour_video_plan

logger = logging.getLogger("blender_tour_service")
BACKEND_ROOT = Path(__file__).resolve().parents[2]
TOUR_VIDEOS_DIR = BACKEND_ROOT / "data" / "tour_videos"
RENDER_SCRIPT = BACKEND_ROOT / "scripts" / "blender" / "render_city_tour.py"
CACHE_TTL_SEC = 7 * 24 * 3600
RENDER_TIMEOUT_SEC = 300
STREAM_CHUNK_BYTES = 64 * 1024
FRAME_RE = re.compile(r"(?:Video append frame |Fra:)(\d+)")
_render_sem = asyncio.Semaphore(1)
_jobs: dict[str, dict[str, Any]] = {}


class WorkerOfflineError(RuntimeError):
    """Raised when neither local Blender nor a reachable GPU Worker is available."""


def parse_blender_progress(line: str, total_frames: int) -> int | None:
    """Parse 'Video append frame <N>' and 'Fra:<N>' lines into 0..100%."""
    match = FRAME_RE.search(line)
    return max(0, min(100, int(int(match.group(1)) * 100 / max(1, total_frames)))) if match else None


def cleanup_expired_videos(ttl_sec: int = CACHE_TTL_SEC) -> int:
    """Remove cached MP4 files older than ttl_sec (7-day default)."""
    if not TOUR_VIDEOS_DIR.exists():
        return 0
    cutoff, removed = time.time() - ttl_sec, 0
    for mp4 in TOUR_VIDEOS_DIR.glob("*.mp4"):
        if mp4.stat().st_mtime < cutoff:
            mp4.unlink(missing_ok=True)
            removed += 1
    return removed


def _headers(secret: str) -> dict[str, str]:
    return {"X-Worker-Secret": secret} if secret else {}


def _to_status(rec: dict[str, Any]) -> TourVideoJobStatus:
    return TourVideoJobStatus(**{k: rec.get(k) for k in TourVideoJobStatus.model_fields if k in rec})


def get_capabilities() -> TourVideoCapabilities:
    """Inspect local Blender binary or remote GPU Worker health (never raises)."""
    profiles = list(RENDER_PROFILES)
    blender_bin = resolve_blender_bin()
    if blender_bin and RENDER_SCRIPT.is_file():
        return TourVideoCapabilities(available=True, mode="local", profiles=profiles, blender_path=blender_bin)
    wurl, secret = resolve_worker_config()
    if wurl:
        try:
            with httpx.Client(timeout=5.0) as client:
                resp = client.get(f"{wurl}/health", headers=_headers(secret))
            if resp.status_code == 200 and resp.json().get("blender_available", True):
                return TourVideoCapabilities(available=True, mode="worker", profiles=profiles)
        except (httpx.HTTPError, ValueError):
            logger.debug("Blender worker health probe failed for %s", wurl)
    return TourVideoCapabilities(available=False, mode="offline", reason="worker_offline", profiles=profiles)


async def _kill_process_tree(proc: asyncio.subprocess.Process) -> None:
    if sys.platform == "win32" and proc.pid:
        k = await asyncio.create_subprocess_exec("taskkill", "/T", "/F", "/PID", str(proc.pid), stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
        await k.wait()
    else:
        proc.kill()
    await proc.wait()


async def _run_local_blender(job_id: str, plan: TourVideoPlan, geo: dict[str, Any], mp4: Path, bin_path: str) -> None:
    TOUR_VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
    pf, gf = TOUR_VIDEOS_DIR / f"{job_id}_plan.json", TOUR_VIDEOS_DIR / f"{job_id}_geo.json"
    pf.write_text(plan.model_dump_json(), encoding="utf-8")
    gf.write_text(json.dumps(geo, ensure_ascii=False), encoding="utf-8")
    cmd = [bin_path, "--background", "--factory-startup", "--python-exit-code", "1", "--threads", str(get_cpu_thread_cap()), "--python", str(RENDER_SCRIPT), "--", "--plan", str(pf), "--geo", str(gf), "--out", str(mp4)]
    async with _render_sem:
        _jobs[job_id]["status"] = "rendering"
        proc = await asyncio.create_subprocess_exec(*cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT, creationflags=get_windows_creation_flags())
        try:
            async def _read() -> None:
                assert proc.stdout is not None
                async for raw in proc.stdout:
                    pct = parse_blender_progress(raw.decode("utf-8", errors="ignore"), plan.total_frames)
                    if pct is not None:
                        _jobs[job_id]["progress_pct"] = min(99, pct)

            await asyncio.wait_for(_read(), timeout=RENDER_TIMEOUT_SEC)
            rc = await proc.wait()
            if rc != 0 or not mp4.is_file():
                _jobs[job_id].update(status="failed", error=f"Blender exited with code {rc}")
            else:
                _jobs[job_id].update(status="completed", progress_pct=100, video_url=f"/api/v1/tour-videos/{job_id}/file", file_size_bytes=mp4.stat().st_size)
        except TimeoutError:
            await _kill_process_tree(proc)
            _jobs[job_id].update(status="failed", error="Render timed out (300s)")
        finally:
            pf.unlink(missing_ok=True)
            gf.unlink(missing_ok=True)
            cleanup_expired_videos()


async def submit_tour_video_job(req: TourVideoRequest) -> TourVideoJobStatus:
    """Validate plan, check SHA-256 cache (0ms hit), and dispatch render job."""
    plan = build_tour_video_plan(req.stops, req.profile, req.title, req.trip_id, req.lighting)
    job_id, mp4 = uuid.uuid4().hex[:12], TOUR_VIDEOS_DIR / f"tour_{plan.plan_hash[:20]}.mp4"
    url = f"/api/v1/tour-videos/{job_id}/file"
    if mp4.is_file() and (time.time() - mp4.stat().st_mtime) < CACHE_TTL_SEC:
        _jobs[job_id] = {"job_id": job_id, "status": "completed", "profile": plan.profile, "progress_pct": 100, "cached": True, "video_url": url, "file_size_bytes": mp4.stat().st_size, "plan_hash": plan.plan_hash, "file": str(mp4), "mode": "local"}
        return _to_status(_jobs[job_id])
    caps = get_capabilities()
    if not caps.available:
        raise WorkerOfflineError("worker_offline")
    geo = {s.slug: await fetch_city_geometry(s.city, s.landmark, s.lat, s.lon) for s in plan.stops}
    if caps.mode == "local" and caps.blender_path:
        _jobs[job_id] = {"job_id": job_id, "status": "queued", "profile": plan.profile, "progress_pct": 0, "cached": False, "plan_hash": plan.plan_hash, "file": str(mp4), "mode": "local"}
        asyncio.create_task(_run_local_blender(job_id, plan, geo, mp4, caps.blender_path))
        return _to_status(_jobs[job_id])
    wurl, secret = resolve_worker_config()
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(f"{wurl}/render", json={"plan": plan.model_dump(), "geo": geo}, headers=_headers(secret))
        resp.raise_for_status()
        data = resp.json()
    _jobs[job_id] = {"job_id": job_id, "remote_id": data["job_id"], "status": data.get("status", "queued"), "profile": plan.profile, "progress_pct": int(data.get("progress_pct", 0)), "cached": bool(data.get("cached", False)), "plan_hash": plan.plan_hash, "mode": "worker", "video_url": url if data.get("status") == "completed" else None}
    return _to_status(_jobs[job_id])


async def get_tour_video_job(job_id: str) -> TourVideoJobStatus | None:
    """Return current job status, polling remote worker when active."""
    rec = _jobs.get(job_id)
    if not rec:
        return None
    if rec.get("mode") == "worker" and rec["status"] in {"queued", "rendering"}:
        wurl, secret = resolve_worker_config()
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{wurl}/jobs/{rec['remote_id']}", headers=_headers(secret))
        if resp.status_code == 200:
            data = resp.json()
            rec.update(status=data.get("status", rec["status"]), progress_pct=int(data.get("progress_pct", rec["progress_pct"])), error=data.get("error"))
            if rec["status"] == "completed":
                rec["video_url"] = f"/api/v1/tour-videos/{job_id}/file"
    return _to_status(rec)


async def stream_tour_video_response(job_id: str) -> StreamingResponse | None:
    """Stream MP4 in 64KB chunks (safe for Render 512MB RAM)."""
    rec = _jobs.get(job_id)
    if not rec or rec.get("status") != "completed":
        return None
    if rec.get("mode") == "local":
        mp4 = Path(rec["file"])
        if not mp4.is_file():
            return None
        def _iter_file() -> Any:
            with mp4.open("rb") as fh:
                while chunk := fh.read(STREAM_CHUNK_BYTES):
                    yield chunk
        return StreamingResponse(_iter_file(), media_type="video/mp4", headers={"Content-Length": str(mp4.stat().st_size), "Content-Disposition": f'inline; filename="{mp4.name}"'})
    wurl, secret = resolve_worker_config()
    async def _iter_remote() -> AsyncIterator[bytes]:
        async with httpx.AsyncClient(timeout=120.0) as c, c.stream("GET", f"{wurl}/jobs/{rec['remote_id']}/file", headers=_headers(secret)) as r:
            r.raise_for_status()
            async for chunk in r.aiter_bytes(STREAM_CHUNK_BYTES):
                yield chunk
    return StreamingResponse(_iter_remote(), media_type="video/mp4")
