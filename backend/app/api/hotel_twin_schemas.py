"""Pydantic v2 contracts for Hotel 3D Sun, Noise & Walkability Twin (Agent #48)."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

NoiseRiskLevel = Literal["QUIET", "MODERATE", "HIGH_NIGHTLIFE"]
RenderMode = Literal["auto_gpu", "webgl_only"]
RenderStatus = Literal["queued", "rendering", "completed", "webgl_fallback"]
RenderEngine = Literal["blender_gpu", "cpu_fallback", "webgl"]
AnchorCategory = Literal["metro", "chabad_kosher", "landmark", "nightlife"]

_DDMMYYYY_RE = re.compile(r"^\d{2}/\d{2}/\d{4}$")
_SAFE_ASCII_RE = re.compile(r"^[A-Za-z0-9 \-.,&/()]+$")
_FORBIDDEN_TOKENS = (
    "__import__", "import ", "exec(", "eval(", "compile(",
    "os.", "subprocess", "sys.", "open(", "bpy.", "lambda ",
    ";", "`", "$(", "${", "\n", "\r",
)


def _check_safe_ascii_label(value: str, field_name: str = "label") -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} cannot be empty")
    low = cleaned.lower()
    for tok in _FORBIDDEN_TOKENS:
        if tok in low:
            raise ValueError(f"Unsafe token rejected in {field_name}: {tok!r}")
    if not _SAFE_ASCII_RE.match(cleaned):
        raise ValueError(f"{field_name} must contain only safe ASCII characters")
    return cleaned


class HotelTwinRequest(BaseModel):
    """API request payload for analyzing a hotel's 3D neighborhood twin."""

    model_config = ConfigDict(extra="forbid")

    hotel_name: str = Field(..., min_length=2, max_length=120)
    city: str = Field(..., min_length=2, max_length=80)
    lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    lon: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    check_in_date: str = Field(..., pattern=r"^\d{2}/\d{2}/\d{4}$")
    render_mode: RenderMode = "auto_gpu"

    @field_validator("check_in_date")
    @classmethod
    def validate_calendar_date(cls, value: str) -> str:
        if not _DDMMYYYY_RE.match(value):
            raise ValueError("check_in_date must match DD/MM/YYYY")
        try:
            datetime.strptime(value, "%d/%m/%Y")
        except ValueError as exc:
            raise ValueError(f"Invalid calendar date: {value}") from exc
        return value


class NearbyAnchorMetric(BaseModel):
    """Distance, walk time, and DEM elevation gain to a neighborhood anchor."""

    category: AnchorCategory
    name: str = Field(..., min_length=1, max_length=100)
    distance_m: int = Field(..., ge=0, le=20000)
    walk_minutes: int = Field(..., ge=0, le=240)
    elevation_gain_m: int = Field(..., ge=-500, le=500)


class AcousticRing(BaseModel):
    """Color-coded acoustic risk ring for Blender/Three.js overlay."""

    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=60)
    radius_m: float = Field(..., ge=10.0, le=350.0)
    risk_level: NoiseRiskLevel
    offset_x_m: float = Field(default=0.0, ge=-300.0, le=300.0)
    offset_y_m: float = Field(default=0.0, ge=-300.0, le=300.0)

    @field_validator("label")
    @classmethod
    def safe_label(cls, v: str) -> str:
        return _check_safe_ascii_label(v, "ring.label")


class SolarKeyframe(BaseModel):
    """Hourly sun azimuth/elevation angle for trip-date shadow sweep."""

    model_config = ConfigDict(extra="forbid")

    hour: int = Field(..., ge=5, le=22)
    azimuth_deg: float = Field(..., ge=0.0, le=360.0)
    elevation_deg: float = Field(..., ge=-90.0, le=90.0)


class SceneAnchorPin(BaseModel):
    """Sanitized ASCII-only 3D pin marker consumed by static Blender script."""

    model_config = ConfigDict(extra="forbid")

    category: AnchorCategory
    label: str = Field(..., min_length=1, max_length=48)
    offset_x_m: float = Field(..., ge=-350.0, le=350.0)
    offset_y_m: float = Field(..., ge=-350.0, le=350.0)
    elevation_gain_m: int = Field(..., ge=-120, le=120)

    @field_validator("label")
    @classmethod
    def safe_label(cls, v: str) -> str:
        return _check_safe_ascii_label(v, "anchor.label")


class HotelTwinSceneJSON(BaseModel):
    """Zero-RCE, strictly validated JSON payload passed to render_hotel_twin.py."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = "1.0"
    hotel_label: str = Field(..., min_length=1, max_length=48)
    city_label: str = Field(..., min_length=1, max_length=40)
    check_in_date: str = Field(..., pattern=r"^\d{2}/\d{2}/\d{4}$")
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    hotel_height_m: float = Field(default=24.0, ge=6.0, le=120.0)
    quietness_score: int = Field(..., ge=0, le=100)
    noise_risk_level: NoiseRiskLevel
    walkability_score: int = Field(..., ge=0, le=100)
    max_slope_percent: float = Field(..., ge=0.0, le=45.0)
    estimated_direct_sun_hours: float = Field(..., ge=0.0, le=16.0)
    solar_keyframes: list[SolarKeyframe] = Field(..., min_length=2, max_length=14)
    acoustic_rings: list[AcousticRing] = Field(..., min_length=1, max_length=8)
    anchors: list[SceneAnchorPin] = Field(..., min_length=1, max_length=10)
    width: int = Field(default=1280, ge=640, le=1280)
    height: int = Field(default=720, ge=360, le=720)
    fps: int = Field(default=24, ge=12, le=30)
    total_frames: int = Field(default=144, ge=48, le=144)

    @field_validator("hotel_label", "city_label")
    @classmethod
    def validate_ascii_labels(cls, v: str) -> str:
        return _check_safe_ascii_label(v, "scene_label")


class HotelTwinAnalysis(BaseModel):
    """Analytical hotel neighborhood result returned by Agent #48 API/MCP."""

    hotel_name: str
    city: str
    lat: float
    lon: float
    quietness_score: int = Field(..., ge=0, le=100)
    noise_risk_level: NoiseRiskLevel
    walkability_score: int = Field(..., ge=0, le=100)
    max_slope_percent: float
    estimated_direct_sun_hours: float
    anchors: list[NearbyAnchorMetric]
    summary_he: str
    render_status: RenderStatus
    video_url: Optional[str] = None
    fallback_used: bool = False
    render_engine: RenderEngine = "webgl"
    job_id: Optional[str] = None
    check_in_date: Optional[str] = None
    solar_keyframes: list[SolarKeyframe] = Field(default_factory=list)
    acoustic_rings: list[AcousticRing] = Field(default_factory=list)
    scene_json: Optional[HotelTwinSceneJSON] = None


class HotelTwinJobResponse(BaseModel):
    """Status payload for GET /api/v1/hotels/3d-twin/{job_id}."""

    job_id: str
    render_status: RenderStatus
    progress_pct: int = Field(default=0, ge=0, le=100)
    video_url: Optional[str] = None
    error: Optional[str] = None
    fallback_used: bool = False
    render_engine: RenderEngine = "webgl"
