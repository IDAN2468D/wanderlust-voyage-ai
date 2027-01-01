"""FastAPI router for Agent #55 — Portable Traveler DNA Passport."""
from __future__ import annotations

import json
from typing import AsyncIterator

from fastapi import APIRouter, Query, Response
from fastapi.responses import StreamingResponse

from app.api.traveler_dna_schemas import (
    TravelerDnaInput,
    TravelerDnaPassport,
    TravelerDnaVerifyResponse,
)
from app.tools.traveler_dna_tools import (
    build_dna_stage_event,
    export_portable_traveler_dna,
    to_jsonld_passport,
    verify_traveler_dna_passport,
)

router = APIRouter(prefix="/v1/profile/traveler-dna", tags=["Traveler DNA"])


def _sse_line(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.post("/export", response_model=TravelerDnaPassport, status_code=200)
async def export_traveler_dna_endpoint(
    payload: TravelerDnaInput,
    response: Response,
    stream: bool = Query(default=False, description="Stream [STAGE: TRAVELER_DNA] via SSE."),
) -> TravelerDnaPassport | StreamingResponse:
    """Scrub PII, classify Hebrew persona, and sign a Portable Traveler DNA passport."""
    passport = export_portable_traveler_dna(payload)
    stage_event = build_dna_stage_event(passport)

    if stream:
        async def _events() -> AsyncIterator[str]:
            yield _sse_line({"event": "[STAGE: TRAVELER_DNA]", **stage_event})
            yield _sse_line(
                {
                    "event": "passport_ready",
                    "passport": passport.model_dump(mode="json"),
                    "jsonld": to_jsonld_passport(passport),
                }
            )

        return StreamingResponse(
            _events(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    response.headers["X-Agent-Stage"] = "[STAGE: TRAVELER_DNA]"
    response.headers["X-PII-Stripped"] = "true"
    return passport


@router.post("/verify", response_model=TravelerDnaVerifyResponse, status_code=200)
async def verify_traveler_dna_endpoint(
    passport: TravelerDnaPassport,
) -> TravelerDnaVerifyResponse:
    """Verify HMAC-SHA256 integrity, context URN, and Zero-PII hygiene of a DNA passport."""
    return verify_traveler_dna_passport(passport)
