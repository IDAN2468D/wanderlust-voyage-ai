"""FastAPI router for Family & Accessibility Balancer (Agent #56)."""

from __future__ import annotations

import json
from typing import AsyncGenerator, Union

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.api.family_balancer_schemas import (
    FamilyBalanceRequest,
    FamilyBalanceResponse,
)
from app.tools.family_accessibility_tools import (
    balance_family_accessibility,
    build_stage_telemetry,
)

router = APIRouter(prefix="/v1/trips", tags=["Family Accessibility Balancer"])


def _sse(event: str, payload: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.post("/family-balance", response_model=FamilyBalanceResponse, status_code=200)
async def family_balance_endpoint(
    payload: FamilyBalanceRequest,
    request: Request,
    stream: bool = False,
) -> Union[FamilyBalanceResponse, StreamingResponse]:
    """Balance mixed-age walking caps, nap windows, and stroller/step-free flags."""
    result = balance_family_accessibility(payload)
    accept = (request.headers.get("accept") or "").lower()
    if stream or "text/event-stream" in accept:
        stage_payload = build_stage_telemetry(result)

        async def _gen() -> AsyncGenerator[str, None]:
            yield _sse("stage", stage_payload)
            yield _sse("result", result.model_dump())
            yield _sse(
                "done",
                {
                    "stage": "COMPLETE",
                    "city": result.city,
                    "pacing_score": result.pacing_score,
                },
            )

        return StreamingResponse(
            _gen(),
            media_type="text/event-stream; charset=utf-8",
            headers={
                "Cache-Control": "no-cache, no-transform",
                "Connection": "keep-alive",
            },
        )
    return result
