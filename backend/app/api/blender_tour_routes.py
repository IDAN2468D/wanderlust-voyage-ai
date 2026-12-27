"""FastAPI router for Blender 3D City Tour Video (Agent #40)."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import JSONResponse, StreamingResponse

from app.api.blender_tour_schemas import (
    TourVideoCapabilities,
    TourVideoJobStatus,
    TourVideoRequest,
)
from app.services.blender_tour_service import (
    WorkerOfflineError,
    get_capabilities,
    get_tour_video_job,
    stream_tour_video_response,
    submit_tour_video_job,
)

logger = logging.getLogger("blender_tour_routes")
router = APIRouter(prefix="/v1/tour-videos", tags=["Blender City Tour"])


@router.get("/capabilities", response_model=TourVideoCapabilities, status_code=200)
async def tour_video_capabilities() -> TourVideoCapabilities:
    """Always returns HTTP 200 describing local/worker/offline availability."""
    return get_capabilities()


@router.post("", response_model=TourVideoJobStatus, status_code=200)
async def create_tour_video(payload: TourVideoRequest) -> TourVideoJobStatus | JSONResponse:
    """Queue a 3D city tour MP4 render or return a 0ms SHA-256 cache hit."""
    try:
        return await submit_tour_video_job(payload)
    except WorkerOfflineError:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "available": False,
                "reason": "worker_offline",
                "detail": "Blender GPU worker is currently offline.",
            },
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get("/{job_id}", response_model=TourVideoJobStatus, status_code=200)
async def fetch_tour_video_status(job_id: str) -> TourVideoJobStatus:
    """Retrieve live progress percentage and status for a tour render job."""
    job = await get_tour_video_job(job_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tour video job '{job_id}' not found.",
        )
    return job


@router.get("/{job_id}/file", status_code=200)
async def download_tour_video_file(job_id: str) -> StreamingResponse:
    """Stream the completed MP4 file in chunks (Render 512MB RAM safe)."""
    response = await stream_tour_video_response(job_id)
    if response is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tour video file for job '{job_id}' is not ready.",
        )
    return response
