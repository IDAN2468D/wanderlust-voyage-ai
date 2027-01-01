"""FastAPI routes for Live Disruption Proactive Auto-Swapper (Agent #51)."""

from __future__ import annotations

import json
from typing import AsyncGenerator, Union

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from app.api.disruption_swap_schemas import (
    ActiveScanResponse,
    DisruptionCheckRequest,
    SwapConfirmationRequest,
    SwapConfirmationResponse,
    SwapProposal,
)
from app.tools.disruption_swap_tools import (
    confirm_disruption_swap,
    evaluate_live_disruption_swap,
    get_disruption_swap,
    scan_active_trips_for_disruptions,
)

router = APIRouter(prefix="/v1/disruptions", tags=["Live Disruption Auto-Swapper"])


def _sse(event: str, payload: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.post("/evaluate-swap", response_model=SwapProposal, status_code=200)
async def evaluate_swap(
    payload: DisruptionCheckRequest,
    request: Request,
    stream: bool = False,
) -> Union[SwapProposal, StreamingResponse]:
    """Evaluate weather/strike disruption; emits [STAGE: DISRUPTION_SWAP] when SSE requested."""
    proposal = evaluate_live_disruption_swap(payload)
    accept = (request.headers.get("accept") or "").lower()
    if stream or "text/event-stream" in accept:
        async def _gen() -> AsyncGenerator[str, None]:
            yield _sse(
                "stage",
                {
                    "agent": "disruption_auto_swapper_agent",
                    "stage": "DISRUPTION_SWAP",
                    "trigger_type": proposal.trigger_type,
                    "swap_id": proposal.swap_id,
                    "title": f"[STAGE: DISRUPTION_SWAP] בדיקת הפרעות עבור {proposal.city}",
                },
            )
            yield _sse("proposal", proposal.model_dump())
            yield _sse("done", {"stage": "COMPLETE", "swap_id": proposal.swap_id, "status": proposal.status})

        return StreamingResponse(
            _gen(),
            media_type="text/event-stream; charset=utf-8",
            headers={"Cache-Control": "no-cache, no-transform", "Connection": "keep-alive"},
        )
    return proposal


@router.post("/confirm-swap/{swap_id}", response_model=SwapConfirmationResponse, status_code=200)
async def confirm_swap(
    swap_id: str,
    body: SwapConfirmationRequest,
) -> SwapConfirmationResponse:
    """Explicit HITL confirmation endpoint with ownership enforcement and idempotency."""
    try:
        return confirm_disruption_swap(swap_id=swap_id, decision=body.decision, actor_id=body.actor_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc


@router.get("/swap/{swap_id}", response_model=SwapProposal, status_code=200)
async def read_swap(swap_id: str) -> SwapProposal:
    """Retrieve a persisted swap proposal by ID."""
    prop = get_disruption_swap(swap_id)
    if prop is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Swap '{swap_id}' not found")
    return prop


@router.post("/scan-active", response_model=ActiveScanResponse, status_code=200)
async def scan_active_trips() -> ActiveScanResponse:
    """Internal K8s CronJob endpoint scanning active trips without mutating itineraries."""
    return ActiveScanResponse.model_validate(scan_active_trips_for_disruptions())
