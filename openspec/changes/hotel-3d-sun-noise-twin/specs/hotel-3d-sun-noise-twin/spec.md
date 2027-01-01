# Specification: Hotel 3D Sun, Noise & Walkability Digital Twin (Agent #48)

## Data Contracts

### Backend Pydantic v2 (`backend/app/api/hotel_twin_schemas.py`)
```python
class HotelTwinRequest(BaseModel):
    hotel_name: str = Field(..., min_length=2, max_length=120)
    city: str = Field(..., min_length=2, max_length=80)
    lat: Optional[float] = Field(default=None, ge=-90, le=90)
    lon: Optional[float] = Field(default=None, ge=-180, le=180)
    check_in_date: str = Field(..., pattern=r"^\d{2}/\d{2}/\d{4}$")  # DD/MM/YYYY
    render_mode: Literal["auto_gpu", "webgl_only"] = "auto_gpu"

class NearbyAnchorMetric(BaseModel):
    category: Literal["metro", "chabad_kosher", "landmark", "nightlife"]
    name: str
    distance_m: int
    walk_minutes: int
    elevation_gain_m: int

class HotelTwinAnalysis(BaseModel):
    hotel_name: str
    city: str
    lat: float
    lon: float
    quietness_score: int = Field(..., ge=0, le=100)
    noise_risk_level: Literal["QUIET", "MODERATE", "HIGH_NIGHTLIFE"]
    walkability_score: int = Field(..., ge=0, le=100)
    max_slope_percent: float
    estimated_direct_sun_hours: float
    anchors: list[NearbyAnchorMetric]
    summary_he: str
    render_status: Literal["queued", "rendering", "completed", "webgl_fallback"]
    video_url: Optional[str] = None
    fallback_used: bool = False
```

### Frontend TypeScript + Zod (`frontend/lib/schemas/hotelTwinSchemas.ts`)
- Mirrors `HotelTwinRequest`, `NearbyAnchorMetric`, and `HotelTwinAnalysis` with strict bounds and `DD/MM/YYYY` check.

### SSE Event Contract
- `[STAGE: HOTEL_3D_TWIN]` emitted with `{ "stage": "HOTEL_3D_TWIN", "progress_pct": 0..100, "render_status": "rendering" | "completed" | "webgl_fallback" }`.

## ADDED Requirements

### Requirement: Zero-RCE Data-Driven Blender Scene Contract
`hotel_twin_tools.py` SHALL emit ONLY a validated JSON payload (`HotelTwinSceneJSON`) containing sanitized ASCII labels, coordinates, solar angles, and anchor markers. It SHALL NEVER generate or execute LLM-authored Python/`bpy` code.

#### Scenario: GPU Worker Online via Tailscale Funnel
- **WHEN** `POST /api/v1/hotels/3d-twin` is called with `render_mode="auto_gpu"` and `BLENDER_WORKER_URL` responds healthy
- **THEN** the worker renders a 6-second 720p H.264 turntable MP4 using Blender 5.3 (`BLENDER_EEVEE`, `BelowNormal` priority, `Semaphore(1)`)
- **AND** returns `render_status="completed"` with `video_url` plus full noise/walkability/sun metrics.

### Requirement: Seamless WebGL & Offline Fallback
If `BLENDER_WORKER_URL` is unreachable or Overpass/DEM APIs time out, the endpoint SHALL return deterministic hotel metrics and `render_status="webgl_fallback"` with `fallback_used=True` so the frontend renders the Three.js neighborhood twin immediately without error.

#### Scenario: Render Cloud without Local Laptop Online
- **WHEN** Tailscale Funnel GPU worker is offline (`502`/`504` or timeout `<= 3s`)
- **THEN** `HotelTwinCard.tsx` automatically renders the interactive Three.js fallback with noise rings and sun-angle slider in Hebrew RTL.
