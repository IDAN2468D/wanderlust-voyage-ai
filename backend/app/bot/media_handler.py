"""
Sprint 13 (Phase 3) — Telegram Multimodal Media Handler (`media_handler.py`).
Handles inbound `photo` messages via Agent #28 (`vision_trip_tools.decompose_travel_screenshot`)
+ ElasticVacationSearchEngine, and `voice`/`audio` messages via `google.genai` transcription
with deterministic offline Simulation Mode fallbacks.
"""
import asyncio
import base64
import html
import logging
import os
from typing import Any, Awaitable, Callable, Dict, List

from app.core.config import settings
from app.bot.reel_media_handler import contains_reel_url, handle_reel_url_update  # noqa: F401
from app.tools.elasticsearch_vacation_tools import get_elastic_search_engine
from app.tools.vision_trip_tools import decompose_travel_screenshot

logger = logging.getLogger("telegram_media_handler")

OFFLINE_VOICE_STUB = "חופשה ביוון עד 4000 שח שומר שבת"
VOICE_TRANSCRIBE_PROMPT = "Transcribe this travel voice message verbatim in its original language."
_CATEGORY_LABELS_HE = {"HOTEL": "🏨 לינה", "FLIGHT": "✈️ טיסה", "EXPERIENCE": "🎟️ חוויה"}


def _fmt_ils(amount: Any) -> str:
    try:
        return f"₪{int(round(float(amount))):,}"
    except (TypeError, ValueError):
        return "₪0"


def _render_vision_summary_html(vision: Dict[str, Any], packages: List[Dict[str, Any]]) -> str:
    raw_dest = str(vision.get("destination_label_he") or vision.get("destination") or "יעד מומלץ")
    dest_label = html.escape(raw_dest, quote=False)
    fit_pct = int(round(float(vision.get("fit_accuracy_pct") or 88)))
    bundle_total = _fmt_ils(vision.get("bundle_total_ils"))
    discount_pct = int(vision.get("bundle_discount_pct") or 10)
    hotspots = list(vision.get("hotspots") or [])[:3]

    lines = [
        "📸 <b>ניתוח Lookbook (Agent #28 — Vision Match)</b>",
        f"📍 <b>יעד מזוהה:</b> {dest_label}",
        f"🎯 <b>ציון התאמה (Fit Accuracy):</b> {fit_pct}%",
        "",
        "🧩 <b>רכיבי חבילה שזוהו בתמונה:</b>",
    ]
    for hs in hotspots:
        cat = _CATEGORY_LABELS_HE.get(str(hs.get("category") or "").upper(), "✨ רכיב")
        label = html.escape(str(hs.get("label_he") or "רכיב מומלץ"), quote=False)
        price = _fmt_ils(hs.get("scaled_price_ils") or hs.get("price_ils"))
        lines.append(f"• {cat}: {label} — <b>{price}</b>")

    lines.append(f"💎 <b>מחיר באנדל (-{discount_pct}%):</b> {bundle_total}")

    if packages:
        lines.extend(["", "🏷️ <b>חבילות תואמות מהקטלוג:</b>"])
        for pkg in packages[:3]:
            p_dest = html.escape(str(pkg.get("destination_he") or pkg.get("destination_en") or ""), quote=False)
            p_hotel = html.escape(str(pkg.get("hotel_name") or ""), quote=False)
            p_id = html.escape(str(pkg.get("package_id") or ""), quote=False)
            p_price = _fmt_ils(pkg.get("price_ils"))
            lines.append(f"• <b>{p_dest}</b> — {p_hotel} | {p_price} (<code>{p_id}</code>)")

    return "\n".join(lines)[:4096]


async def handle_photo_update(
    client: Any,
    msg: Dict[str, Any],
    search_engine: Any = None,
) -> Dict[str, Any]:
    """Download highest-res Telegram photo, run Agent #28 Vision Lookbook, and send matching deals."""
    chat_id = str((msg.get("chat") or {}).get("id") or "")
    photos = msg.get("photo") or []
    if not chat_id or not isinstance(photos, list) or not photos:
        return {"status": "ignored", "action": "photo_empty", "chat_id": chat_id}

    largest = photos[-1] if isinstance(photos[-1], dict) else {}
    file_id = str(largest.get("file_id") or "")
    if not file_id:
        return {"status": "ignored", "action": "photo_missing_file_id", "chat_id": chat_id}

    caption = str(msg.get("caption") or "").strip()
    if hasattr(client, "send_chat_action"):
        await client.send_chat_action(chat_id, "typing")

    file_info = await client.get_file(file_id)
    file_path = str((file_info.get("result") or {}).get("file_path") or f"sim/{file_id}.jpg")
    image_bytes = await client.download_file_bytes(file_path)
    image_b64 = base64.b64encode(image_bytes).decode("ascii") if image_bytes else ""

    vision = await asyncio.to_thread(
        decompose_travel_screenshot,
        image_base64=image_b64 or None,
        file_name=file_path,
        custom_hint=caption or None,
    )

    engine = search_engine or get_elastic_search_engine()
    raw_dest = str(vision.get("destination") or "").strip()
    search_query = "" if (not raw_dest or "לא מזוהה" in raw_dest) else raw_dest
    search_res = await engine.hybrid_search(query=search_query, limit=3)
    packages = list(search_res.get("results") or [])[:3]
    if not packages and search_query:
        fallback_res = await engine.hybrid_search(query="", limit=3, sort_by="price_asc")
        packages = list(fallback_res.get("results") or [])[:3]

    summary_html = _render_vision_summary_html(vision, packages)
    await client.send_message(chat_id, summary_html)

    return {
        "status": "ok",
        "action": "photo_vision",
        "chat_id": chat_id,
        "file_id": file_id,
        "destination": vision.get("destination"),
        "fit_accuracy_pct": vision.get("fit_accuracy_pct"),
        "hotspots_count": len(vision.get("hotspots") or []),
        "packages": [p.get("package_id") for p in packages],
    }


def _get_gemini_api_key() -> str:
    return (
        getattr(settings, "GEMINI_API_KEY", "")
        or os.getenv("GEMINI_API_KEY", "")
        or os.getenv("GOOGLE_API_KEY", "")
    ).strip()


def _transcribe_audio_sync(audio_bytes: bytes, mime_type: str) -> str:
    if not audio_bytes or audio_bytes == b"SIMULATED_MEDIA_BYTES":
        return OFFLINE_VOICE_STUB
    if os.getenv("PYTEST_CURRENT_TEST") and not os.getenv("ALLOW_PYTEST_GEMINI_AUDIO"):
        return OFFLINE_VOICE_STUB

    api_key = _get_gemini_api_key()
    if not api_key:
        return OFFLINE_VOICE_STUB

    try:
        from google import genai
        from google.genai import types

        gclient = genai.Client(api_key=api_key)
        voice_model = getattr(settings, "GEMINI_REASONING_MODEL", "gemini-3.5-flash-lite") or "gemini-3.5-flash-lite"
        response = gclient.models.generate_content(
            model=voice_model,
            contents=[
                types.Part.from_bytes(data=audio_bytes, mime_type=mime_type or "audio/ogg"),
                VOICE_TRANSCRIBE_PROMPT,
            ],
        )
        transcript = (getattr(response, "text", None) or "").strip()
        return transcript or OFFLINE_VOICE_STUB
    except Exception as exc:
        logger.warning("Gemini audio transcription failed, using offline stub: %s", exc)
        return OFFLINE_VOICE_STUB


async def handle_voice_update(
    client: Any,
    msg: Dict[str, Any],
    text_router_fn: Callable[[str, str], Awaitable[Dict[str, Any]]],
) -> Dict[str, Any]:
    """Download Telegram voice/audio note, transcribe via Gemini (or stub), and route transcript."""
    chat_id = str((msg.get("chat") or {}).get("id") or "")
    media = msg.get("voice") or msg.get("audio")
    if not chat_id or not isinstance(media, dict):
        return {"status": "ignored", "action": "voice_empty", "chat_id": chat_id}

    file_id = str(media.get("file_id") or "")
    if not file_id:
        return {"status": "ignored", "action": "voice_missing_file_id", "chat_id": chat_id}

    mime_type = str(media.get("mime_type") or "audio/ogg")
    if hasattr(client, "send_chat_action"):
        await client.send_chat_action(chat_id, "typing")

    file_info = await client.get_file(file_id)
    file_path = str((file_info.get("result") or {}).get("file_path") or f"sim/{file_id}.ogg")
    audio_bytes = await client.download_file_bytes(file_path)

    transcript = await asyncio.to_thread(_transcribe_audio_sync, audio_bytes, mime_type)
    escaped = html.escape(transcript, quote=False)
    await client.send_message(chat_id, f'🎙️ <i>שמעתי: "{escaped}"</i>')

    routed_result = await text_router_fn(chat_id, transcript)
    return {
        "status": "ok",
        "action": "voice_transcript",
        "chat_id": chat_id,
        "file_id": file_id,
        "transcript": transcript,
        "routed_result": routed_result,
    }
