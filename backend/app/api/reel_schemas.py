"""
Pydantic v2 contracts for the Reel-to-Itinerary & Walking Route Optimizer pipeline.
"""
from typing import Dict, List, Literal, Optional
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator

CurrencyCode = Literal["USD", "EUR", "ILS"]
LocaleCode = Literal["he", "en"]
SocialPlatform = Literal["tiktok", "instagram_reel", "youtube_short", "unknown"]
StopCategory = Literal[
    "sight",
    "restaurant",
    "cafe",
    "viewpoint",
    "shopping",
    "nightlife",
    "hotel",
]


class ReelExtractRequest(BaseModel):
    """Input payload for extracting a timed walking route from a short-form video URL."""

    url: str = Field(..., min_length=4, max_length=2048, description="Public TikTok, Instagram Reel, or YouTube Short URL")
    hotel_address: Optional[str] = Field(default=None, max_length=280, description="Optional starting hotel address")
    hotel_lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    hotel_lng: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    caption_hint: Optional[str] = Field(default=None, max_length=2000, description="Optional video caption or city hint")
    transcript_hint: Optional[str] = Field(default=None, max_length=4000, description="Optional video transcript text")
    trip_date: Optional[str] = Field(default=None, max_length=32, description="Target day (YYYY-MM-DD or DD/MM/YYYY)")
    currency: CurrencyCode = Field(default="ILS")
    locale: LocaleCode = Field(default="he")
    stream: bool = Field(default=False, description="When true, stream SSE stage events before final result")

    @field_validator("url")
    @classmethod
    def validate_http_url(cls, value: str) -> str:
        cleaned = (value or "").strip()
        parsed = urlparse(cleaned)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError("URL must be a valid public http:// or https:// address")
        return cleaned


class ExtractedStop(BaseModel):
    """A single deduplicated, geocoded point of interest extracted from a Reel."""

    id: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=160)
    name_he: str = Field(..., min_length=1, max_length=160)
    city: str = Field(..., min_length=1, max_length=100)
    category: StopCategory = Field(default="sight")
    lat: float = Field(..., ge=-90.0, le=90.0)
    lng: float = Field(..., ge=-180.0, le=180.0)
    duration_minutes: int = Field(default=60, ge=15, le=360)
    estimated_cost_usd: float = Field(default=0.0, ge=0.0)
    estimated_cost: float = Field(default=0.0, ge=0.0)
    currency: CurrencyCode = Field(default="ILS")
    order_index: int = Field(default=0, ge=0)
    start_time: Optional[str] = Field(default=None, max_length=10)
    end_time: Optional[str] = Field(default=None, max_length=10)
    day_header: Optional[str] = Field(default=None, max_length=16)
    distance_from_prev_km: float = Field(default=0.0, ge=0.0)
    walk_minutes_from_prev: int = Field(default=0, ge=0)
    google_maps_url: str = Field(default="")
    notes: str = Field(default="", max_length=400)


class OptimizedWalkingDay(BaseModel):
    """A 2-opt ordered walking itinerary for a single city."""

    city: str = Field(..., min_length=1, max_length=100)
    date_formatted: str = Field(..., description="Israeli locale DD/MM/YYYY date header")
    start_address: Optional[str] = Field(default=None, max_length=280)
    total_distance_km: float = Field(..., ge=0.0)
    estimated_walk_minutes: int = Field(..., ge=0)
    distance_saved_km: float = Field(default=0.0, ge=0.0)
    currency: CurrencyCode = Field(default="ILS")
    total_estimated_cost: float = Field(default=0.0, ge=0.0)
    stops: List[ExtractedStop] = Field(default_factory=list)


class ReelExtractResponse(BaseModel):
    """Typed output contract returned by POST /api/v1/reel-to-itinerary/extract."""

    source_url: str
    platform: SocialPlatform
    detected_city: str
    title: str
    currency: CurrencyCode
    locale: LocaleCode
    cities: Dict[str, List[ExtractedStop]] = Field(default_factory=dict)
    days: List[OptimizedWalkingDay] = Field(default_factory=list)
    total_stops: int = Field(..., ge=0)
    total_distance_km: float = Field(..., ge=0.0)
    fallback_used: bool = Field(default=False)
    fallback_reason: Optional[str] = Field(default=None)
    warnings: List[str] = Field(default_factory=list)


class ReelKmlExportRequest(BaseModel):
    """Payload for generating a Google My Maps .kml walking route download."""

    title: str = Field(default="Wanderlust Reel Walking Route", min_length=1, max_length=180)
    city: str = Field(default="", max_length=100)
    days: List[OptimizedWalkingDay] = Field(default_factory=list)
    stops: List[ExtractedStop] = Field(default_factory=list)
