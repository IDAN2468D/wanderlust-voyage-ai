# Specification: Live Rain, Crowd & Strike Proactive Auto-Swapper (Agent #51)

## Data Contracts

### Backend Pydantic v2 (`backend/app/api/disruption_swap_schemas.py`)
```python
class DisruptionCheckRequest(BaseModel):
    trip_id: str = Field(..., min_length=1, max_length=80)
    city: str = Field(..., min_length=2, max_length=80)
    target_date: str = Field(..., pattern=r"^\d{2}/\d{2}/\d{4}$")  # DD/MM/YYYY
    planned_activity: str = Field(..., min_length=2, max_length=160)
    is_outdoor: bool = True
    shabbat_observant: bool = False
    max_delta_ils: float = Field(default=150.0, ge=0)

class SwapProposal(BaseModel):
    swap_id: str
    trigger_type: Literal["HEAVY_RAIN", "EXTREME_HEAT", "TRANSIT_STRIKE", "NONE"]
    severity: Literal["LOW", "MEDIUM", "HIGH"]
    reason_he: str
    original_activity: str
    proposed_activity: str
    proposed_indoor: bool
    cost_delta_ils: float
    status: Literal["pending_hitl", "approved", "dismissed", "no_action_needed"]
    fallback_used: bool = False
```

### Frontend TypeScript + Zod (`frontend/lib/schemas/disruptionSwapSchemas.ts`)
- Mirrors `DisruptionCheckRequest` and `SwapProposal` verbatim with strict enum validation.

### SSE Event Contract
- `[STAGE: DISRUPTION_SWAP]` emitted with `{ "stage": "DISRUPTION_SWAP", "trigger_type": "HEAVY_RAIN", "swap_id": "..." }`.

## ADDED Requirements

### Requirement: Mandatory HITL Gate Before Itinerary Mutation
`evaluate_live_disruption_swap` SHALL NEVER mutate the user's saved trip directly. It SHALL persist a `pending_hitl` proposal and apply the swap ONLY when `POST /api/v1/disruptions/confirm-swap/{swap_id}` or Telegram callback `sw_ok:{swap_id}` is confirmed by the owning user/chat.

#### Scenario: Heavy rain detected on outdoor Colosseum morning slot
- **WHEN** weather forecast shows `>= 70%` rain probability on `target_date` and `is_outdoor=True`
- **THEN** the engine creates a `pending_hitl` `SwapProposal` (`trigger_type="HEAVY_RAIN"`, `proposed_indoor=True`, `cost_delta_ils <= max_delta_ils`)
- **AND** confirming `sw_ok:{swap_id}` transitions status to `approved` exactly once (second tap returns idempotent already-resolved response).

### Requirement: Deterministic Offline Fallback
If Open-Meteo or Sentinel feeds time out, the evaluator SHALL fall back deterministically (`fallback_used=True`) without crashing CronJobs or Render requests.
