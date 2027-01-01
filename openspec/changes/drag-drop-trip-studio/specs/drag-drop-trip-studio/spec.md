# Specification: Interactive Drag-and-Drop Trip Studio with Live Recalc (Agent #59)

## Data Contracts

### Backend Pydantic v2 (`backend/app/api/trip_studio_schemas.py`)
```python
class StudioActivityItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(..., min_length=1, max_length=64)
    title: str = Field(..., min_length=1, max_length=140)
    slot: Literal["morning", "afternoon", "evening"] = "morning"
    cost_ils: float = Field(default=0.0, ge=0)
    requires_transport_or_ticket: bool = False
    lat: Optional[float] = Field(default=None, ge=-90, le=90)
    lon: Optional[float] = Field(default=None, ge=-180, le=180)

class StudioDayPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    day_number: int = Field(..., ge=1, le=30)
    date_str: str = Field(..., pattern=r"^\d{2}/\d{2}/\d{4}$")  # DD/MM/YYYY
    weekday: Literal["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    activities: list[StudioActivityItem] = Field(default_factory=list, max_length=12)

class TripStudioRecalcRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    shabbat_observant: bool = False
    budget_cap_ils: float = Field(default=10000.0, gt=0)
    days: list[StudioDayPlan] = Field(..., min_length=1, max_length=30)

class StudioConflictAlert(BaseModel):
    day_number: int
    severity: Literal["WARNING", "BLOCKER"]
    code: Literal["SHABBAT_CUTOFF", "BUDGET_OVERRUN", "DAY_OVERLOADED"]
    message_he: str

class TripStudioRecalcResponse(BaseModel):
    total_cost_ils: float
    budget_delta_ils: float
    daily_totals_ils: dict[int, float]
    daily_transit_minutes: dict[int, int]
    conflicts: list[StudioConflictAlert]
    is_valid: bool
```

### Frontend TypeScript + Zod (`frontend/lib/schemas/tripStudioSchemas.ts`)
- Mirrors all schemas verbatim.

### SSE Event Contract
- `[STAGE: TRIP_STUDIO_RECALC]` emitted with `{ "stage": "TRIP_STUDIO_RECALC", "total_cost_ils": 6400.0, "conflicts_count": 1 }`.

## ADDED Requirements

### Requirement: Live Shabbat, Budget & Pacing Conflict Detection
When `shabbat_observant=True` and an activity with `requires_transport_or_ticket=True` is placed on `Fri` (`afternoon`/`evening`) or `Sat` (`morning`/`afternoon`), the engine SHALL emit a `BLOCKER` alert (`code="SHABBAT_CUTOFF"`) and set `is_valid=False`. When `total_cost_ils > budget_cap_ils`, it SHALL emit `BUDGET_OVERRUN`.

#### Scenario: Dragging a paid museum onto Saturday morning in Shabbat-observant mode
- **WHEN** `POST /api/v1/trips/studio/recalculate` receives `shabbat_observant=True` with a paid activity on `weekday="Sat"`, `slot="morning"`
- **THEN** `is_valid=False`, `conflicts` contains `SHABBAT_CUTOFF` with a clear Hebrew message, and `daily_totals_ils` reflects the updated day sum.
