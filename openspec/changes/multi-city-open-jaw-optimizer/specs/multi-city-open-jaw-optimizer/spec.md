# Specification: Multi-City Open-Jaw & Rail-vs-Flight Route Optimizer (Agent #47)

## Data Contracts

### Backend Pydantic v2 (`backend/app/api/multi_city_schemas.py`)
```python
class MultiCityRequest(BaseModel):
    origin_iata: str = Field(default="TLV", min_length=3, max_length=3)
    cities: list[str] = Field(..., min_length=2, max_length=5)
    start_date: str = Field(..., pattern=r"^\d{2}/\d{2}/\d{4}$")  # DD/MM/YYYY
    total_days: int = Field(..., ge=3, le=30)
    travelers: int = Field(default=2, ge=1, le=10)
    checked_bags: int = Field(default=1, ge=0, le=10)
    currency: Literal["ILS", "USD", "EUR"] = "ILS"
    prefer_rail: bool = True

class InterCityLegOption(BaseModel):
    from_city: str
    to_city: str
    mode: Literal["high_speed_rail", "internal_flight"]
    operator: str
    transit_minutes: int
    door_to_door_minutes: int
    base_price_ils: float
    baggage_fee_ils: float
    total_price_ils: float
    co2_kg: float
    recommended: bool
    rationale_he: str

class MultiCityOptimizationResponse(BaseModel):
    ordered_cities: list[str]
    open_jaw_inbound_iata: str
    open_jaw_outbound_iata: str
    open_jaw_total_ils: float
    round_trip_plus_backtrack_ils: float
    savings_ils: float
    recommended_strategy: Literal["open_jaw_rail", "open_jaw_mixed", "round_trip_hub"]
    legs: list[InterCityLegOption]
    suggested_nights_per_city: dict[str, int]
    fallback_used: bool = False
```

### Frontend TypeScript + Zod (`frontend/lib/schemas/multiCitySchemas.ts`)
- Mirrors `MultiCityRequest`, `InterCityLegOption`, and `MultiCityOptimizationResponse` verbatim with `z.enum(["ILS", "USD", "EUR"])`, `DD/MM/YYYY` regex validation, and numeric non-negative bounds.

### SSE Event Contract
- `[STAGE: MULTI_CITY_ROUTE]` emitted during orchestrator runs with payload `{ "stage": "MULTI_CITY_ROUTE", "status": "running" | "done", "cities": [...], "savings_ils": 640 }`.

## ADDED Requirements

### Requirement: Door-to-Door Rail vs. Internal Flight Scoring
The system SHALL compute door-to-door time by adding a `150`-minute airport buffer (transfer + security + boarding) to internal flights and a `25`-minute station buffer to high-speed rail, and SHALL include `checked_bags` fees when ranking modes.

#### Scenario: Rome -> Florence -> Venice with 2 travelers and 1 checked bag
- **WHEN** `POST /api/v1/routes/multi-city/optimize` receives `origin_iata="TLV"`, `cities=["Rome", "Florence", "Venice"]`, `start_date="15/06/2027"`, `total_days=9`, `travelers=2`, `checked_bags=1`
- **THEN** the engine recommends `open_jaw_rail` (`TLV -> FCO` inbound, `VCE -> TLV` outbound, Trenitalia Frecciarossa between cities)
- **AND** returns positive `savings_ils` or time savings vs. `round_trip_hub` with Hebrew `rationale_he` per leg.

### Requirement: Deterministic Offline Fallback
If external flight/rail fare feeds or Gemini API are unavailable, the engine SHALL fall back cleanly to `rail_corridor_data.py` + Haversine distance/fare heuristics with `fallback_used=True` and zero unhandled exceptions.

#### Scenario: Offline CI / Render without external API keys
- **WHEN** `GEMINI_API_KEY` is unset and outbound HTTP times out
- **THEN** `optimize_multi_city_open_jaw_route` returns a valid `MultiCityOptimizationResponse` with `fallback_used=True` and valid `DD/MM/YYYY` day splits.

### Requirement: Telegram & MCP Parity
The capability SHALL be callable via MCP Tool #27 (`optimize_multi_city_open_jaw_route`) and Telegram `/multicity <city1, city2, ...>` with HTML-escaped Hebrew RTL output.
