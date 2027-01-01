"""FastAPI routes for Bleisure Corporate Policy & Per-Diem Expense Splitter (Agent #57)."""

from __future__ import annotations

import json
from typing import AsyncGenerator, Union

from fastapi import APIRouter, Request
from fastapi.responses import Response, StreamingResponse

from app.api.bleisure_schemas import BleisureSplitRequest, BleisureSplitResponse
from app.tools.bleisure_expense_tools import (
    build_bleisure_sse_payload,
    evaluate_bleisure_split,
    export_bleisure_csv,
    sanitize_download_filename,
)

router = APIRouter(prefix="/v1/business/bleisure-split", tags=["Bleisure Expense Splitter"])


def _sse_event(event: str, payload: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.post("", response_model=BleisureSplitResponse, status_code=200)
async def split_bleisure_expenses(
    payload: BleisureSplitRequest,
    request: Request,
    stream: bool = False,
) -> Union[BleisureSplitResponse, StreamingResponse]:
    """Compute work vs. personal split; streams [STAGE: BLEISURE_SPLIT] when SSE requested."""
    result = evaluate_bleisure_split(payload)
    accept = (request.headers.get("accept") or "").lower()
    if stream or "text/event-stream" in accept:
        stage_payload = build_bleisure_sse_payload(result)

        async def _stream() -> AsyncGenerator[str, None]:
            yield _sse_event(
                "stage",
                {
                    **stage_payload,
                    "agent": "bleisure_expense_agent",
                    "title": f"[STAGE: BLEISURE_SPLIT] פיצול הוצאות עבור {result.trip_name}",
                },
            )
            yield _sse_event("result", result.model_dump())
            yield _sse_event("done", {"stage": "COMPLETE", "policy_violations_count": result.policy_violations_count})

        return StreamingResponse(
            _stream(),
            media_type="text/event-stream; charset=utf-8",
            headers={"Cache-Control": "no-cache, no-transform", "Connection": "keep-alive"},
        )
    return result


@router.post("/csv", status_code=200)
async def export_bleisure_expenses_csv(payload: BleisureSplitRequest) -> Response:
    """Export formula-safe UTF-8-BOM CSV expense report (Excel Hebrew-ready)."""
    result = evaluate_bleisure_split(payload)
    csv_bytes = export_bleisure_csv(result)
    filename = sanitize_download_filename(result.trip_name)
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )
