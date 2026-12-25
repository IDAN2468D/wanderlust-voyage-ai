"""Unit and API tests for OpenSpec Change #3: auto-reservation-import."""
import io
import json
import sys
import types
from unittest.mock import MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.reservation_import_routes import router as reservation_router
from app.api.reservation_import_schemas import ImportedReservation
from app.db.database import get_db_session
from app.db.models import BookingModel, SavedTripModel
from app.tools.reservation_importer_tools import (
    MAX_UPLOAD_BYTES,
    detect_schedule_conflicts,
    extract_reservations_from_content,
    fetch_gmail_reservations,
    parse_reservations_regex,
    redact_pii,
)

test_app = FastAPI()
test_app.include_router(reservation_router, prefix="/api")
client = TestClient(test_app)


def test_regex_parser_extracts_flight_hotel_and_redacts_pii():
    sample = (
        "Flight LY315 TLV -> LHR\nPNR: AB12CD\n2026-06-10 08:00 to 2026-06-10 11:30\n"
        "Total: $450.00\nCard: 4532 1234 5678 9012\n\n"
        "Hotel: Savoy Boutique London\nConfirmation: HTL99881\n"
        "Check-in 10/06/2026 15:00 Check-out 13/06/2026 11:00\nPrice: €620"
    )
    assert "4532" not in redact_pii(sample)
    items = parse_reservations_regex(sample, source="text")
    assert len(items) == 2
    assert items[0].type == "flight" and items[0].confirmation_code == "AB12CD"
    assert items[0].currency == "USD" and items[0].amount_ils == round(450.0 * 3.7, 2)
    assert items[0].start_date_dmy == "10/06/2026"
    assert items[1].type == "hotel" and items[1].currency == "EUR"
    assert items[1].amount_ils == round(620.0 * 4.0, 2)


def test_pdf_extraction_uses_pypdf_and_falls_back_gracefully():
    fake_page = MagicMock()
    fake_page.extract_text.return_value = "Flight LY385 TLV->FCO PNR: PDF777 2026-07-01 09:00 USD 390"
    fake_reader = MagicMock()
    fake_reader.pages = [fake_page]
    fake_pypdf = types.SimpleNamespace(PdfReader=lambda *a, **k: fake_reader)
    with patch.dict(sys.modules, {"pypdf": fake_pypdf}):
        items, engine, warnings = extract_reservations_from_content(
            b"%PDF-1.4 fake bytes", filename="ticket.pdf", content_type="application/pdf"
        )
    assert engine == "pypdf+regex" and warnings == [] and len(items) == 1
    assert items[0].source == "pdf" and items[0].confirmation_code == "PDF777"

    with patch.dict(sys.modules, {"pypdf": None}):
        raw = b"%PDF-1.4\nFlight LY385 TLV->FCO PNR: RAW123 2026-07-02 10:00 ILS 1200"
        items_fb, engine_fb, warnings_fb = extract_reservations_from_content(
            raw, filename="ticket.pdf", content_type="application/pdf"
        )
    assert engine_fb == "raw_text+regex" and warnings_fb and items_fb[0].confirmation_code == "RAW123"


def test_conflict_detection_overlap_tight_transfer_missing_night_and_late_arrival():
    def _mk(rid, rtype, title, s, e, cur="EUR", amt=100):
        return ImportedReservation(
            id=rid, type=rtype, title=title, confirmation_code=f"C{rid.upper()}",
            start_datetime=s, end_datetime=e, start_date_dmy=f"{s[8:10]}/{s[5:7]}/{s[:4]}",
            end_date_dmy=f"{e[8:10]}/{e[5:7]}/{e[:4]}", location="Rome",
            amount=amt, currency=cur, amount_ils=amt * (3.7 if cur == "USD" else 4.0),
        )

    reservations = [
        _mk("fl1", "flight", "Flight LY385", "2026-08-11T08:00:00", "2026-08-11T11:30:00", "USD", 400),
        _mk("tr1", "transfer", "Airport Shuttle", "2026-08-11T11:00:00", "2026-08-11T12:00:00"),
        _mk("ac1", "activity", "Colosseum Tour", "2026-08-11T12:45:00", "2026-08-11T15:00:00"),
        _mk("ht1", "hotel", "Hotel Centro", "2026-08-10T15:00:00", "2026-08-12T11:00:00"),
        _mk("ht2", "hotel", "Hotel Trastevere", "2026-08-14T15:00:00", "2026-08-16T11:00:00"),
    ]
    conflicts = detect_schedule_conflicts(reservations)
    types = {c.conflict_type for c in conflicts}
    assert {"overlap", "tight_transfer", "missing_night", "arrival_after_checkin"}.issubset(types)
    assert all("/2026" in c.date_dmy for c in conflicts)


def test_api_import_file_5mb_cap_and_sse_streaming():
    big = io.BytesIO(b"A" * (MAX_UPLOAD_BYTES + 10))
    resp_big = client.post("/api/v1/reservations/import-file", files={"file": ("huge.txt", big, "text/plain")})
    assert resp_big.status_code == 413

    content = b"Flight LY385 TLV->FCO PNR: SSE999 2026-09-01 07:00 USD 320"
    resp_sse = client.post(
        "/api/v1/reservations/import-file",
        files={"file": ("booking.txt", io.BytesIO(content), "text/plain")},
        data={"stream": "true"},
        headers={"Accept": "text/event-stream"},
    )
    assert resp_sse.status_code == 200
    for token in ("[STAGE: PARSE_DOC]", "[STAGE: CONFLICT_CHECK]", "[STAGE: TIMELINE_MERGE]", "SSE999"):
        assert token in resp_sse.text


def test_gmail_fallback_and_db_confirm_persistence():
    items, engine, warnings = fetch_gmail_reservations(destination="Paris", start_date="2026-10-05")
    assert engine == "gmail_mcp_fallback" and warnings and len(items) == 2

    trip_id = "sess_import_test_001"
    with get_db_session() as db:
        if not db.query(SavedTripModel).filter(SavedTripModel.session_id == trip_id).first():
            db.add(SavedTripModel(session_id=trip_id, destination="Paris", plan_payload_json=json.dumps({"days": [{"day": 1}]})))
            db.commit()

    payload = {
        "trip_id": trip_id, "recipient_email": "tester@wanderlust.ai",
        "user_id": "usr_demo123", "reservations": [i.model_dump() for i in items],
    }
    res1 = client.post("/api/v1/reservations/confirm", json=payload)
    assert res1.status_code == 201 and res1.json()["persisted_count"] == 2 and res1.json()["merged_into_trip"] is True

    res2 = client.post("/api/v1/reservations/confirm", json=payload)
    assert res2.status_code == 201 and res2.json()["skipped_count"] == 2

    with get_db_session() as db:
        bookings = db.query(BookingModel).filter(BookingModel.booking_ref.like("IMP-SESSIMPORTTEST00-%")).all()
        assert len(bookings) == 2
        plan = json.loads(db.query(SavedTripModel).filter(SavedTripModel.session_id == trip_id).first().plan_payload_json)
        assert plan["days"] == [{"day": 1}] and len(plan["imported_reservations"]) == 2
