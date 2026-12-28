"""Pydantic v2 contracts for Telegram Super-Swarm V2 (Agents #41-#46)."""
import re
from datetime import datetime
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
RadarVerdict = Literal["FAIR", "SLIGHTLY_HIGH", "TOURIST_TRAP"]
CurrencyCode = Literal["USD", "EUR", "ILS"]
DiaryEntryType = Literal["photo", "voice", "note", "stop"]
ClaimRegime = Literal["ISRAEL_TIBI", "EU261"]
KosherKind = Literal["chabad", "restaurant", "bakery", "market", "synagogue"]
GuidePoiSource = Literal["curated", "wikipedia_he", "wikipedia_en", "nominatim"]

def sanitize_text(value: str, max_len: int = 500) -> str:
    """Strip ASCII control characters, trim whitespace, and cap length."""
    return _CTRL_RE.sub("", str(value)).strip()[:max_len]

def _clean_opt(max_len: int):
    return BeforeValidator(lambda v: None if v is None else sanitize_text(v, max_len) if isinstance(v, str) else v)

ShortStr = Annotated[str, _clean_opt(120)]
LongStr = Annotated[str, _clean_opt(2000)]

class _SwarmBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, from_attributes=True)


# --- Agent #41: Price Drop & Mistake-Fare Sniper ---
class SniperWatchCreateRequest(_SwarmBase):
    chat_id: int
    destination: ShortStr = Field(..., min_length=2, max_length=120)
    travel_month: Optional[ShortStr] = Field(default=None, max_length=40)
    max_budget_usd: float = Field(..., gt=0, le=50000)
    bags_count: int = Field(default=1, ge=0, le=4)
    currency: CurrencyCode = "USD"

class SniperPriceBreakdown(_SwarmBase):
    base_fare_usd: float = Field(..., ge=0)
    baggage_fee_usd: float = Field(..., ge=0)
    fx_spread_usd: float = Field(..., ge=0)
    all_in_total_usd: float = Field(..., ge=0)

class SniperWatchResponse(_SwarmBase):
    id: int
    chat_id: int
    destination: str
    travel_month: Optional[str] = None
    max_budget_usd: float = Field(..., gt=0)
    baseline_price_usd: float = Field(..., ge=0)
    last_price_usd: float = Field(..., ge=0)
    drop_pct: float = 0.0
    is_mistake_fare: bool = False
    budget_hit: bool = False
    active: bool = True
    breakdown: Optional[SniperPriceBreakdown] = None
    alert_html: str = ""
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

# --- Agent #42: Live GPS Audio Tour Guide (zero GPS persistence) ---
class GuideLocationRequest(_SwarmBase):
    chat_id: int
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    city_hint: Optional[ShortStr] = Field(default=None, max_length=120)
    language: Literal["he", "en"] = "he"
    allow_dynamic: bool = True

class GuidePoiMatch(_SwarmBase):
    poi_id: str
    name: str
    city: str
    distance_m: float = Field(..., ge=0, le=1000.0)
    tip: str = ""
    source: GuidePoiSource = "curated"

class GuideAudioResponse(_SwarmBase):
    matched: bool
    cooldown_skipped: bool = False
    poi: Optional[GuidePoiMatch] = None
    script_he: str = ""
    word_count: int = Field(default=0, ge=0)
    caption_html: str = ""
    voice_ogg_bytes_len: int = Field(default=0, ge=0)
    voice_ready: bool = False

# --- Agent #43: Flight Delay & Crisis Compensation ---
class ClaimRequest(_SwarmBase):
    chat_id: int
    flight_no: ShortStr = Field(..., min_length=2, max_length=16)
    delay_hours: float = Field(..., ge=0.0, le=168.0)
    distance_km: float = Field(..., gt=0.0, le=20000.0)
    cancelled: bool = False
    extraordinary_circumstances: bool = False
    eu_carrier_or_departure: bool = True
    israel_departure_or_arrival: bool = True
    passenger_name: ShortStr = Field(default="Traveler", min_length=1, max_length=120)
    flight_date: Optional[ShortStr] = Field(default=None, max_length=32)

class StatutoryCompensation(_SwarmBase):
    regime: ClaimRegime
    eligible: bool
    amount: int = Field(..., ge=0)
    currency: Literal["ILS", "EUR"]
    reason: str

class ClaimResponse(_SwarmBase):
    claim_id: str
    flight_no: str
    delay_hours: float = Field(..., ge=0.0)
    distance_km: float = Field(..., gt=0.0)
    israel_law: StatutoryCompensation
    eu261: StatutoryCompensation
    recommended_regime: Optional[ClaimRegime] = None
    demand_letter_he: str = ""
    demand_letter_en: str = ""
    disclaimer: str
    hitl_required: bool = True

# --- Agent #44: Dynamic Shabbat & Kosher Concierge ---
class ShabbatRequest(_SwarmBase):
    chat_id: int
    city: ShortStr = Field(..., min_length=2, max_length=120)
    target_date: Optional[ShortStr] = Field(default=None, max_length=20)
    max_walk_km: float = Field(default=1.8, gt=0.0, le=5.0)
    remind: bool = False

class KosherSpot(_SwarmBase):
    name: str
    kind: KosherKind
    distance_km: float = Field(..., ge=0.0, le=5.0)
    walk_minutes: int = Field(..., ge=1, le=90)
    certification: str = ""
    address: str = ""

class ShabbatResponse(_SwarmBase):
    city: str
    target_date: str
    candle_lighting_iso: str
    havdalah_iso: str
    spots: list[KosherSpot] = Field(default_factory=list)
    checklist: list[str] = Field(default_factory=list)
    reminder_registered: bool = False
    reminder_id: Optional[int] = None

# --- Agent #45: Auto Travel Diary & 3D Memory Reel ---
class DiaryEntryCreateRequest(_SwarmBase):
    chat_id: int
    trip_id: ShortStr = Field(..., min_length=1, max_length=64)
    trip_title: ShortStr = Field(default="My Trip", min_length=1, max_length=160)
    entry_type: DiaryEntryType = "note"
    caption_or_transcript: LongStr = Field(..., min_length=1, max_length=2000)
    city: Optional[ShortStr] = Field(default=None, max_length=120)

class DiaryEntryResponse(_SwarmBase):
    id: int
    chat_id: int
    trip_id: str
    trip_title: str
    entry_type: DiaryEntryType
    caption_or_transcript: str
    city: Optional[str] = None
    created_at: Optional[datetime] = None

class DiaryCompileResponse(_SwarmBase):
    trip_id: str
    trip_title: str
    entry_count: int = Field(..., ge=0)
    cities: list[str] = Field(default_factory=list)
    summary_rtl_he: str
    export_html: str = ""
    blender_stops: list[str] = Field(default_factory=list)
    blender_ready: bool = False

# --- Agent #46: Smart Scam, Taxi & FX Rate Radar ---
class RadarRequest(_SwarmBase):
    chat_id: int
    city: ShortStr = Field(..., min_length=2, max_length=120)
    mode: Literal["taxi", "fx", "item"] = "item"
    item_or_route: LongStr = Field(..., min_length=1, max_length=200)
    quoted_price: float = Field(..., gt=0.0, le=1_000_000.0)
    currency: ShortStr = Field(default="EUR", min_length=3, max_length=6)

class RadarResponse(_SwarmBase):
    radar_id: str
    city: str
    mode: Literal["taxi", "fx", "item"]
    item_or_route: str
    quoted_price: float = Field(..., gt=0.0)
    benchmark_price: float = Field(..., ge=0.0)
    currency: str
    markup_pct: float
    verdict: RadarVerdict
    advice_he: str
    bargain_phrase_local: str = ""
    bargain_phonetic: str = ""
    voice_supported: bool = True
