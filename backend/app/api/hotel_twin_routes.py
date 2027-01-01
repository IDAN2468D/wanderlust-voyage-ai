"""FastAPI routes for Hotel 3D Sun, Noise & Walkability Twin (Agent #48)."""

from __future__ import annotations

from collections.abc import AsyncIterator

from fastapi import APIRouter, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse

from app.api.hotel_twin_schemas import (
    HotelTwinAnalysis,
    HotelTwinJobResponse,
    HotelTwinRequest,
)
from app.services.hotel_twin_service import (
    create_hotel_twin,
    format_hotel_twin_sse_event,
    get_hotel_twin_job,
    stream_hotel_twin_video,
)

router = APIRouter(prefix="/v1/hotels/3d-twin", tags=["Hotel 3D Twin"])


@router.post("", response_model=HotelTwinAnalysis, status_code=200)
async def post_hotel_3d_twin(
    payload: HotelTwinRequest,
    request: Request,
    stream: bool = Query(default=False, description="Stream SSE [STAGE: HOTEL_3D_TWIN] events"),
) -> HotelTwinAnalysis | StreamingResponse:
    """Analyze hotel sunlight/noise/slope and dispatch GPU turntable or WebGL fallback."""
    wants_sse = stream or "text/event-stream" in request.headers.get("accept", "").lower()
    if wants_sse:
        async def _events() -> AsyncIterator[str]:
            yield format_hotel_twin_sse_event(10, "rendering")
            result = await create_hotel_twin(payload)
            pct = 100 if result.render_status in ("completed", "webgl_fallback") else 35
            yield format_hotel_twin_sse_event(pct, result.render_status, {"analysis": result.model_dump()})

        return StreamingResponse(_events(), media_type="text/event-stream")

    return await create_hotel_twin(payload)


@router.get("/{job_id}", response_model=HotelTwinJobResponse, status_code=200)
async def get_hotel_3d_twin_status(job_id: str) -> HotelTwinJobResponse:
    """Retrieve status/progress for an analytical hotel 3D turntable render job."""
    job = await get_hotel_twin_job(job_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Hotel 3D twin job '{job_id}' not found.",
        )
    return job


@router.get("/{job_id}/file", status_code=200)
async def download_hotel_3d_twin_video(job_id: str) -> StreamingResponse:
    """Stream the completed 6s 720p turntable MP4 from the GPU worker."""
    resp = await stream_hotel_twin_video(job_id)
    if resp is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Hotel 3D twin video for job '{job_id}' is not ready.",
        )
    return resp
