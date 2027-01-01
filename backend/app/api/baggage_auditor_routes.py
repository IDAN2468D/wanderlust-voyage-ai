"""FastAPI router for Agent #54 — Airline Baggage Tetris & Carry-On Vision Auditor."""
from __future__ import annotations

import json
from typing import Any, AsyncIterator, Optional, Tuple

from fastapi import APIRouter, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from pydantic import ValidationError

from app.api.baggage_auditor_schemas import (
    MAX_BAGGAGE_IMAGE_BYTES,
    BaggageAuditRequest,
    BaggageAuditResponse,
)
from app.tools.airline_baggage_data import RULES_VERSION, list_supported_airlines
from app.tools.baggage_auditor_tools import audit_baggage, validate_baggage_image

router = APIRouter(prefix="/v1/baggage", tags=["Baggage Vision Auditor"])


async def _parse_audit_request(
    request: Request,
) -> Tuple[BaggageAuditRequest, Optional[bytes], Optional[str]]:
    """Parse strict JSON or multipart/form-data (with optional <=5MB RAM-only image)."""
    ctype = (request.headers.get("content-type") or "").lower()
    if "multipart/form-data" in ctype:
        form = await request.form()
        payload = {
            "airline": str(form.get("airline") or "").strip(),
            "fare_tier": str(form.get("fare_tier") or "basic_personal").strip(),
            "length_cm": form.get("length_cm"),
            "width_cm": form.get("width_cm"),
            "depth_cm": form.get("depth_cm"),
            "weight_kg": form.get("weight_kg"),
        }
        flight_date = str(form.get("flight_date") or "").strip()
        if flight_date:
            payload["flight_date"] = flight_date
        try:
            req = BaggageAuditRequest.model_validate(payload)
        except ValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=exc.errors(),
            ) from exc

        upload = form.get("file")
        if upload is None or not hasattr(upload, "read"):
            return req, None, None
        raw = await upload.read(MAX_BAGGAGE_IMAGE_BYTES + 1)
        declared = getattr(upload, "content_type", None)
        ok, http_status, msg, _mime = validate_baggage_image(raw, declared)
        if not ok:
            raise HTTPException(status_code=http_status, detail=msg)
        return req, raw, declared

    if "application/json" in ctype:
        try:
            body = await request.json()
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid JSON payload: {exc}",
            ) from exc
        try:
            req = BaggageAuditRequest.model_validate(body)
        except ValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=exc.errors(),
            ) from exc
        return req, None, None

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Expected application/json or multipart/form-data.",
    )


@router.get("/airlines", status_code=200)
async def get_supported_airlines() -> dict[str, Any]:
    """List the 15 supported TLV airlines and active baggage rules version."""
    return {"rules_version": RULES_VERSION, "airlines": list_supported_airlines()}


@router.post("/audit", response_model=BaggageAuditResponse, status_code=200)
async def audit_baggage_endpoint(
    request: Request,
    stream: bool = Query(default=False, description="Stream [STAGE: BAGGAGE_AUDITOR] SSE event"),
) -> Any:
    """Audit bag dimensions/weight (and optional RAM-only photo) against TLV airline rules."""
    req, image_bytes, declared_mime = await _parse_audit_request(request)
    try:
        result = audit_baggage(req, image_bytes=image_bytes, declared_mime=declared_mime)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if not stream:
        return result

    async def _sse_gen() -> AsyncIterator[str]:
        evt = {
            "stage": "BAGGAGE_AUDITOR",
            "tag": "[STAGE: BAGGAGE_AUDITOR]",
            "airline": result.airline_normalized,
            "verdict": result.verdict,
            "result": result.model_dump(),
        }
        yield f"event: step\ndata: {json.dumps(evt, ensure_ascii=False)}\n\n"

    return StreamingResponse(_sse_gen(), media_type="text/event-stream")
