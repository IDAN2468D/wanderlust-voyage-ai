# Specification: Family, Stroller & Multi-Generational Accessibility Balancer (Agent #56)

## Data Contracts

### Backend Pydantic v2 (`backend/app/api/family_balancer_schemas.py`)
```python
class FamilyBalanceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    city: str = Field(..., min_length=2, max_length=80)
    age_groups: list[Literal["toddler_0_3", "kid_4_11", "teen_12_17", "adult", "senior_65_plus"]] = Field(..., min_length=1, max_length=12)
    needs_stroller_or_step_free: bool = False
    planned_activities: list[str] = Field(..., min_length=1, max_length=12)

class ActivityAccessibilityFlag(BaseModel):
    activity: str
    friction_level: Literal["EASY", "MODERATE", "HIGH_FRICTION"]
    note_he: str
    step_free_alternative_he: Optional[str] = None

class FamilyBalanceResponse(BaseModel):
    city: str
    recommended_max_walk_km: float
    mandatory_rest_window: str  # e.g. "13:30-15:30"
    pacing_score: int = Field(..., ge=0, le=100)
    activity_flags: list[ActivityAccessibilityFlag]
    family_checklist_he: list[str]
    disclaimer_he: str
```

### Frontend TypeScript + Zod (`frontend/lib/schemas/familyBalancerSchemas.ts`)
- Mirrors `FamilyBalanceRequest`, `ActivityAccessibilityFlag`, and `FamilyBalanceResponse` verbatim.

### SSE Event Contract
- `[STAGE: FAMILY_BALANCER]` emitted with `{ "stage": "FAMILY_BALANCER", "recommended_max_walk_km": 4.5, "pacing_score": 82 }`.

## ADDED Requirements

### Requirement: Weakest-Link Safe Walking Cap & Rest Window
When `toddler_0_3` or `senior_65_plus` is present in `age_groups`, the engine SHALL cap `recommended_max_walk_km <= 5.0` km/day and inject a mandatory afternoon rest/nap window, flagging stair-heavy/hilltop activities as `HIGH_FRICTION` when `needs_stroller_or_step_free=True`.

#### Scenario: Multi-generational Athens trip with toddler + senior + Acropolis
- **WHEN** `POST /api/v1/trips/family-balance` receives `city="Athens"`, `age_groups=["toddler_0_3", "adult", "senior_65_plus"]`, `needs_stroller_or_step_free=True`, `planned_activities=["Acropolis Hill", "Acropolis Museum"]`
- **THEN** `recommended_max_walk_km <= 5.0`, `"Acropolis Hill"` is flagged `HIGH_FRICTION` with elevator/accessible-entry guidance in Hebrew, and `"Acropolis Museum"` is `EASY`.
