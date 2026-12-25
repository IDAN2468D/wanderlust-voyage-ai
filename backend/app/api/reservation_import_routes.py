"""FastAPI router for Zero-Friction Email & PDF Reservation Importer."""
import asyncio
import json
from typing import AsyncGenerator, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.reservation_import_schemas import (
    ConfirmImportRequest,
    ConfirmImportResponse,
    GmailImportRequest,
    ReservationImportResponse,
)
from app.db.database import get_db
from app.db.models import BookingModel, SavedTripModel
from app.tools.reservation_importer_tools import (
    MAX_UPLOAD_BYTES,
    detect_schedule_conflicts,
    extract_reservations_from_content,
    fetch_gmail_reservations,
)

router = APIRouter(prefix="/v1/reservations", tags=["Reservation Importer"])
ALLOWED_EXTENSIONS = (".pdf", ".txt", ".eml", ".html", ".htm")
STAGE_EVENTS = (
    ("[STAGE: PARSE_DOC]", "מפענח אישור הזמנה ומחלץ שדות מובנים...", "Parsing confirmation document into structured bookings..."),
    ("[STAGE: CONFLICT_CHECK]", "בודק חפיפות זמנים, קונקשנים ולילות חסרים...", "Checking overlaps, tight transfers, and missing nights..."),
    ("[STAGE: TIMELINE_MERGE]", "מכין מיזוג לציר הזמן של הטיול...", "Preparing merge into trip timeline..."),
)


def _sse(event: str, payload: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


def _build_response(source: str, engine: str, reservations: list, filename: Optional[str] = None, warnings: Optional[List[str]] = None) -> ReservationImportResponse:
    return ReservationImportResponse(
        status="OK",
        source=source,  # type: ignore[arg-type]
        parser_engine=engine,
        filename=filename,
        stages=[s[0] for s in STAGE_EVENTS],
        reservations=reservations,
        conflicts=detect_schedule_conflicts(reservations),
        total_amount_ils=round(sum(float(r.amount_ils) for r in reservations), 2),
        warnings=warnings or [],
    )


@router.post("/import-file")
async def import_reservation_file(
    request: Request,
    file: Optional[UploadFile] = File(default=None),
    raw_text: Optional[str] = Form(default=None),
    trip_id: Optional[str] = Form(default=None),
    stream: Optional[bool] = Form(default=None),
):
    """Upload a PDF/text confirmation (max 5 MB) with optional SSE stage streaming."""
    if not file and not (raw_text and raw_text.strip()):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="יש להעלות קובץ PDF/טקסט או להדביק תוכן אישור הזמנה.")
    filename, content_type = "pasted_confirmation.txt", "text/plain"
    if file is not None:
        filename = file.filename or "reservation.pdf"
        content_type = file.content_type or ""
        if not filename.lower().endswith(ALLOWED_EXTENSIONS) and "pdf" not in content_type.lower() and not content_type.startswith("text/"):
            raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="פורמט קובץ לא נתמך. מותר להעלות PDF, TXT, EML או HTML בלבד.")
        data = await file.read(MAX_UPLOAD_BYTES + 1)
    else:
        data = (raw_text or "").encode("utf-8")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="הקובץ גדול מדי (מקסימום 5MB).")

    wants_sse = stream is True or (stream is None and "text/event-stream" in (request.headers.get("accept") or "").lower())
    if not wants_sse:
        reservations, engine, warnings = extract_reservations_from_content(data, filename, content_type)
        src = "pdf" if (filename.lower().endswith(".pdf") or data[:4] == b"%PDF") else "text"
        return _build_response(src, engine, reservations, filename=filename, warnings=warnings)

    async def _stream() -> AsyncGenerator[str, None]:
        yield _sse("stage", {"stage": STAGE_EVENTS[0][0], "message_he": STAGE_EVENTS[0][1], "message_en": STAGE_EVENTS[0][2]})
        await asyncio.sleep(0.05)
        reservations, engine, warnings = extract_reservations_from_content(data, filename, content_type)
        src = "pdf" if (filename.lower().endswith(".pdf") or data[:4] == b"%PDF") else "text"
        yield _sse("stage", {"stage": STAGE_EVENTS[1][0], "message_he": STAGE_EVENTS[1][1], "message_en": STAGE_EVENTS[1][2]})
        await asyncio.sleep(0.05)
        result = _build_response(src, engine, reservations, filename=filename, warnings=warnings)
        yield _sse("stage", {"stage": STAGE_EVENTS[2][0], "message_he": STAGE_EVENTS[2][1], "message_en": STAGE_EVENTS[2][2], "conflict_count": len(result.conflicts)})
        yield _sse("done", result.model_dump())

    return StreamingResponse(_stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.post("/import-gmail", response_model=ReservationImportResponse)
async def import_gmail_reservations(payload: GmailImportRequest):
    """Discover booking confirmations from Gmail via Google Flow MCP (with graceful fallback)."""
    reservations, engine, warnings = fetch_gmail_reservations(
        destination=payload.destination,
        start_date=payload.start_date,
        end_date=payload.end_date,
        query=payload.query,
        max_results=payload.max_results,
    )
    return _build_response("gmail" if engine == "google_flow_mcp" else "fallback", engine, reservations, filename="gmail_inbox", warnings=warnings)


@router.post("/confirm", response_model=ConfirmImportResponse, status_code=status.HTTP_201_CREATED)
def confirm_imported_reservations(payload: ConfirmImportRequest, db: Session = Depends(get_db)):
    """Persist confirmed reservations into SQLAlchemy `bookings` and merge into trip metadata."""
    trip_prefix = "".join(ch for ch in payload.trip_id if ch.isalnum())[:16].upper() or "TRIP"
    persisted_refs: List[str] = []
    skipped = 0
    for item in payload.reservations:
        clean_code = "".join(ch for ch in item.confirmation_code if ch.isalnum())[:24].upper() or item.id[-8:].upper()
        booking_ref = f"IMP-{trip_prefix}-{clean_code}"[:64]
        if db.query(BookingModel).filter(BookingModel.booking_ref == booking_ref).first():
            skipped += 1
            continue
        db.add(BookingModel(
            booking_ref=booking_ref,
            user_id=payload.user_id,
            recipient_email=payload.recipient_email.strip().lower(),
            customer_name=item.provider or "Imported Booking",
            destination=(item.destination or item.location or item.title)[:255],
            duration_days=1,
            total_amount=float(item.amount),
            currency=item.currency,
            flight_portion=item.amount if item.type == "flight" else 0.0,
            hotel_portion=item.amount if item.type == "hotel" else 0.0,
            payment_method="external_import",
            installments=1,
            status="IMPORTED_CONFIRMED",
        ))
        persisted_refs.append(booking_ref)

    merged, trip_total = False, 0
    trip_row = db.query(SavedTripModel).filter(SavedTripModel.session_id == payload.trip_id).first()
    if trip_row:
        try:
            plan_data = json.loads(trip_row.plan_payload_json or "{}")
        except json.JSONDecodeError:
            plan_data = {}
        existing_imports = plan_data.get("imported_reservations") or []
        known_ids = {str(x.get("id")) for x in existing_imports if isinstance(x, dict)}
        for item in payload.reservations:
            if item.id not in known_ids:
                existing_imports.append(item.model_dump())
                known_ids.add(item.id)
        plan_data["imported_reservations"] = existing_imports
        trip_row.plan_payload_json = json.dumps(plan_data, ensure_ascii=False)
        trip_total, merged = len(existing_imports), True

    db.commit()
    return ConfirmImportResponse(
        status="CONFIRMED",
        trip_id=payload.trip_id,
        persisted_count=len(persisted_refs),
        skipped_count=skipped,
        booking_refs=persisted_refs,
        merged_into_trip=merged,
        trip_imported_total=trip_total,
        message_he=f"נשמרו {len(persisted_refs)} הזמנות מאומתות ומוזגו לציר הזמן ({skipped} דולגו ככפילויות).",
        message_en=f"Saved {len(persisted_refs)} verified booking(s) and merged into timeline ({skipped} skipped as duplicates).",
    )
