"""FastAPI router for Booking Fine-Print & Free-Cancellation Guardian (Agent #53)."""

from __future__ import annotations

import json
from typing import Any, AsyncIterator

from fastapi import APIRouter, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from pydantic import ValidationError

from app.api.fine_print_schemas import FinePrintAuditRequest, FinePrintAuditResponse
from app.tools.fine_print_guardian_tools import (
    audit_booking_fine_print,
    extract_text_from_upload_bytes,
    MAX_UPLOAD_BYTES,
    summarize_fine_print_sse,
    validate_upload_bytes,
)

router = APIRouter(prefix="/v1/bookings", tags=["Booking Fine-Print Guardian"])


async def _parse_audit_request(request: Request) -> FinePrintAuditRequest:
    """Parse JSON or RAM-only multipart/form-data (<=5MB, magic-byte checked)."""
    ctype = (request.headers.get("content-type") or "").lower()
    if "multipart/form-data" in ctype:
        form = await request.form()
        upload = form.get("file")
        if upload is None or not hasattr(upload, "read"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="חסר קובץ הזמנה בשדה file / Missing booking file.",
            )
        raw_bytes = await upload.read(MAX_UPLOAD_BYTES + 1)
        filename = str(getattr(upload, "filename", "") or "")
        declared = getattr(upload, "content_type", None)
        ok, code, err_msg, mime = validate_upload_bytes(raw_bytes, filename, declared)
        if not ok:
            raise HTTPException(status_code=code, detail=err_msg)
        extracted = extract_text_from_upload_bytes(raw_bytes, mime)
        if len(extracted.strip()) < 10:
            raise HTTPException(
                status_code=422,
                detail="לא זוהה טקסט מספק בקובץ / Insufficient booking text extracted.",
            )
        b_type = str(form.get("booking_type") or "hotel").strip()
        cur = str(form.get("currency") or "EUR").strip().upper()
        try:
            nights = int(form.get("nights_or_days") or 3)
            travelers = int(form.get("travelers") or 2)
            return FinePrintAuditRequest(
                booking_type=b_type if b_type in ("hotel", "car_rental", "activity", "flight") else "hotel",  # type: ignore[arg-type]
                raw_text=extracted,
                nights_or_days=nights,
                travelers=travelers,
                currency=cur if cur in ("ILS", "USD", "EUR") else "EUR",  # type: ignore[arg-type]
            )
        except (ValueError, ValidationError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    try:
        body = await request.json()
        return FinePrintAuditRequest.model_validate(body)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON payload.") from exc


@router.post("/fine-print-audit", response_model=FinePrintAuditResponse, status_code=200)
async def fine_print_audit_endpoint(
    request: Request,
    stream: bool = Query(default=False, description="Emit [STAGE: FINE_PRINT_GUARDIAN] SSE event"),
) -> Any:
    """Audit hotel/car/flight booking fine print strictly in memory with PII redaction."""
    audit_req = await _parse_audit_request(request)
    result = audit_booking_fine_print(audit_req)
    wants_sse = stream or "text/event-stream" in (request.headers.get("accept") or "").lower()
    if not wants_sse:
        return result

    async def _sse_gen() -> AsyncIterator[str]:
        telemetry = summarize_fine_print_sse(result)
        evt = {**telemetry, "result": result.model_dump()}
        yield f"event: step\ndata: {json.dumps(evt, ensure_ascii=False)}\n\n"

    return StreamingResponse(_sse_gen(), media_type="text/event-stream")
