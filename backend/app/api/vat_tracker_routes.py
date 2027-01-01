"""FastAPI routes for Smart Duty-Free, VAT Refund & Customs Tracker (Agent #52)."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Query, status

from app.api.vat_tracker_schemas import (
    ShoppingReceiptItem,
    VatTrackerRequest,
    VatTrackerResponse,
)
from app.tools.duty_free_vat_tools import (
    append_trip_receipt,
    get_trip_ledger_response,
    save_trip_ledger,
)

logger = logging.getLogger("vat_tracker_routes")
router = APIRouter(prefix="/v1/shopping/vat-tracker", tags=["Duty-Free VAT Tracker"])


@router.post("/calculate", response_model=VatTrackerResponse, status_code=200)
async def calculate_vat_tracker(payload: VatTrackerRequest) -> VatTrackerResponse:
    """Calculate VAT refund eligibility and Israeli Customs $200 channel for a trip."""
    try:
        return save_trip_ledger(
            trip_id=payload.trip_id,
            receipts=payload.receipts,
            travelers_count=payload.travelers_count,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get("/{trip_id}", response_model=VatTrackerResponse, status_code=200)
async def fetch_vat_tracker(trip_id: str) -> VatTrackerResponse:
    """Retrieve cumulative VAT refund & Israeli Customs ledger for a trip."""
    summary = get_trip_ledger_response(trip_id.strip())
    if summary is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"VAT tracker ledger '{trip_id}' not found.",
        )
    return summary


@router.post("/{trip_id}/receipt", response_model=VatTrackerResponse, status_code=200)
async def add_receipt_to_vat_tracker(
    trip_id: str,
    receipt: ShoppingReceiptItem,
    travelers_count: int | None = Query(default=None, ge=1, le=10),
) -> VatTrackerResponse:
    """Append a single privacy-safe receipt to a trip's VAT/customs ledger."""
    clean_trip_id = trip_id.strip()
    if not clean_trip_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="trip_id must not be empty.",
        )
    return append_trip_receipt(clean_trip_id, receipt, travelers_count=travelers_count)
