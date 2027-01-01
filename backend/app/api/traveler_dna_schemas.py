"""Pydantic v2 schemas for Agent #55 — Portable Traveler DNA Passport."""
from __future__ import annotations

import re
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

DNA_CONTEXT_URN = "urn:wanderlust:traveler-dna:v1"
DNA_SCHEMA_VERSION = "1.0.0"
_DATE_RE = re.compile(r"^\d{2}/\d{2}/\d{4}$")

KosherLevel = Literal["none", "kosher_style", "strict_glatt"]
CurrencyCode = Literal["ILS", "USD", "EUR"]


def validate_il_date(value: str) -> str:
    """Strictly validate a DD/MM/YYYY calendar date string."""
    if not _DATE_RE.match(value):
        raise ValueError("Date must use DD/MM/YYYY format.")
    datetime.strptime(value, "%d/%m/%Y")
    return value


class TravelerDnaInput(BaseModel):
    """Non-PII traveler taste vector and constraints (rejects unknown fields)."""

    model_config = ConfigDict(extra="forbid")

    pace_score: int = Field(default=60, ge=0, le=100)
    luxury_score: int = Field(default=55, ge=0, le=100)
    culinary_score: int = Field(default=70, ge=0, le=100)
    quiet_sleep_priority: int = Field(default=75, ge=0, le=100)
    max_daily_walk_km: float = Field(default=8.0, ge=1.0, le=30.0)
    kosher_level: KosherLevel = "none"
    shabbat_observant: bool = False
    preferred_currency: CurrencyCode = "ILS"
    allergies_tags: list[str] = Field(default_factory=list, max_length=10)


class TravelerDnaPassport(BaseModel):
    """HMAC-SHA256 signed, zero-PII Portable Traveler DNA passport."""

    model_config = ConfigDict(extra="forbid")

    context_urn: str = DNA_CONTEXT_URN
    schema_version: str = DNA_SCHEMA_VERSION
    issued_at_date: str = Field(..., description="Issue date in DD/MM/YYYY format.")
    persona_label_he: str = Field(..., min_length=2, max_length=80)
    preferences: TravelerDnaInput
    pii_stripped: bool = True
    signature_sha256: str = Field(..., min_length=64, max_length=64)

    @field_validator("issued_at_date")
    @classmethod
    def _check_issued_date(cls, value: str) -> str:
        return validate_il_date(value)


class TravelerDnaVerifyResponse(BaseModel):
    """Verification outcome for a Portable Traveler DNA passport."""

    model_config = ConfigDict(extra="forbid")

    valid: bool
    reason: Optional[str] = None
    context_urn: str = DNA_CONTEXT_URN
    issued_at_date: Optional[str] = None
    pii_clean: bool = True
