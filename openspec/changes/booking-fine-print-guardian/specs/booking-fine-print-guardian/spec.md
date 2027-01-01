# Specification: Booking Fine-Print & Free-Cancellation Guardian (Agent #53)

## Data Contracts

### Backend Pydantic v2 (`backend/app/api/fine_print_schemas.py`)
```python
class FinePrintAuditRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    booking_type: Literal["hotel", "car_rental", "activity", "flight"] = "hotel"
    raw_text: str = Field(..., min_length=10, max_length=15000)
    nights_or_days: int = Field(default=3, ge=1, le=60)
    travelers: int = Field(default=2, ge=1, le=12)
    currency: Literal["ILS", "USD", "EUR"] = "EUR"

class HiddenFeeItem(BaseModel):
    label_he: str
    amount_local: float
    currency: str
    amount_ils: float
    paid_at: Literal["property_desk", "rental_counter", "card_hold", "prepaid"]
    severity: Literal["LOW", "MEDIUM", "HIGH"]

class FinePrintAuditResponse(BaseModel):
    booking_type: str
    risk_score: int = Field(..., ge=0, le=100)
    free_cancellation_deadline: Optional[str] = None  # DD/MM/YYYY HH:MM
    reminder_t48_date: Optional[str] = None  # DD/MM/YYYY HH:MM
    is_non_refundable: bool = False
    hidden_fees: list[HiddenFeeItem]
    total_hidden_fees_ils: float
    traps_he: list[str]
    disclaimer_he: str
    fallback_used: bool = False
```

### Frontend TypeScript + Zod (`frontend/lib/schemas/finePrintSchemas.ts`)
- Mirrors `FinePrintAuditRequest`, `HiddenFeeItem`, and `FinePrintAuditResponse` verbatim.

### SSE Event Contract
- `[STAGE: FINE_PRINT_GUARDIAN]` emitted with `{ "stage": "FINE_PRINT_GUARDIAN", "risk_score": 65, "total_hidden_fees_ils": 180.0 }`.

## ADDED Requirements

### Requirement: Hidden Fee & Cancellation Cutoff Extraction
The engine SHALL detect city/tourist taxes, resort fees, security deposit holds, and free-cancellation cutoffs, calculate `total_hidden_fees_ils`, compute `reminder_t48_date` (`48` hours prior to cutoff in `DD/MM/YYYY HH:MM`), and include an explicit Hebrew non-legal disclaimer.

#### Scenario: Rome hotel confirmation with €6/night city tax and free cancellation until 10/06/2027
- **WHEN** `POST /api/v1/bookings/fine-print-audit` receives text mentioning `"City tax EUR 6 per person per night"` and `"Free cancellation until 10/06/2027 23:59"` for 2 travelers, 3 nights
- **THEN** it computes `€36` hidden tax converted to `ILS`, sets `free_cancellation_deadline="10/06/2027 23:59"`, sets `reminder_t48_date="08/06/2027 23:59"`, and redacts any 16-digit card numbers.

### Requirement: Deterministic Offline Fallback & PII Redaction
Without `GEMINI_API_KEY`, the regex/heuristic parser SHALL produce a valid `FinePrintAuditResponse` with `fallback_used=True` and NEVER echo credit-card digits or passport numbers.
