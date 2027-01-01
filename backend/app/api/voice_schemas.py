"""Pydantic v2 contracts for Live Voice Concierge & Spatial Audio Phrasebook (Agent #37)."""

from __future__ import annotations

import base64
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_VOICE_AUDIO_BYTES = 2 * 1024 * 1024  # 2 MB RAM-only safety ceiling

PhraseCategory = Literal[
    "taxi",
    "hotel",
    "allergy_kosher",
    "emergency",
    "shopping",
    "allergy",
    "kosher",
    "medical",
]

DEFAULT_PHRASE_CATEGORIES: List[PhraseCategory] = [
    "taxi",
    "hotel",
    "allergy_kosher",
    "emergency",
    "shopping",
]


class PhraseCard(BaseModel):
    """Single localized travel phrase with Hebrew phonetic transliteration and TTS locale."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1, max_length=64)
    category: PhraseCategory
    meaning_he: str = Field(..., min_length=1, max_length=300)
    meaning_en: str = Field(..., min_length=1, max_length=300)
    local_text: str = Field(..., min_length=1, max_length=400)
    hebrew_phonetic: str = Field(..., min_length=1, max_length=400)
    tts_locale: str = Field(..., pattern=r"^[a-z]{2}-[A-Z]{2}$")
    lang_code: str = Field(..., min_length=2, max_length=5)
    rtl_local: bool = False
    show_to_local_hint: str = Field(default="הצג מסך זה למקומי", max_length=120)


class PhrasebookRequest(BaseModel):
    """Request payload for POST /api/v1/voice/phrasebook."""

    model_config = ConfigDict(extra="forbid")

    destination: str = Field(..., min_length=1, max_length=120)
    categories: List[PhraseCategory] = Field(
        default_factory=lambda: list(DEFAULT_PHRASE_CATEGORIES),
        min_length=1,
        max_length=8,
    )
    language: Literal["he", "en"] = "he"

    @field_validator("destination")
    @classmethod
    def _clean_destination(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("destination must not be empty")
        return cleaned


class PhrasebookResponse(BaseModel):
    """Response payload for POST /api/v1/voice/phrasebook."""

    model_config = ConfigDict(extra="forbid")

    destination: str
    lang_code: str
    language_label_he: str
    tts_locale: str
    categories: List[PhraseCategory]
    cards: List[PhraseCard]
    fallback_used: bool = True
    generated_at: str = Field(..., description="Israeli date format DD/MM/YYYY")
    agent_id: str = "voice_concierge_agent"


class VoiceQueryRequest(BaseModel):
    """Request payload for POST /api/v1/voice/concierge-stream."""

    model_config = ConfigDict(extra="forbid")

    query: str = Field(..., min_length=1, max_length=600)
    destination: Optional[str] = Field(default=None, max_length=120)
    language: Literal["he", "en"] = "he"
    session_id: Optional[str] = Field(default=None, max_length=80)
    currency: Literal["ILS", "USD", "EUR"] = "ILS"
    audio_base64: Optional[str] = None
    mime_type: Optional[str] = Field(default=None, max_length=64)

    @field_validator("query")
    @classmethod
    def _clean_query(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("query must not be empty")
        return cleaned

    @field_validator("audio_base64")
    @classmethod
    def _validate_base64_syntax(cls, value: Optional[str]) -> Optional[str]:
        if value is None or not value.strip():
            return None
        raw = value.split(",", 1)[1] if value.startswith("data:") and "," in value else value
        # Fast pre-check so oversized strings fail before allocating full decoded buffer
        if len(raw) > ((MAX_VOICE_AUDIO_BYTES * 4) // 3) + 64:
            return raw  # Handled in route/tool to emit HTTP 413 cleanly
        try:
            base64.b64decode(raw, validate=True)
        except Exception as exc:
            raise ValueError("Invalid base64 audio payload") from exc
        return raw


class VoiceConciergeReply(BaseModel):
    """Speech-optimized concierge reply chunk emitted over SSE."""

    model_config = ConfigDict(extra="forbid")

    spoken_text: str = Field(..., min_length=1, max_length=500)
    display_text: str = Field(..., min_length=1, max_length=1200)
    tts_locale: str
    stage: str = "VOICE_CONCIERGE"
    intent: str = "general"
    currency: Literal["ILS", "USD", "EUR"] = "ILS"
    date_formatted: str = Field(..., description="DD/MM/YYYY")
    suggested_phrases: List[PhraseCard] = Field(default_factory=list)
    fallback_used: bool = True
    ram_only_audio_bytes: int = 0
