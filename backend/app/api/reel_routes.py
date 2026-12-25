"""
FastAPI router for Reel-to-Itinerary extraction (SSE & JSON) and KML export.
"""
import json
import re
from typing import AsyncIterator

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import StreamingResponse

from app.api.reel_schemas import (
    ReelExtractRequest,
    ReelExtractResponse,
    ReelKmlExportRequest,
)
from app.tools.reel_itinerary_tools import (
    extract_itinerary_events,
    extract_itinerary_from_reel,
)
from app.tools.route_optimizer_tools import generate_kml

router = APIRouter(prefix="/v1/reel-to-itinerary", tags=["Reel to Itinerary"])


def _format_sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/extract", status_code=200)
async def extract_reel_endpoint(request: Request, payload: ReelExtractRequest):
    """Extract POIs from a TikTok/Reels/Shorts URL and optimize a walking route.

    Streams SSE stage events (`[STAGE: REEL_EXTRACT]`, `[STAGE: GEOCODE_PLACES]`,
    `[STAGE: ROUTE_OPTIMIZE]`) when `stream=true` or `Accept: text/event-stream`.
    """
    accept = (request.headers.get("accept") or "").lower()
    wants_sse = payload.stream or "text/event-stream" in accept

    if wants_sse:
        async def event_stream() -> AsyncIterator[str]:
            async for event_name, data in extract_itinerary_events(payload.model_dump()):
                if event_name == "result":
                    validated = ReelExtractResponse.model_validate(data).model_dump()
                    yield _format_sse("result", validated)
                else:
                    yield _format_sse(event_name, data)

        return StreamingResponse(
            event_stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    result = await extract_itinerary_from_reel(payload.model_dump())
    return ReelExtractResponse.model_validate(result)


@router.post("/export-kml", status_code=200)
async def export_reel_kml_endpoint(payload: ReelKmlExportRequest):
    """Export an optimized Reel walking itinerary as Google My Maps `.kml` XML."""
    stops = [s.model_dump() for s in payload.stops]
    if not stops:
        for day in payload.days:
            stops.extend(s.model_dump() for s in day.stops)
    if not stops:
        raise HTTPException(status_code=400, detail="At least one stop is required to export KML")

    kml_xml = generate_kml(payload.title, stops)
    safe_slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", (payload.city or payload.title).lower()).strip("-") or "reel-route"
    return Response(
        content=kml_xml,
        media_type="application/vnd.google-earth.kml+xml",
        headers={"Content-Disposition": f'attachment; filename="{safe_slug}.kml"'},
    )
