"""Pydantic v2 contracts for Blender 3D City Tour Video (Agent #40)."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

RenderProfile = Literal["preview", "cinematic", "ultra_cycles"]
JobState = Literal["queued", "rendering", "completed", "failed"]
ExecutionMode = Literal["local", "worker", "offline"]


def _slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    return cleaned[:40] or "stop"


class TourStop(BaseModel):
    """Single geocoded city/landmark stop inside a 3D tour video plan."""

    city: str = Field(..., min_length=1, max_length=80)
    landmark: str = Field(default="", max_length=100)
    slug: str = Field(default="", max_length=60)
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    duration_sec: float = Field(default=5.0, ge=2.0, le=30.0)
    label_en: str = Field(..., min_length=1, max_length=64)
    label_he: str | None = Field(default=None, max_length=64)
    lighting: str = Field(default="golden_hour", max_length=32)

    @model_validator(mode="after")
    def ensure_slug(self) -> TourStop:
        if not self.slug:
            base = f"{self.city}_{self.landmark}" if self.landmark else self.city
            self.slug = _slugify(base)
        return self


class TourVideoPlan(BaseModel):
    """Schema-validated, data-driven JSON plan consumed by static Blender scripts."""

    plan_id: str = Field(..., min_length=1, max_length=64)
    trip_id: str | None = Field(default=None, max_length=128)
    title: str = Field(..., min_length=1, max_length=120)
    profile: RenderProfile = "preview"
    fps: int = Field(default=24, ge=12, le=60)
    width: int = Field(..., ge=320, le=3840)
    height: int = Field(..., ge=240, le=2160)
    stops: list[TourStop] = Field(..., min_length=1, max_length=12)
    total_frames: int = Field(..., ge=48, le=7200)
    plan_hash: str = Field(..., min_length=16, max_length=64)
    lighting: str = Field(default="golden_hour", max_length=32)
    duration_sec: int = Field(default=15, ge=2, le=300)
    profile_config: dict[str, Any] = Field(default_factory=dict)


class TourVideoRequest(BaseModel):
    """API request payload to enqueue a 3D city tour MP4 render."""

    trip_id: str | None = Field(default=None, max_length=128)
    stops: list[str | dict[str, Any]] = Field(..., min_length=1, max_length=12)
    title: str | None = Field(default=None, max_length=120)
    profile: RenderProfile = "preview"
    lighting: str = Field(default="golden_hour", max_length=32)


class TourVideoJobStatus(BaseModel):
    """Status response for queued, rendering, completed, or failed tour jobs."""

    job_id: str
    status: JobState
    profile: RenderProfile = "preview"
    progress_pct: int = Field(default=0, ge=0, le=100)
    cached: bool = False
    video_url: str | None = None
    file_size_bytes: int | None = None
    error: str | None = None
    plan_hash: str | None = None


class TourVideoCapabilities(BaseModel):
    """Runtime availability probe for local Blender or remote GPU Worker."""

    available: bool
    mode: ExecutionMode
    reason: str | None = None
    profiles: list[str] = Field(default_factory=list)
    blender_path: str | None = None
