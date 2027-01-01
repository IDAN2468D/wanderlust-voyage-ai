# Specification: Bleisure Corporate Policy & Per-Diem Expense Splitter (Agent #57)

## Data Contracts

### Backend Pydantic v2 (`backend/app/api/bleisure_schemas.py`)
```python
class BleisureExpenseItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    date_str: str = Field(..., pattern=r"^\d{2}/\d{2}/\d{4}$")  # DD/MM/YYYY
    category: Literal["flight", "hotel", "meal", "ground_transit", "leisure"]
    description: str = Field(..., min_length=2, max_length=120)
    amount_ils: float = Field(..., gt=0)
    is_work_day: bool = True

class BleisureSplitRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    trip_name: str = Field(..., min_length=2, max_length=100)
    daily_per_diem_ils: float = Field(default=320.0, gt=0)
    max_hotel_night_ils: float = Field(default=900.0, gt=0)
    items: list[BleisureExpenseItem] = Field(..., min_length=1, max_length=80)

class BleisureSplitItemResult(BaseModel):
    date_str: str
    category: str
    description: str
    reimbursable_ils: float
    personal_ils: float
    policy_status: Literal["COMPLIANT", "CAPPED_PARTIAL", "PERSONAL_ONLY"]
    note_he: str

class BleisureSplitResponse(BaseModel):
    trip_name: str
    total_trip_ils: float
    total_reimbursable_ils: float
    total_personal_ils: float
    policy_violations_count: int
    items: list[BleisureSplitItemResult]
    disclaimer_he: str
```

### Frontend TypeScript + Zod (`frontend/lib/schemas/bleisureSchemas.ts`)
- Mirrors `BleisureExpenseItem`, `BleisureSplitRequest`, `BleisureSplitItemResult`, and `BleisureSplitResponse` verbatim.

### SSE Event Contract
- `[STAGE: BLEISURE_SPLIT]` emitted with `{ "stage": "BLEISURE_SPLIT", "total_reimbursable_ils": 4200.0, "total_personal_ils": 1350.0 }`.

## ADDED Requirements

### Requirement: Strict Per-Diem & Hotel Cap Enforcement
For each `is_work_day=True` hotel or meal item exceeding `max_hotel_night_ils` or `daily_per_diem_ils`, the engine SHALL cap `reimbursable_ils` at the policy limit, assign the excess to `personal_ils`, mark `policy_status="CAPPED_PARTIAL"`, and ensure `reimbursable_ils + personal_ils == amount_ils` within `0.01 ILS`.

#### Scenario: Work conference + personal weekend split
- **WHEN** `POST /api/v1/business/bleisure-split` receives a `₪1,100` work-night hotel (cap `₪900`) and a `₪700` weekend personal hotel
- **THEN** the work night splits to `₪900` reimbursable + `₪200` personal (`CAPPED_PARTIAL`), the weekend hotel is `₪700` personal (`PERSONAL_ONLY`), and `/csv` exports valid UTF-8-BOM CSV.
