# Specification: Street Sign, Transit Machine & Product AR Vision Lens (Agent #49)

## Data Contracts

### Backend Pydantic v2 (`backend/app/api/street_lens_schemas.py`)
```python
class StreetLensResponse(BaseModel):
    category: Literal["transit_kiosk", "parking_ztl_sign", "supermarket_product", "pharmacy_label", "general_sign"]
    verdict: Literal["SAFE_CLEAR", "CAUTION", "RISK_WARNING"]
    headline_he: str
    detected_original_text: str
    step_by_step_he: list[str]
    risk_flags_he: list[str]
    estimated_fine_or_price_ils: Optional[float] = None
    disclaimer_he: Optional[str] = None
    fallback_used: bool = False
```

### Frontend TypeScript + Zod (`frontend/lib/schemas/streetLensSchemas.ts`)
- Mirrors `StreetLensResponse` with strict enum validation and optional disclaimer rendering.

### SSE Event Contract
- `[STAGE: STREET_VISION_LENS]` emitted with `{ "stage": "STREET_VISION_LENS", "category": "...", "verdict": "..." }`.

## ADDED Requirements

### Requirement: Strict In-Memory Media & Security Guards
The endpoint and Telegram `/lens` handler SHALL verify image magic bytes (`JPEG`, `PNG`, `WEBP`), enforce a `<= 5 MB` size cap, process bytes strictly in RAM, and NEVER persist uploaded images to disk or database.

#### Scenario: Oversized or non-image upload rejected
- **WHEN** a client uploads a `6 MB` file or renamed `.exe` payload to `POST /api/v1/vision/street-lens`
- **THEN** the API returns HTTP `400` or `413` with a Hebrew/English validation message before calling Gemini Vision.

### Requirement: Category-Specific Actionable Guidance & Disclaimers
For `transit_kiosk`, the response SHALL return ordered button-press instructions in Hebrew. For `parking_ztl_sign`, it SHALL highlight fine risk and active hours. For `pharmacy_label`, it SHALL include an explicit Hebrew disclaimer that the translation is informational and not medical advice.

#### Scenario: Offline CI / Render without `GEMINI_API_KEY`
- **WHEN** `analyze_street_transit_product_photo` runs with no API key and hint `"parking_ztl_sign"`
- **THEN** it returns a deterministic `StreetLensResponse` with `fallback_used=True`, `verdict="RISK_WARNING"`, and Hebrew parking-zone instructions.
