"""Pydantic schemas for Zero-Friction Email & PDF Reservation Importer."""
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

ReservationType = Literal["flight", "hotel", "activity", "transfer"]
CurrencyCode = Literal["USD", "EUR", "ILS"]
ConflictSeverity = Literal["warning", "critical"]
ConflictType = Literal["overlap", "tight_transfer", "missing_night", "arrival_after_checkin"]
ImportSource = Literal["pdf", "text", "gmail", "fallback"]


class ImportedReservation(BaseModel):
    id: str = Field(..., min_length=2, max_length=64)
    type: ReservationType
    title: str = Field(..., min_length=1, max_length=200)
    provider: Optional[str] = Field(default=None, max_length=120)
    confirmation_code: str = Field(..., min_length=2, max_length=64)
    start_datetime: str = Field(..., description="ISO 8601 start date/time")
    end_datetime: Optional[str] = Field(default=None, description="ISO 8601 end date/time")
    start_date_dmy: str = Field(..., description="Israeli DD/MM/YYYY start date")
    end_date_dmy: Optional[str] = Field(default=None, description="Israeli DD/MM/YYYY end date")
    location: str = Field(default="", max_length=200)
    origin: Optional[str] = Field(default=None, max_length=16)
    destination: Optional[str] = Field(default=None, max_length=64)
    amount: float = Field(default=0.0, ge=0.0)
    currency: CurrencyCode = Field(default="USD")
    amount_ils: float = Field(default=0.0, ge=0.0)
    source: ImportSource = Field(default="text")
    verified: bool = Field(default=True)
    notes: Optional[str] = Field(default=None, max_length=400)


class ScheduleConflict(BaseModel):
    conflict_id: str = Field(..., min_length=2, max_length=64)
    conflict_type: ConflictType
    severity: ConflictSeverity
    related_reservation_ids: List[str] = Field(default_factory=list)
    date_dmy: str = Field(..., description="Affected date in DD/MM/YYYY")
    message_he: str
    message_en: str


class ReservationImportResponse(BaseModel):
    status: str = Field(default="OK")
    source: ImportSource
    parser_engine: str
    filename: Optional[str] = None
    stages: List[str] = Field(default_factory=list)
    reservations: List[ImportedReservation] = Field(default_factory=list)
    conflicts: List[ScheduleConflict] = Field(default_factory=list)
    total_amount_ils: float = Field(default=0.0, ge=0.0)
    warnings: List[str] = Field(default_factory=list)


class GmailImportRequest(BaseModel):
    destination: Optional[str] = Field(default=None, max_length=120)
    start_date: Optional[str] = Field(default=None, max_length=32)
    end_date: Optional[str] = Field(default=None, max_length=32)
    query: Optional[str] = Field(default=None, max_length=200)
    user_email: Optional[str] = Field(default=None, max_length=255)
    max_results: int = Field(default=5, ge=1, le=20)
    trip_id: Optional[str] = Field(default=None, max_length=128)


class ConfirmImportRequest(BaseModel):
    trip_id: str = Field(..., min_length=2, max_length=128)
    recipient_email: str = Field(default="imported@wanderlust.ai", max_length=255)
    user_id: Optional[str] = Field(default=None, max_length=64)
    reservations: List[ImportedReservation] = Field(..., min_length=1, max_length=50)


class ConfirmImportResponse(BaseModel):
    status: str = Field(default="CONFIRMED")
    trip_id: str
    persisted_count: int
    skipped_count: int
    booking_refs: List[str] = Field(default_factory=list)
    merged_into_trip: bool = Field(default=False)
    trip_imported_total: int = Field(default=0)
    message_he: str
    message_en: str
    summary: Optional[Dict[str, Any]] = None
