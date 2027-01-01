# Specification: Airline Baggage Tetris & Carry-On Vision Auditor (Agent #54)

## Data Contracts

### Backend Pydantic v2 (`backend/app/api/baggage_auditor_schemas.py`)
```python
class BaggageAuditRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    airline: str = Field(..., min_length=2, max_length=60)
    fare_tier: Literal["basic_personal", "cabin_priority", "checked_20kg"] = "basic_personal"
    length_cm: float = Field(..., gt=5, le=160)
    width_cm: float = Field(..., gt=5, le=120)
    depth_cm: float = Field(..., gt=5, le=100)
    weight_kg: float = Field(..., gt=0.1, le=50)

class BaggageAuditResponse(BaseModel):
    airline_normalized: str
    fare_tier: str
    allowed_dims_cm: str  # e.g. "40x30x20"
    allowed_weight_kg: float
    verdict: Literal["PASS", "BORDERLINE", "GATE_FINE_RISK"]
    overflow_cm: list[float]
    overweight_kg: float
    online_upgrade_cost_ils: float
    gate_penalty_cost_ils: float
    potential_savings_ils: float
    packing_tips_he: list[str]
    disclaimer_he: str
    fallback_used: bool = False
```

### Frontend TypeScript + Zod (`frontend/lib/schemas/baggageAuditorSchemas.ts`)
- Mirrors `BaggageAuditRequest` and `BaggageAuditResponse` verbatim.

### SSE Event Contract
- `[STAGE: BAGGAGE_AUDITOR]` emitted with `{ "stage": "BAGGAGE_AUDITOR", "airline": "Wizz Air", "verdict": "GATE_FINE_RISK" }`.

## ADDED Requirements

### Requirement: Sorted-Axis Dimension Comparison & Gate Penalty Math
The engine SHALL compare sorted bag dimensions (`L >= W >= D`) against the airline's sorted allowance so rotated measurements are evaluated fairly, classify `PASS` (within limits), `BORDERLINE` (`<= 2cm` or `<= 0.5kg` over), or `GATE_FINE_RISK`, and compute `potential_savings_ils = max(0, gate_penalty_cost_ils - online_upgrade_cost_ils)`.

#### Scenario: Standard 55×40×20 cm trolley on Wizz Air Basic ticket
- **WHEN** `POST /api/v1/baggage/audit` receives `airline="Wizz Air"`, `fare_tier="basic_personal"`, `55×40×20 cm`, `9.5 kg`
- **THEN** verdict is `GATE_FINE_RISK` (exceeds `40×30×20 cm`), `potential_savings_ils > 0`, and Hebrew tips recommend purchasing Priority online before check-in.

### Requirement: Deterministic Offline Execution
All 15 TLV airline policies SHALL run 100% offline from `airline_baggage_data.py` with zero external calls required.
