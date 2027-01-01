# Specification: Smart Duty-Free, VAT Refund & Customs Threshold Tracker (Agent #52)

## Data Contracts

### Backend Pydantic v2 (`backend/app/api/vat_tracker_schemas.py`)
```python
class ShoppingReceiptItem(BaseModel):
    merchant: str = Field(..., min_length=1, max_length=100)
    country_code: str = Field(..., min_length=2, max_length=2)  # ISO-2 e.g. IT, FR, JP
    amount_local: float = Field(..., gt=0)
    currency: Literal["EUR", "USD", "ILS", "JPY", "GBP", "AED", "THB"]
    purchase_date: str = Field(..., pattern=r"^\d{2}/\d{2}/\d{4}$")  # DD/MM/YYYY
    category: Literal["fashion", "electronics", "cosmetics", "souvenirs", "other"] = "fashion"

class VatTrackerRequest(BaseModel):
    trip_id: str = Field(..., min_length=1, max_length=80)
    travelers_count: int = Field(default=1, ge=1, le=10)
    receipts: list[ShoppingReceiptItem] = Field(..., min_length=1, max_length=50)

class ReceiptVatResult(BaseModel):
    merchant: str
    country_code: str
    amount_usd: float
    amount_ils: float
    vat_eligible: bool
    min_threshold_local: float
    estimated_net_refund_ils: float
    operator_note_he: str

class VatTrackerResponse(BaseModel):
    trip_id: str
    total_spend_usd: float
    total_spend_ils: float
    customs_allowance_usd: float  # travelers_count * 200.0
    customs_status: Literal["GREEN_CHANNEL_SAFE", "APPROACHING_LIMIT", "RED_CHANNEL_DECLARE"]
    total_estimated_vat_refund_ils: float
    receipt_results: list[ReceiptVatResult]
    airport_checklist_he: list[str]
    disclaimer_he: str
    fallback_used: bool = False
```

### Frontend TypeScript + Zod (`frontend/lib/schemas/vatTrackerSchemas.ts`)
- Mirrors `ShoppingReceiptItem`, `VatTrackerRequest`, `ReceiptVatResult`, and `VatTrackerResponse` verbatim.

### SSE Event Contract
- `[STAGE: VAT_CUSTOMS_TRACKER]` emitted with `{ "stage": "VAT_CUSTOMS_TRACKER", "customs_status": "...", "total_estimated_vat_refund_ils": 185.0 }`.

## ADDED Requirements

### Requirement: Country-Accurate VAT Eligibility & Net Refund Estimation
For each receipt, the engine SHALL compare `amount_local` against the country's `min_threshold_local` (e.g., `IT: 70.01 EUR`, `FR: 100.01 EUR`, `JP: 5000 JPY`, `DE: 50.00 EUR`, `ES: 0.01 EUR`, `GB: no retail VAT refund`) and estimate net refund after typical Global Blue/Planet service fees in `ILS`.

#### Scenario: Two receipts in Italy totaling €240 for 1 traveler
- **WHEN** `POST /api/v1/shopping/vat-tracker/calculate` receives 1 traveler with receipts of `€160` and `€80` in `IT`
- **THEN** both receipts are marked `vat_eligible=True`, `total_estimated_vat_refund_ils > 0`, and `customs_status="RED_CHANNEL_DECLARE"` because `total_spend_usd > 200.0`
- **AND** `disclaimer_he` is non-empty.

### Requirement: Deterministic Offline FX & Rules Fallback
If live Frankfurter FX rates are unreachable, the engine SHALL use deterministic offline FX rates (`fallback_used=True`) so calculations succeed 100% offline in CI and Render.
