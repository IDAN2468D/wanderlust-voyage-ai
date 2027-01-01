"""Agent #37: Live Voice Concierge & Spatial Audio Phrasebook Tools."""

from __future__ import annotations

import base64
import html
import logging
import os
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence, Tuple

import httpx

from app.api.voice_schemas import DEFAULT_PHRASE_CATEGORIES, MAX_VOICE_AUDIO_BYTES
from app.bot.translator_phrasebook import CAT_ALIASES, PHRASEBOOK, SUPPORTED_LANGUAGES
from app.core.config import settings
from app.tools.voice_phrase_data import ENGLISH_MEANINGS, SHOPPING_PHRASES, VOICE_FALLBACK_TEMPLATES

logger = logging.getLogger("voice_concierge_tools")

_RTL_LANGS = {"he", "ar"}
_URL_RE = re.compile(r"https?://\S+")
_TAG_RE = re.compile(r"<[^>]+>")
_SENT_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")
_HE_PREFIXES = ("ב", "ל", "מ", "ה", "ו")
_CURRENCY_SYMBOL = {"ILS": "₪", "USD": "$", "EUR": "€"}
_FX_FROM_USD = {"ILS": 3.7, "USD": 1.0, "EUR": 0.92}
_VALID_CATS = {"taxi", "hotel", "allergy_kosher", "emergency", "shopping", "allergy", "kosher", "medical"}


def _today_il() -> str:
    return datetime.now().strftime("%d/%m/%Y")


def validate_ram_audio_bytes(audio_base64: Optional[str]) -> int:
    """Validate optional audio payload strictly in RAM (<= 2MB), zero disk writes."""
    if not audio_base64 or not audio_base64.strip():
        return 0
    raw = audio_base64.split(",", 1)[1] if audio_base64.startswith("data:") and "," in audio_base64 else audio_base64
    if len(raw) > ((MAX_VOICE_AUDIO_BYTES * 4) // 3) + 64:
        raise OverflowError("Audio payload exceeds 2MB RAM-only limit")
    size = len(base64.b64decode(raw, validate=True))
    if size > MAX_VOICE_AUDIO_BYTES:
        raise OverflowError(f"Audio payload ({size} bytes) exceeds 2MB RAM-only limit")
    return size


def resolve_destination_lang(destination: Optional[str]) -> str:
    """Resolve city/country/language name (Hebrew or English) to supported language code."""
    low = (destination or "").strip().lower()
    if not low:
        return "en"
    for code, (_, _, _, aliases) in SUPPORTED_LANGUAGES.items():
        if low == code or low in aliases:
            return code
    if len(low) >= 4 and low[0] in _HE_PREFIXES:
        stripped = low[1:]
        for code, (_, _, _, aliases) in SUPPORTED_LANGUAGES.items():
            if stripped in aliases:
                return code
    return next(
        (c for c, (_, _, _, al) in SUPPORTED_LANGUAGES.items() if any(len(a) >= 3 and a in low for a in al)),
        "en",
    )


def _entries_for_category(lang_code: str, category: str) -> List[Tuple[str, str, str, str]]:
    """Return list of (local_text, meaning_he, hebrew_phonetic, resolved_cat)."""
    table = PHRASEBOOK.get(lang_code) or PHRASEBOOK["en"]
    cat_low = (category or "allergy").strip().lower()
    if cat_low == "allergy_kosher":
        return [(r[0], r[1], r[2], sub) for sub in ("allergy", "kosher") for r in table.get(sub, [])[:1]]
    if cat_low == "shopping":
        rows = SHOPPING_PHRASES.get(lang_code) or SHOPPING_PHRASES["en"]
        return [(r[0], r[1], r[2], "shopping") for r in rows[:2]]
    norm = CAT_ALIASES.get(cat_low, cat_low)
    return [(r[0], r[1], r[2], norm) for r in (table.get(norm) or table.get("allergy", []))[:5]]


def get_phrasebook_cards(destination: str, category: str = "allergy", language: str = "he") -> List[Dict[str, Any]]:
    """Bridge-compatible phrasebook builder (used directly by live_translator_handler.py)."""
    lang_code = resolve_destination_lang(destination)
    bcp47 = SUPPORTED_LANGUAGES[lang_code][0]
    hint = "הצג מסך זה למקומי" if language == "he" else "Show this screen to a local"
    return [
        {
            "id": f"{lang_code}-{category}-{idx}",
            "category": category if category in _VALID_CATS else resolved_cat,
            "meaning_he": meaning_he, "meaning_en": ENGLISH_MEANINGS.get(resolved_cat, ENGLISH_MEANINGS["allergy"]),
            "local_text": local_text, "hebrew_phonetic": phonetic, "tts_locale": bcp47,
            "lang_code": lang_code, "rtl_local": lang_code in _RTL_LANGS, "show_to_local_hint": hint,
        }
        for idx, (local_text, meaning_he, phonetic, resolved_cat) in enumerate(_entries_for_category(lang_code, category))
    ]


def build_phrasebook_response(
    destination: str,
    categories: Optional[Sequence[str]] = None,
    language: str = "he",
) -> Dict[str, Any]:
    """Build complete categorized phrasebook response with Hebrew phonetics and BCP-47 locales."""
    lang_code = resolve_destination_lang(destination)
    bcp47, label_he, _, _ = SUPPORTED_LANGUAGES[lang_code]
    cats = list(dict.fromkeys(categories or DEFAULT_PHRASE_CATEGORIES))
    cards: List[Dict[str, Any]] = []
    for cat in cats:
        cards.extend(get_phrasebook_cards(destination=destination, category=cat, language=language))
    return {
        "destination": destination.strip(), "lang_code": lang_code, "language_label_he": label_he,
        "tts_locale": bcp47, "categories": cats, "cards": cards,
        "fallback_used": True, "generated_at": _today_il(), "agent_id": "voice_concierge_agent",
    }


def format_speech_summary(text: str, max_sentences: int = 3) -> str:
    """Strip markup/URLs and cap reply at max_sentences for crisp browser TTS playback."""
    cleaned = _URL_RE.sub("", html.unescape(_TAG_RE.sub(" ", text or "")))
    cleaned = re.sub(r"\s+", " ", re.sub(r"[*#`_]+", "", cleaned)).strip()
    if not cleaned:
        return ""
    sentences = [s.strip() for s in _SENT_SPLIT_RE.split(cleaned) if s.strip()]
    return " ".join(sentences[: max(1, max_sentences)])[:480]


def classify_voice_intent(query: str) -> str:
    """Route a live voice query to a concise specialist intent."""
    low = (query or "").lower()
    checks = (
        ("weather", ("מזג", "אקלים", "weather", "גשם", "טמפרטור")),
        ("kosher", ("כשר", "אלרג", "kosher", "allergy", "חלב", "אגוז", "אוכל")),
        ("budget", ("תקציב", "מחיר", "budget", "cost", "עולה", "החזר", "how much", "price")),
        ("safety", ("חירום", "שגרירות", "משטרה", "ויזה", "emergency", "visa")),
        ("phrasebook", ("שיחון", "איך אומרים", "תרגם", "phrase", "taxi", "מונית")),
    )
    return next((intent for intent, kws in checks if any(k in low for k in kws)), "general")


async def answer_voice_query(
    query: str,
    destination: Optional[str] = None,
    language: str = "he",
    currency: str = "ILS",
    audio_base64: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate speech-optimized <=3 sentence reply with 5s timeout and 100% offline fallback."""
    audio_bytes = validate_ram_audio_bytes(audio_base64)
    dest_clean = (destination or "Tokyo").strip()
    intent = classify_voice_intent(query)
    sym, meal_est = _CURRENCY_SYMBOL.get(currency, "₪"), round(28 * _FX_FROM_USD.get(currency, 3.7))
    table = VOICE_FALLBACK_TEMPLATES["en" if language == "en" else "he"]
    today = _today_il()
    spoken = format_speech_summary(
        table.get(intent, table["general"]).format(dest=dest_clean, today=today, sym=sym, meal_est=meal_est, currency=currency)
    )
    fallback_used = True
    suggested_cat = "allergy_kosher" if intent == "kosher" else ("emergency" if intent == "safety" else "taxi")
    suggested = get_phrasebook_cards(dest_clean, category=suggested_cat, language=language)[:2]

    api_key = (getattr(settings, "GEMINI_API_KEY", "") or os.getenv("GEMINI_API_KEY", "") or os.getenv("GOOGLE_API_KEY", "")).strip()
    if api_key and not os.getenv("PYTEST_CURRENT_TEST"):
        model = getattr(settings, "GEMINI_MODEL", "gemini-2.0-flash") or "gemini-2.0-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        prompt = f"Answer in {'Hebrew' if language == 'he' else 'English'} in at most 2 concise sentences suitable for TTS. Destination: {dest_clean}. Currency: {currency}. Question: {query}"
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.post(url, json={"contents": [{"parts": [{"text": prompt}]}]})
                if resp.status_code == 200:
                    parts = (((resp.json().get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
                    candidate = format_speech_summary("".join(p.get("text", "") for p in parts if isinstance(p, dict)))
                    if candidate:
                        spoken, fallback_used = candidate, False
        except Exception as exc:
            logger.warning("Voice concierge Gemini fallback (%s)", type(exc).__name__)

    return {
        "spoken_text": spoken,
        "display_text": spoken,
        "tts_locale": "he-IL" if language == "he" else "en-US",
        "stage": "VOICE_CONCIERGE",
        "intent": intent,
        "currency": currency,
        "date_formatted": today,
        "suggested_phrases": suggested,
        "fallback_used": fallback_used,
        "ram_only_audio_bytes": audio_bytes,
    }
