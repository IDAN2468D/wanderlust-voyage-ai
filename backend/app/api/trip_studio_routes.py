"""FastAPI router for Interactive Drag-and-Drop Trip Studio (Agent #59)."""

from __future__ import annotations

import json
from typing import AsyncGenerator, Union

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.api.trip_studio_schemas import TripStudioRecalcRequest, TripStudioRecalcResponse
from app.tools.trip_studio_recalc_tools import (
    build_studio_sse_stage_payload,
    recalculate_drag_drop_itinerary,
)

router = APIRouter(prefix="/v1/trips/studio", tags=["Drag-and-Drop Trip Studio"])


def _sse_frame(event: str, payload: dict[str, object]) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.post("/recalculate", response_model=TripStudioRecalcResponse, status_code=200)
async def recalculate_trip_studio_endpoint(
    payload: TripStudioRecalcRequest,
    request: Request,
    stream: bool = False,
) -> Union[TripStudioRecalcResponse, StreamingResponse]:
    """Recalculate budget (ILS), transit minutes, pacing, and Shabbat cutoffs.

    Emits ``[STAGE: TRIP_STUDIO_RECALC]`` when SSE streaming is requested via
    ``?stream=true`` or ``Accept: text/event-stream``.
    """
    result = recalculate_drag_drop_itinerary(payload)
    accept = (request.headers.get("accept") or "").lower()
    if stream or "text/event-stream" in accept:
        stage_payload = build_studio_sse_stage_payload(result)

        async def _event_stream() -> AsyncGenerator[str, None]:
            yield _sse_frame("stage", stage_payload)
            yield _sse_frame("result", result.model_dump(mode="json"))
            yield _sse_frame(
                "done",
                {
                    "stage": "COMPLETE",
                    "total_cost_ils": result.total_cost_ils,
                    "conflicts_count": len(result.conflicts),
                    "is_valid": result.is_valid,
                },
            )

        return StreamingResponse(
            _event_stream(),
            media_type="text/event-stream; charset=utf-8",
            headers={"Cache-Control": "no-cache, no-transform", "Connection": "keep-alive"},
        )
    return result
