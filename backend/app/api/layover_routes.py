"""FastAPI router for Agent #38 — Smart Layover & Airport Lounge Navigator."""
from __future__ import annotations

from fastapi import APIRouter

from app.api.layover_schemas import (
    LayoverOptimizeRequest,
    LayoverOptimizeResponse,
    SUPPORTED_CARD_PROGRAMS,
)
from app.tools.airport_lounge_data import (
    AIRPORT_HUBS,
    CARD_PROGRAM_LABELS,
    LAST_VERIFIED_DATE,
    RULESET_VERSION,
)
from app.tools.layover_lounge_tools import optimize_layover_and_lounges

router = APIRouter(prefix="/v1/layover", tags=["Layover & Lounges"])


@router.post("/optimize", response_model=LayoverOptimizeResponse, status_code=200)
async def optimize_layover_endpoint(payload: LayoverOptimizeRequest) -> LayoverOptimizeResponse:
    """Match credit-card tier lounge access and compute GO/STAY layover safety.

    Privacy-first: accepts card program tier names only (never PAN/CVV/expiry).
    """
    return optimize_layover_and_lounges(payload)


@router.get("/meta", status_code=200)
async def layover_meta_endpoint() -> dict:
    """Return ruleset metadata, supported hubs, and card tier slugs."""
    return {
        "ruleset_version": RULESET_VERSION,
        "last_verified_date": LAST_VERIFIED_DATE,
        "hubs_count": len(AIRPORT_HUBS),
        "hub_codes": list(AIRPORT_HUBS.keys()),
        "supported_card_programs": [
            {
                "slug": slug,
                "label_he": CARD_PROGRAM_LABELS[slug][0],
                "label_en": CARD_PROGRAM_LABELS[slug][1],
            }
            for slug in SUPPORTED_CARD_PROGRAMS
        ],
        "privacy_first": True,
    }
