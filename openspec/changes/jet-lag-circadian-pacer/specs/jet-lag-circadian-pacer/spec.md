# Specification: Jet-Lag, Circadian & Chronotype Trip Pacing Engine (Agent #50)

## Data Contracts

### Backend Pydantic v2 (`backend/app/api/circadian_schemas.py`)
```python
class CircadianPlanRequest(BaseModel):
    origin_tz: str = "Asia/Jerusalem"
    destination_city: str = Field(..., min_length=2, max_length=80)
    destination_tz: Optional[str] = None
    departure_date: str = Field(..., pattern=r"^\d{2}/\d{2}/\d{4}$")  # DD/MM/YYYY
    arrival_local_hour: int = Field(default=10, ge=0, le=23)
    chronotype: Literal["early_bird", "balanced", "night_owl"] = "balanced"

class CircadianWindow(BaseModel):
    day_label_he: str
    date_str: str  # DD/MM/YYYY
    seek_light_window: str
    avoid_light_window: str
    caffeine_cutoff_local: str
    target_sleep_local: str
    itinerary_pacing_tip_he: str

class CircadianPlanResponse(BaseModel):
    destination_city: str
    tz_delta_hours: float
    direction: Literal["eastward", "westward", "minimal"]
    estimated_adaptation_days: int
    windows: list[CircadianWindow]
    day1_day2_rules_he: list[str]
    wellness_disclaimer_he: str
```

### Frontend TypeScript + Zod (`frontend/lib/schemas/circadianSchemas.ts`)
- Mirrors `CircadianPlanRequest`, `CircadianWindow`, and `CircadianPlanResponse` verbatim.

### SSE Event Contract
- `[STAGE: CIRCADIAN_PACER]` emitted when `abs(tz_delta_hours) >= 4` with `{ "stage": "CIRCADIAN_PACER", "tz_delta_hours": 6.0, "direction": "eastward" }`.

## ADDED Requirements

### Requirement: Direction-Aware Eastward vs. Westward Adaptation Math
The engine SHALL compute exact `tz_delta_hours` using Python `zoneinfo` for `departure_date` (handling DST automatically), classify `eastward` (`> 0`), `westward` (`< 0`), or `minimal` (`|delta| < 3`), and generate distinct morning-light vs. evening-light shifting windows accordingly.

#### Scenario: TLV to Tokyo (`+6h/+7h` Eastward)
- **WHEN** `POST /api/v1/wellness/jet-lag-plan` receives `destination_city="Tokyo"`, `departure_date="10/04/2027"`, `chronotype="balanced"`
- **THEN** the response sets `direction="eastward"`, computes `estimated_adaptation_days >= 4`, includes pre-flight (`T-2`, `T-1`) and arrival (`Day 1`, `Day 2`) windows in `DD/MM/YYYY`, and includes `wellness_disclaimer_he`.

### Requirement: RFC 5545 `.ics` Calendar Export
`POST /api/v1/wellness/jet-lag-plan/ics` SHALL return a valid `text/calendar` (`BEGIN:VCALENDAR` / `END:VCALENDAR`) payload containing light-exposure and caffeine-cutoff reminders.
