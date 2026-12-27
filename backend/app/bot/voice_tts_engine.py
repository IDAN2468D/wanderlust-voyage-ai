"""
Pure in-memory Text-to-Speech (TTS) Audio Engine for Telegram sendVoice.
Zero disk writes, strict <= 450 chars / <= 2 MB / <= 60s guards, and deterministic
valid OGG/Opus-header fallback bytes for offline CI/pytest/Render environments.
"""
import base64
import hashlib
import html
import logging
import os
import re
import struct
from typing import Any, Dict, Optional

import httpx

logger = logging.getLogger("voice_tts_engine")

MAX_SPEECH_CHARS = 450
MAX_VOICE_BYTES = 2 * 1024 * 1024
MAX_VOICE_DURATION_SEC = 60

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
_MD_SYNTAX_RE = re.compile(r"[*_~`#>|]+")
_EMOJI_RE = re.compile(
    "["
    "\U0001F1E0-\U0001F1FF"
    "\U0001F300-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\U0000FE00-\U0000FE0F"
    "\U0000200D"
    "]+",
    flags=re.UNICODE,
)
_SPACE_RE = re.compile(r"\s+")


def sanitize_for_speech(text: str, max_chars: int = MAX_SPEECH_CHARS) -> str:
    """Strip HTML, Markdown, URLs, and emojis, then clamp cleanly to max_chars."""
    raw = html.unescape(str(text or ""))
    raw = _HTML_TAG_RE.sub(" ", raw)
    raw = _URL_RE.sub(" ", raw)
    raw = _MD_LINK_RE.sub(r"\1", raw)
    raw = _MD_SYNTAX_RE.sub(" ", raw)
    raw = _EMOJI_RE.sub("", raw)
    cleaned = _SPACE_RE.sub(" ", raw).strip()
    cap = max(1, min(MAX_SPEECH_CHARS, int(max_chars)))
    if len(cleaned) <= cap:
        return cleaned
    cut = cleaned[:cap].rsplit(" ", 1)[0].strip()
    return cut if len(cut) >= cap // 2 else cleaned[:cap].strip()


def _estimate_duration_sec(text: str) -> int:
    if not text:
        return 1
    return max(1, min(MAX_VOICE_DURATION_SEC, (len(text) + 12) // 13))


def _ogg_crc32(data: bytes) -> int:
    """Compute Ogg framing CRC32 (uninverted ISO 3309 polynomial 0x04C11DB7)."""
    crc = 0
    for byte in data:
        crc ^= byte << 24
        for _ in range(8):
            crc = ((crc << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if (crc & 0x80000000) else (crc << 1) & 0xFFFFFFFF
    return crc


def _build_offline_ogg_bytes(text: str, lang_code: str, duration_sec: int) -> bytes:
    """Generate deterministic valid OggS/OpusHead header bytes strictly in memory."""
    digest = hashlib.sha256(f"{lang_code}|{duration_sec}|{text}".encode("utf-8")).digest()
    # RFC 7845 OpusHead identification packet (19 bytes)
    opus_head = b"OpusHead" + struct.pack("<BBHIhB", 1, 1, 312, 48000, 0, 0)
    serial = struct.unpack("<I", digest[:4])[0]
    header_wo_crc = struct.pack(
        "<4sBBQIIIBB",
        b"OggS", 0, 0x02, 0, serial, 0, 0, 1, len(opus_head),
    )
    page_wo_crc = header_wo_crc + opus_head
    crc = _ogg_crc32(page_wo_crc)
    bos_page = page_wo_crc[:22] + struct.pack("<I", crc) + page_wo_crc[26:]

    # Minimal EOS page carrying deterministic payload digest (zero disk I/O)
    eos_payload = b"OpusTags" + struct.pack("<I", 0) + struct.pack("<I", 0) + digest[:16]
    eos_wo_crc = struct.pack(
        "<4sBBQIIIBB",
        b"OggS", 0, 0x04, duration_sec * 48000, serial, 1, 0, 1, len(eos_payload),
    ) + eos_payload
    eos_crc = _ogg_crc32(eos_wo_crc)
    eos_page = eos_wo_crc[:22] + struct.pack("<I", eos_crc) + eos_wo_crc[26:]
    return (bos_page + eos_page)[:MAX_VOICE_BYTES]


def _try_live_tts_sync(clean_text: str, lang_code: str) -> Optional[bytes]:
    """Attempt live OGG/Opus synthesis via Google Cloud TTS REST API when configured."""
    if os.getenv("PYTEST_CURRENT_TEST") and not os.getenv("ALLOW_PYTEST_LIVE_TTS"):
        return None
    api_key = os.getenv("GOOGLE_TTS_API_KEY", "").strip()
    if not api_key:
        return None
    url = f"https://texttospeech.googleapis.com/v1/text:synthesize?key={api_key}"
    payload = {
        "input": {"text": clean_text},
        "voice": {"languageCode": lang_code},
        "audioConfig": {"audioEncoding": "OGG_OPUS", "speakingRate": 1.0},
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload)
            if resp.status_code != 200:
                logger.warning("Google Cloud TTS failed (%s)", resp.status_code)
                return None
            audio_b64 = (resp.json() or {}).get("audioContent") or ""
            raw = base64.b64decode(audio_b64) if audio_b64 else b""
            if raw and len(raw) <= MAX_VOICE_BYTES and raw.startswith(b"OggS"):
                return raw
    except Exception as exc:
        logger.warning("Live TTS synthesis failed, falling back to offline OGG: %s", exc)
    return None


_CHUNK_SPLIT_CHARS = "。？！、，,.!?;:"


def _split_long_token(token: str, limit: int) -> list[str]:
    """Split a long spaceless string (e.g. Japanese/Thai) without silently dropping characters."""
    out: list[str] = []
    remaining = token
    while len(remaining) > limit:
        cut = max((remaining.rfind(sep, 0, limit + 1) for sep in _CHUNK_SPLIT_CHARS), default=-1)
        end = cut + 1 if cut >= limit // 3 else limit
        part = remaining[:end].strip()
        if part:
            out.append(part)
        remaining = remaining[end:].strip()
    if remaining:
        out.append(remaining)
    return out


def _split_tts_chunks(text: str, limit: int = 180) -> list[str]:
    chunks, cur = [], ""
    for w in text.split():
        if len(w) > limit:
            if cur:
                chunks.append(cur)
                cur = ""
            chunks.extend(_split_long_token(w, limit))
            continue
        cand = f"{cur} {w}".strip() if cur else w
        if len(cand) <= limit:
            cur = cand
        else:
            if cur:
                chunks.append(cur)
            cur = w
    if cur:
        chunks.append(cur)
    return chunks[:4]


def _try_free_tts_mp3_sync(clean_text: str, lang_code: str) -> Optional[bytes]:
    """Synthesize real playable MP3 speech via zero-key Google Translate TTS when online."""
    if os.getenv("PYTEST_CURRENT_TEST") and not os.getenv("ALLOW_PYTEST_LIVE_TTS"):
        return None
    tl = (lang_code or "he-IL").split("-", 1)[0].lower() or "he"
    parts: list[bytes] = []
    try:
        with httpx.Client(timeout=10.0, headers={"User-Agent": "Mozilla/5.0"}) as client:
            for chunk in _split_tts_chunks(clean_text):
                resp = client.get(
                    "https://translate.google.com/translate_tts",
                    params={"ie": "UTF-8", "q": chunk, "tl": tl, "client": "tw-ob"},
                )
                if resp.status_code != 200 or not resp.content:
                    logger.warning("Free TTS failed (%s) for tl=%s", resp.status_code, tl)
                    return None
                parts.append(resp.content)
        audio = b"".join(parts)
        if audio and len(audio) <= MAX_VOICE_BYTES and audio.startswith((b"ID3", b"\xff\xf3", b"\xff\xfb", b"\xff\xf2")):
            return audio
    except Exception as exc:
        logger.warning("Free TTS synthesis failed, falling back to offline OGG: %s", exc)
    return None


def synthesize_speech_ogg(text: str, lang_code: str = "he-IL") -> Dict[str, Any]:
    """Synthesize Telegram-ready playable audio bytes strictly in memory."""
    safe_lang = (lang_code or "he-IL").strip() or "he-IL"
    clean_text = sanitize_for_speech(text) or "התשובה מוכנה."
    duration_sec = _estimate_duration_sec(clean_text)
    live_bytes = _try_live_tts_sync(clean_text, safe_lang)
    if live_bytes is not None:
        return {
            "audio_bytes": live_bytes, "mime_type": "audio/ogg", "filename": "reply.ogg",
            "duration_sec": duration_sec, "provider": "google_cloud_tts", "fallback_used": False,
        }
    mp3_bytes = _try_free_tts_mp3_sync(clean_text, safe_lang)
    if mp3_bytes is not None:
        return {
            "audio_bytes": mp3_bytes, "mime_type": "audio/mpeg", "filename": "reply.mp3",
            "duration_sec": duration_sec, "provider": "google_translate_tts", "fallback_used": False,
        }
    stub_bytes = _build_offline_ogg_bytes(clean_text, safe_lang, duration_sec)
    return {
        "audio_bytes": stub_bytes, "mime_type": "audio/ogg", "filename": "reply.ogg",
        "duration_sec": duration_sec, "provider": "offline_ogg_stub", "fallback_used": True,
    }
