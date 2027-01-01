"""FastAPI router for Aircraft & Smart Seat Intelligence Advisor (Agent #58)."""

from __future__ import annotations

import json
from typing import AsyncGenerator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.api.aircraft_seat_schemas import SeatAdvisorRequest, SeatAdvisorResponse
from app.tools.aircraft_seat_tools import (
    format_seat_advisor_sse,
    list_supported_fleet,
    recommend_aircraft_seats,
)

router = APIRouter(prefix="/v1/flights", tags=["Aircraft Seat Intelligence"])


@router.post("/seat-advisor", response_model=SeatAdvisorResponse, status_code=200)
async def seat_advisor_endpoint(payload: SeatAdvisorRequest) -> SeatAdvisorResponse:
    """Resolve TLV fleet aircraft/flight prefix and rank best/avoid seat zones."""
    return recommend_aircraft_seats(payload)


@router.post("/seat-advisor/stream", status_code=200)
async def seat_advisor_stream_endpoint(payload: SeatAdvisorRequest) -> StreamingResponse:
    """Stream [STAGE: AIRCRAFT_SEATS] telemetry followed by the JSON recommendation."""
    result = recommend_aircraft_seats(payload)

    async def _event_stream() -> AsyncGenerator[str, None]:
        yield format_seat_advisor_sse(result)
        yield f"data: {json.dumps(result.model_dump(), ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        _event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/seat-advisor/fleet", status_code=200)
async def seat_advisor_fleet_endpoint() -> dict:
    """Return metadata for the curated offline TLV fleet database."""
    fleet = list_supported_fleet()
    return {"count": len(fleet), "fleet": fleet}
