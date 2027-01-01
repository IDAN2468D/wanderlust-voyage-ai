"""Service layer dispatching Hotel 3D Twin jobs to RTX 5060 Worker or WebGL fallback."""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from collections.abc import AsyncIterator
from typing import Any

import httpx
from fastapi.responses import StreamingResponse

from app.api.hotel_twin_schemas import (
    HotelTwinAnalysis,
    HotelTwinJobResponse,
    HotelTwinRequest,
    RenderStatus,
)
from app.services.blender_profiles import resolve_worker_config
from app.services.hotel_twin_cpu_render import render_cpu_mp4
from app.tools.hotel_twin_tools import analyze_hotel_3d_twin

logger = logging.getLogger("hotel_twin_service")
WORKER_HEALTH_TIMEOUT_SEC = 3.0
WORKER_POST_TIMEOUT_SEC = 5.0
STREAM_CHUNK_BYTES = 64 * 1024

_twin_jobs: dict[str, dict[str, Any]] = {}
# Cache + single-flight: site and Telegram asking for the same hotel/date
# share ONE render instead of competing for the free-tier CPU.
_job_by_key: dict[str, str] = {}
_render_semaphore = asyncio.Semaphore(1)  # one CPU render at a time; rest queue
_MAX_CACHED_JOBS = 6


def _headers(secret: str) -> dict[str, str]:
    return {"X-Worker-Secret": secret} if secret else {}


def format_hotel_twin_sse_event(progress_pct: int, render_status: RenderStatus, extra: dict[str, Any] | None = None) -> str:
    """Emit structured [STAGE: HOTEL_3D_TWIN] SSE event frame."""
    payload: dict[str, Any] = {
        "stage": "HOTEL_3D_TWIN",
        "progress_pct": max(0, min(100, int(progress_pct))),
        "render_status": render_status,
    }
    if extra:
        payload.update(extra)
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


async def probe_worker_online(worker_url: str, secret: str) -> bool:
    """Check GPU Worker /health within 3 seconds (never raises)."""
    if not worker_url:
        return False
    try:
        async with httpx.AsyncClient(timeout=WORKER_HEALTH_TIMEOUT_SEC) as client:
            resp = await client.get(f"{worker_url}/health", headers=_headers(secret))
        return resp.status_code == 200 and bool(resp.json().get("blender_available", True))
    except (httpx.HTTPError, ValueError):
        return False


def _cache_key(req: HotelTwinRequest) -> str:
    return "|".join((req.hotel_name.strip().lower(), req.city.strip().lower(), req.check_in_date))


def _evict_old_jobs() -> None:
    """Keep at most _MAX_CACHED_JOBS finished jobs (video bytes in RAM)."""
    finished = [jid for jid, r in _twin_jobs.items() if r.get("render_status") in ("completed", "webgl_fallback")]
    for jid in finished[:-_MAX_CACHED_JOBS] if len(finished) > _MAX_CACHED_JOBS else []:
        _twin_jobs.pop(jid, None)
        for key, val in list(_job_by_key.items()):
            if val == jid:
                _job_by_key.pop(key, None)


def _start_cpu_job(analysis: HotelTwinAnalysis, req: HotelTwinRequest | None = None) -> HotelTwinAnalysis:
    """Queue CPU MP4 render, reusing a cached/in-flight job for the same hotel+date."""
    key = _cache_key(req) if req is not None else ""
    if key:
        existing = _twin_jobs.get(_job_by_key.get(key, ""))
        if existing is not None and existing.get("render_status") in ("queued", "rendering", "completed"):
            analysis.job_id = existing["job_id"]
            analysis.render_status = existing["render_status"]
            analysis.video_url = existing.get("video_url")
            analysis.fallback_used = True
            analysis.render_engine = "cpu_fallback"
            return analysis
    job_id = uuid.uuid4().hex[:12]
    rec: dict[str, Any] = {"job_id": job_id, "remote_id": "", "status": "queued",
                           "render_status": "queued", "progress_pct": 5, "video_url": None,
                           "error": None, "fallback_used": True, "render_engine": "cpu_fallback",
                           "video_bytes": None}
    _twin_jobs[job_id] = rec
    if key:
        _job_by_key[key] = job_id
    scene = analysis.scene_json

    async def _run() -> None:
        async with _render_semaphore:  # serialize: concurrent renders starve free CPU
            rec.update(status="rendering", render_status="rendering", progress_pct=20)
            try:
                rec["video_bytes"] = await asyncio.to_thread(
                    render_cpu_mp4, scene,
                    lambda pct: rec.update(progress_pct=max(rec["progress_pct"], pct)))
                rec.update(status="completed", render_status="completed", progress_pct=100,
                           video_url=f"/api/v1/hotels/3d-twin/{job_id}/file")
            except Exception as exc:  # noqa: BLE001 - degrade to WebGL, never crash request
                logger.warning("CPU hotel twin render failed: %s", exc)
                rec.update(status="failed", render_status="webgl_fallback", error=str(exc), render_engine="webgl")
                if key and _job_by_key.get(key) == job_id:
                    _job_by_key.pop(key, None)  # allow retry after failure
            _evict_old_jobs()

    asyncio.create_task(_run())
    analysis.job_id = job_id
    analysis.render_status = "queued"
    analysis.fallback_used = True
    analysis.render_engine = "cpu_fallback"
    return analysis


async def create_hotel_twin(req: HotelTwinRequest, live_network: bool = True) -> HotelTwinAnalysis:
    """Analyze hotel neighborhood and optionally dispatch GPU turntable MP4 render."""
    analysis = await analyze_hotel_3d_twin(req, live_network=live_network)
    if req.render_mode == "webgl_only" or analysis.scene_json is None:
        analysis.render_status = "webgl_fallback"
        analysis.fallback_used = True
        return analysis

    wurl, secret = resolve_worker_config()
    if not await probe_worker_online(wurl, secret):
        return _start_cpu_job(analysis, req)

    job_id = uuid.uuid4().hex[:12]
    try:
        async with httpx.AsyncClient(timeout=WORKER_POST_TIMEOUT_SEC) as client:
            resp = await client.post(
                f"{wurl}/render-hotel-twin",
                json={"scene": analysis.scene_json.model_dump()},
                headers=_headers(secret),
            )
            resp.raise_for_status()
            data = resp.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("GPU worker hotel twin dispatch failed: %s", exc)
        return _start_cpu_job(analysis, req)

    remote_id = str(data.get("job_id") or "")
    remote_status = str(data.get("status") or "queued")
    render_status: RenderStatus = "completed" if remote_status == "completed" else ("rendering" if remote_status == "rendering" else "queued")
    video_url = f"/api/v1/hotels/3d-twin/{job_id}/file" if render_status == "completed" else None

    _twin_jobs[job_id] = {
        "job_id": job_id,
        "remote_id": remote_id,
        "status": remote_status,
        "render_status": render_status,
        "progress_pct": int(data.get("progress_pct", 0)),
        "video_url": video_url,
        "error": data.get("error"),
        "render_engine": "blender_gpu",
    }
    analysis.job_id = job_id
    analysis.render_status = render_status
    analysis.video_url = video_url
    analysis.render_engine = "blender_gpu"
    return analysis


async def get_hotel_twin_job(job_id: str) -> HotelTwinJobResponse | None:
    """Poll remote GPU worker for job progress or return cached terminal state."""
    rec = _twin_jobs.get(job_id)
    if not rec:
        return None
    if rec.get("render_status") in ("queued", "rendering") and rec.get("remote_id"):
        wurl, secret = resolve_worker_config()
        try:
            async with httpx.AsyncClient(timeout=WORKER_POST_TIMEOUT_SEC) as client:
                resp = await client.get(f"{wurl}/jobs/{rec['remote_id']}", headers=_headers(secret))
            if resp.status_code == 200:
                data = resp.json()
                st = str(data.get("status") or rec["status"])
                rec["status"] = st
                rec["progress_pct"] = int(data.get("progress_pct", rec["progress_pct"]))
                rec["error"] = data.get("error")
                if st == "completed":
                    rec["render_status"] = "completed"
                    rec["video_url"] = f"/api/v1/hotels/3d-twin/{job_id}/file"
                elif st == "rendering":
                    rec["render_status"] = "rendering"
                elif st == "failed":
                    rec["render_status"] = "webgl_fallback"
                    rec["fallback_used"] = True
        except (httpx.HTTPError, ValueError):
            rec["render_status"] = "webgl_fallback"
            rec["fallback_used"] = True
    return HotelTwinJobResponse(
        job_id=job_id,
        render_status=rec["render_status"],
        progress_pct=rec.get("progress_pct", 0),
        video_url=rec.get("video_url"),
        error=rec.get("error"),
        fallback_used=bool(rec.get("fallback_used", False)),
        render_engine=rec.get("render_engine", "webgl"),
    )


async def stream_hotel_twin_video(job_id: str) -> StreamingResponse | None:
    """Stream completed turntable MP4 from GPU worker in 64KB chunks."""
    rec = _twin_jobs.get(job_id)
    if not rec or rec.get("render_status") != "completed":
        return None
    if rec.get("video_bytes"):
        data = rec["video_bytes"]
        return StreamingResponse(iter([data]), media_type="video/mp4",
                                 headers={"Content-Length": str(len(data))})
    if not rec.get("remote_id"):
        return None
    wurl, secret = resolve_worker_config()

    async def _iter_remote() -> AsyncIterator[bytes]:
        async with httpx.AsyncClient(timeout=60.0) as c, c.stream("GET", f"{wurl}/jobs/{rec['remote_id']}/file", headers=_headers(secret)) as r:
            r.raise_for_status()
            async for chunk in r.aiter_bytes(STREAM_CHUNK_BYTES):
                yield chunk

    return StreamingResponse(_iter_remote(), media_type="video/mp4")
