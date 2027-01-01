# Specification: Portable Traveler DNA & Signed A2A Preference Passport (Agent #55)

## Data Contracts

### Backend Pydantic v2 (`backend/app/api/traveler_dna_schemas.py`)
```python
class TravelerDnaInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pace_score: int = Field(default=60, ge=0, le=100)  # 0=relaxed, 100=packed
    luxury_score: int = Field(default=55, ge=0, le=100)
    culinary_score: int = Field(default=70, ge=0, le=100)
    quiet_sleep_priority: int = Field(default=75, ge=0, le=100)
    max_daily_walk_km: float = Field(default=8.0, ge=1.0, le=30.0)
    kosher_level: Literal["none", "kosher_style", "strict_glatt"] = "none"
    shabbat_observant: bool = False
    preferred_currency: Literal["ILS", "USD", "EUR"] = "ILS"
    allergies_tags: list[str] = Field(default_factory=list, max_length=10)

class TravelerDnaPassport(BaseModel):
    context_urn: str = "urn:wanderlust:traveler-dna:v1"
    schema_version: str = "1.0.0"
    issued_at_date: str  # DD/MM/YYYY
    persona_label_he: str
    preferences: TravelerDnaInput
    pii_stripped: bool = True
    signature_sha256: str
```

### Frontend TypeScript + Zod (`frontend/lib/schemas/travelerDnaSchemas.ts`)
- Mirrors `TravelerDnaInput` and `TravelerDnaPassport` verbatim.

### SSE Event Contract
- `[STAGE: TRAVELER_DNA]` emitted with `{ "stage": "TRAVELER_DNA", "persona_label_he": "...", "pii_stripped": true }`.

## ADDED Requirements

### Requirement: Zero-PII Guarantee & Tamper-Evident Signature
`export_portable_traveler_dna` SHALL compute a canonical JSON HMAC-SHA256 `signature_sha256`, reject extra unknown fields (`extra="forbid"`), and strip any email/phone/card-like strings from `allergies_tags`. `verify` SHALL return `valid=False` if any preference value is altered after signing.

#### Scenario: Export and tamper detection
- **WHEN** a user exports a `TravelerDnaPassport` and modifies `luxury_score` from `55` to `95` before calling `/api/v1/profile/traveler-dna/verify`
- **THEN** `/verify` returns `{ "valid": false, "reason": "signature_mismatch" }`.
