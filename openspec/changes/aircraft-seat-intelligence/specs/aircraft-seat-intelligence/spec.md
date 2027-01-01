# Specification: Aircraft & Smart Seat Intelligence Advisor (Agent #58)

## Data Contracts

### Backend Pydantic v2 (`backend/app/api/aircraft_seat_schemas.py`)
```python
class SeatAdvisorRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    aircraft_or_flight: str = Field(..., min_length=2, max_length=60)
    priority: Literal["legroom", "quiet_sleep", "window_view", "couple_two_seater", "fast_exit"] = "quiet_sleep"
    direction: Literal["westbound_europe_us", "eastbound_asia", "short_haul"] = "westbound_europe_us"

class SeatZoneRecommendation(BaseModel):
    rows_label: str  # e.g. "Rows 21-22 (A/C, J/K)"
    verdict: Literal["BEST_PICK", "AVOID"]
    reason_he: str

class SeatAdvisorResponse(BaseModel):
    aircraft_model: str
    cabin_layout: str  # e.g. "3-3-3" or "3-3"
    has_wifi: bool
    power_outlets: str  # e.g. "USB-A + AC Universal"
    recommended_side_he: str
    best_seats: list[SeatZoneRecommendation]
    avoid_seats: list[SeatZoneRecommendation]
    disclaimer_he: str
```

### Frontend TypeScript + Zod (`frontend/lib/schemas/aircraftSeatSchemas.ts`)
- Mirrors `SeatAdvisorRequest`, `SeatZoneRecommendation`, and `SeatAdvisorResponse` verbatim.

### SSE Event Contract
- `[STAGE: AIRCRAFT_SEATS]` emitted with `{ "stage": "AIRCRAFT_SEATS", "aircraft_model": "Boeing 787-9 Dreamliner" }`.

## ADDED Requirements

### Requirement: Fleet Mapping & Priority-Driven Seat Ranking
The engine SHALL resolve common flight prefixes (`LY001` -> `Boeing 787-9 Dreamliner`, `W6` -> `Airbus A321neo`, `FR` -> `Boeing 737-800`) and return at least 2 `BEST_PICK` zones tailored to `priority` plus at least 2 `AVOID` rows (e.g., last row limited recline / lavatory proximity).

#### Scenario: El Al LY001 (787-9) with `quiet_sleep` priority
- **WHEN** `POST /api/v1/flights/seat-advisor` receives `aircraft_or_flight="LY001"`, `priority="quiet_sleep"`
- **THEN** `aircraft_model="Boeing 787-9 Dreamliner"`, `cabin_layout="3-3-3"`, `has_wifi=True`, and `best_seats` / `avoid_seats` are populated in Hebrew.
