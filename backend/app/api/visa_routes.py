"""FastAPI router for Agent #34 — Proactive Visa & Passport Entry Compliance."""
from fastapi import APIRouter

from app.api.visa_schemas import VisaCheckRequest, VisaComplianceResponse
from app.tools.visa_compliance_tools import evaluate_visa_compliance
from app.tools.visa_rules_data import COUNTRY_RULES, LAST_VERIFIED_DATE, RULESET_VERSION

router = APIRouter(prefix="/v1/compliance", tags=["Visa & Entry Compliance"])


@router.post("/visa-check", response_model=VisaComplianceResponse, status_code=200)
async def visa_compliance_check_endpoint(payload: VisaCheckRequest) -> VisaComplianceResponse:
    """Evaluate passport 6-month/3-month validity and visa/ETA rules for trip destinations.

    Privacy-by-design: never requires or stores passport numbers or document images.
    """
    return evaluate_visa_compliance(payload)


@router.get("/visa-rules/meta", status_code=200)
async def visa_rules_meta_endpoint() -> dict:
    """Return ruleset metadata (version, verification date, coverage count)."""
    return {
        "ruleset_version": RULESET_VERSION,
        "last_verified_date": LAST_VERIFIED_DATE,
        "destinations_count": len(COUNTRY_RULES),
        "supported_passports": ["IL", "EU", "US", "UK"],
        "privacy_first": True,
    }
