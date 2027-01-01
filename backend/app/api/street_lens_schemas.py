"""Pydantic v2 schemas for Agent #49 — Street Sign, Transit Machine & Product AR Vision Lens.

Privacy-by-design: RAM-only image bytes (<= 5 MB), zero disk/DB media persistence,
zero license-plate/face/card PII storage, and zero GPS logging.
"""
from __future__ import annotations

from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field

StreetLensCategory = Literal[
    "transit_kiosk",
    "parking_ztl_sign",
    "supermarket_product",
    "pharmacy_label",
    "general_sign",
]
StreetLensVerdict = Literal["SAFE_CLEAR", "CAUTION", "RISK_WARNING"]
CurrencyCode = Literal["ILS", "USD", "EUR"]
LanguageCode = Literal["he", "en"]

MAX_LENS_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_LENS_MIMES = frozenset({"image/jpeg", "image/png", "image/webp"})


class StreetLensJsonRequest(BaseModel):
    """Optional JSON base64 request payload for POST /api/v1/vision/street-lens."""

    model_config = ConfigDict(extra="forbid")

    image_base64: str = Field(..., min_length=4, description="Base64-encoded JPEG/PNG/WEBP image (<= 5 MB decoded).")
    mime_type: Optional[str] = Field(default=None, max_length=40)
    category_hint: Optional[StreetLensCategory] = Field(default=None)
    city_hint: Optional[str] = Field(default=None, max_length=80)
    currency: CurrencyCode = Field(default="ILS")
    language: LanguageCode = Field(default="he")
    stream: bool = Field(default=False)


class StreetLensResponse(BaseModel):
    """Structured AR Vision Lens result matching OpenSpec contract."""

    category: StreetLensCategory
    verdict: StreetLensVerdict
    headline_he: str
    headline_en: str = ""
    detected_original_text: str
    step_by_step_he: List[str] = Field(default_factory=list)
    step_by_step_en: List[str] = Field(default_factory=list)
    risk_flags_he: List[str] = Field(default_factory=list)
    estimated_fine_or_price_ils: Optional[float] = Field(default=None, ge=0)
    estimated_fine_or_price_usd: Optional[float] = Field(default=None, ge=0)
    estimated_fine_or_price_eur: Optional[float] = Field(default=None, ge=0)
    disclaimer_he: Optional[str] = None
    disclaimer_en: Optional[str] = None
    mime_type: str = "image/jpeg"
    size_bytes: int = Field(default=0, ge=0, le=MAX_LENS_IMAGE_BYTES)
    date_formatted: str = ""
    pii_redacted: bool = True
    stored_to_disk: bool = False
    fallback_used: bool = False
