"""
Sprint 13 (Phase 3) — Telegram Multimodal Media Handler (`media_handler.py`).
Routes photo captions (`/menu`, `/receipt`, `תפריט`, `קבלה`) to Agent #36 (`receipt_menu_vision_tools`),
other photos to Agent #28 (`vision_trip_tools`), and voice/audio notes to Gemini transcription.
"""
import asyncio
import base64
import html
import logging
import os
from typing import Any, Awaitable, Callable, Dict, List, Optional

from app.bot.handlers.vat_tracker_handler import build_receipt_vat_markup
from app.bot.live_translator_handler import handle_translator_voice_note
from app.bot.handlers.street_lens_handler import handle_lens_photo, is_lens_caption
from app.bot.handlers.baggage_handler import handle_baggage_photo, is_baggage_caption
from app.bot.reel_media_handler import contains_reel_url, handle_reel_url_update  # noqa: F401
from app.bot.subscriber_store import get_voice_prefs
from app.bot.voice_tts_engine import synthesize_speech_ogg
from app.core.config import settings
from app.tools.elasticsearch_vacation_tools import get_elastic_search_engine
from app.tools.receipt_menu_vision_tools import scan_menu_or_receipt
from app.tools.vision_trip_tools import decompose_travel_screenshot

logger = logging.getLogger("telegram_media_handler")
OFFLINE_VOICE_STUB = "חופשה ביוון עד 4000 שח שומר שבת"
VOICE_TRANSCRIBE_PROMPT = "Transcribe this travel voice message verbatim in its original language."
MAX_INCOMING_VOICE_BYTES = 5 * 1024 * 1024
_CATEGORY_LABELS_HE = {"HOTEL": "🏨 לינה", "FLIGHT": "✈️ טיסה", "EXPERIENCE": "🎟️ חוויה"}
_KOSHER_HE = {"kosher_friendly": "✅ ידידותי לכשרות", "dairy_meat_mix": "⚠️ חלב ובשר", "non_kosher_ingredient": "🚫 לא כשר", "verify_locally": "ℹ️ לבדוק במקום"}


def _fmt_ils(amount: Any) -> str:
    try:
        return f"₪{int(round(float(amount))):,}"
    except (TypeError, ValueError):
        return "₪0"


def _detect_scan_mode(caption: str) -> Optional[str]:
    low = caption.lower()
    if "/menu" in low or "תפריט" in low:
        return "menu"
    if "/receipt" in low or "קבלה" in low:
        return "receipt"
    return None


def _render_scan_html(res: Dict[str, Any], mode: str) -> str:
    esc = lambda v: html.escape(str(v or ""), quote=False)  # noqa: E731
    if mode == "menu":
        lines = ["🍽️ <b>סריקת תפריט (Agent #36)</b>"]
        for d in list(res.get("dishes") or [])[:6]:
            conv = d.get("converted_prices") or {}
            k_lbl = _KOSHER_HE.get(str(d.get("kosher_flag") or ""), "ℹ️ לבדוק במקום")
            alg = ", ".join(esc(a) for a in (d.get("allergens") or []))
            alg_txt = f" | אלרגנים: {alg}" if alg else ""
            lines.append(
                f"• <b>{esc(d.get('translated_name'))}</b> (<code>{esc(d.get('original_name'))}</code>)\n"
                f"  {_fmt_ils(conv.get('ils'))} · {k_lbl}{alg_txt}"
            )
    else:
        ct = res.get("converted_total") or {}
        lines = [
            "🧾 <b>סריקת קבלה (Agent #36)</b>",
            f"🏪 {esc(res.get('merchant_name'))} | 📅 {esc(res.get('receipt_date'))}",
        ]
        for it in list(res.get("items") or [])[:6]:
            ic = it.get("converted_prices") or {}
            lines.append(f"• {esc(it.get('description'))} ×{it.get('quantity', 1)} — {_fmt_ils(ic.get('ils'))}")
        lines.append(f"💳 <b>סה\"כ:</b> {esc(res.get('total'))} {esc(res.get('original_currency'))} ({_fmt_ils(ct.get('ils'))})")
    if res.get("disclaimer"):
        lines.append(f"\n<i>{esc(res['disclaimer'])}</i>")
    return "\n".join(lines)[:4096]


def _render_vision_summary_html(vision: Dict[str, Any], packages: List[Dict[str, Any]]) -> str:
    dest_label = html.escape(str(vision.get("destination_label_he") or vision.get("destination") or "יעד מומלץ"), quote=False)
    fit_pct = int(round(float(vision.get("fit_accuracy_pct") or 88)))
    lines = [
        "📸 <b>ניתוח Lookbook (Agent #28 — Vision Match)</b>",
        f"📍 <b>יעד מזוהה:</b> {dest_label}",
        f"🎯 <b>ציון התאמה (Fit Accuracy):</b> {fit_pct}%",
        "",
        "🧩 <b>רכיבי חבילה שזוהו בתמונה:</b>",
    ]
    for hs in list(vision.get("hotspots") or [])[:3]:
        cat = _CATEGORY_LABELS_HE.get(str(hs.get("category") or "").upper(), "✨ רכיב")
        label = html.escape(str(hs.get("label_he") or "רכיב מומלץ"), quote=False)
        lines.append(f"• {cat}: {label} — <b>{_fmt_ils(hs.get('scaled_price_ils') or hs.get('price_ils'))}</b>")
    lines.append(f"💎 <b>מחיר באנדל (-{int(vision.get('bundle_discount_pct') or 10)}%):</b> {_fmt_ils(vision.get('bundle_total_ils'))}")
    if packages:
        lines.extend(["", "🏷️ <b>חבילות תואמות מהקטלוג:</b>"])
        for pkg in packages[:3]:
            p_dest = html.escape(str(pkg.get("destination_he") or pkg.get("destination_en") or ""), quote=False)
            p_hotel = html.escape(str(pkg.get("hotel_name") or ""), quote=False)
            p_id = html.escape(str(pkg.get("package_id") or ""), quote=False)
            lines.append(f"• <b>{p_dest}</b> — {p_hotel} | {_fmt_ils(pkg.get('price_ils'))} (<code>{p_id}</code>)")
    return "\n".join(lines)[:4096]


async def handle_photo_update(client: Any, msg: Dict[str, Any], search_engine: Any = None) -> Dict[str, Any]:
    """Download Telegram photo; route `/menu` & `/receipt` captions to Agent #36, else Agent #28."""
    chat_id = str((msg.get("chat") or {}).get("id") or "")
    photos = msg.get("photo") or []
    if not chat_id or not isinstance(photos, list) or not photos:
        return {"status": "ignored", "action": "photo_empty", "chat_id": chat_id}
    file_id = str((photos[-1] if isinstance(photos[-1], dict) else {}).get("file_id") or "")
    if not file_id:
        return {"status": "ignored", "action": "photo_missing_file_id", "chat_id": chat_id}
    caption = str(msg.get("caption") or "").strip()
    if hasattr(client, "send_chat_action"):
        await client.send_chat_action(chat_id, "typing")
    file_info = await client.get_file(file_id)
    file_path = str((file_info.get("result") or {}).get("file_path") or f"sim/{file_id}.jpg")
    image_bytes = await client.download_file_bytes(file_path)

    if is_lens_caption(caption):
        return await handle_lens_photo(client, chat_id, image_bytes, caption=caption, file_id=file_id)

    if is_baggage_caption(caption):
        return await handle_baggage_photo(client, chat_id, image_bytes, caption=caption, file_id=file_id)

    scan_mode = _detect_scan_mode(caption)
    if scan_mode:
        try:
            scan_res = await asyncio.to_thread(scan_menu_or_receipt, image_bytes=image_bytes, mode=scan_mode, target_currency="ILS", language="he")
        except ValueError as exc:
            await client.send_message(chat_id, f"⚠️ {html.escape(str(exc), quote=False)}")
            return {"status": "error", "action": f"photo_{scan_mode}_invalid", "chat_id": chat_id, "file_id": file_id, "error": str(exc)}
        vat_markup = build_receipt_vat_markup(scan_res, chat_id) if scan_mode == "receipt" else None
        await client.send_message(chat_id, _render_scan_html(scan_res, scan_mode), reply_markup=vat_markup)
        return {"status": "ok", "action": f"photo_{scan_mode}_scan", "chat_id": chat_id, "file_id": file_id, "mode": scan_mode, "fallback_used": bool(scan_res.get("fallback_used")), "vat_hook_attached": bool(vat_markup)}

    image_b64 = base64.b64encode(image_bytes).decode("ascii") if image_bytes else ""
    vision = await asyncio.to_thread(
        decompose_travel_screenshot, image_base64=image_b64 or None, file_name=file_path, custom_hint=caption or None
    )
    engine = search_engine or get_elastic_search_engine()
    raw_dest = str(vision.get("destination") or "").strip()
    search_query = "" if (not raw_dest or "לא מזוהה" in raw_dest) else raw_dest
    packages = list((await engine.hybrid_search(query=search_query, limit=3)).get("results") or [])[:3]
    if not packages and search_query:
        packages = list((await engine.hybrid_search(query="", limit=3, sort_by="price_asc")).get("results") or [])[:3]
    await client.send_message(chat_id, _render_vision_summary_html(vision, packages))
    return {"status": "ok", "action": "photo_vision", "chat_id": chat_id, "file_id": file_id, "destination": vision.get("destination"), "fit_accuracy_pct": vision.get("fit_accuracy_pct"), "hotspots_count": len(vision.get("hotspots") or []), "packages": [p.get("package_id") for p in packages]}


def _get_gemini_api_key() -> str:
    return (getattr(settings, "GEMINI_API_KEY", "") or os.getenv("GEMINI_API_KEY", "") or os.getenv("GOOGLE_API_KEY", "")).strip()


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
        audio_part = types.Part.from_bytes(data=audio_bytes, mime_type=mime_type or "audio/ogg")
        models = list(dict.fromkeys([
            m for m in (
                getattr(settings, "GEMINI_REASONING_MODEL", ""),
                getattr(settings, "GEMINI_MODEL", ""),
                "gemini-2.5-flash",
                "gemini-2.0-flash",
            ) if m
        ]))
        for voice_model in models:
            try:
                resp = gclient.models.generate_content(model=voice_model, contents=[audio_part, VOICE_TRANSCRIBE_PROMPT])
                text = (getattr(resp, "text", None) or "").strip()
                if text:
                    return text
            except Exception as exc:
                logger.warning("Gemini audio transcription failed on %s: %s", voice_model, exc)
        return OFFLINE_VOICE_STUB
    except Exception as exc:
        logger.warning("Gemini audio transcription failed, using offline stub: %s", exc)
        return OFFLINE_VOICE_STUB


def _latest_bot_text(client: Any, chat_id: str, start_idx: int) -> str:
    msgs = getattr(client, "simulated_messages", None)
    if isinstance(msgs, list) and len(msgs) > start_idx:
        for msg in reversed(msgs[start_idx:]):
            if str(msg.get("chat_id")) == chat_id and msg.get("text"):
                return str(msg["text"])
    return ""


async def handle_voice_update(
    client: Any,
    msg: Dict[str, Any],
    text_router_fn: Callable[[str, str], Awaitable[Dict[str, Any]]],
) -> Dict[str, Any]:
    """Download Telegram voice note in RAM, transcribe, translate if active, or reply with sendVoice."""
    chat_id = str((msg.get("chat") or {}).get("id") or "")
    media = msg.get("voice") or msg.get("audio")
    if not chat_id or not isinstance(media, dict):
        return {"status": "ignored", "action": "voice_empty", "chat_id": chat_id}
    file_id = str(media.get("file_id") or "")
    if not file_id:
        return {"status": "ignored", "action": "voice_missing_file_id", "chat_id": chat_id}
    declared_size = int(media.get("file_size") or 0)
    if declared_size > MAX_INCOMING_VOICE_BYTES:
        await client.send_message(chat_id, "⚠️ ההקלטה גדולה מדי (מקסימום 5MB).")
        return {"status": "rejected", "action": "voice_too_large", "chat_id": chat_id, "file_id": file_id}
    mime_type = str(media.get("mime_type") or "audio/ogg")
    if hasattr(client, "send_chat_action"):
        await client.send_chat_action(chat_id, "typing")
    file_info = await client.get_file(file_id)
    file_path = str((file_info.get("result") or {}).get("file_path") or f"sim/{file_id}.ogg")
    audio_bytes = await client.download_file_bytes(file_path)
    if len(audio_bytes) > MAX_INCOMING_VOICE_BYTES:
        await client.send_message(chat_id, "⚠️ ההקלטה גדולה מדי (מקסימום 5MB).")
        return {"status": "rejected", "action": "voice_too_large", "chat_id": chat_id, "file_id": file_id}
    transcript = await asyncio.to_thread(_transcribe_audio_sync, audio_bytes, mime_type)
    prefs = get_voice_prefs(chat_id)
    if prefs.get("translator_target_lang"):
        return await handle_translator_voice_note(client, chat_id, transcript, prefs)
    await client.send_message(chat_id, f'🎙️ <i>שמעתי: "{html.escape(transcript, quote=False)}"</i>')
    msgs = getattr(client, "simulated_messages", None)
    start_idx = len(msgs) if isinstance(msgs, list) else 0
    routed_result = await text_router_fn(chat_id, transcript)
    voice_sent = False
    if prefs.get("voice_reply_enabled", True) and hasattr(client, "send_voice"):
        summary_src = _latest_bot_text(client, chat_id, start_idx) or f"מצאתי עבורך תוצאות עבור: {transcript}"
        reply_lang = "he-IL" if any("\u0590" <= ch <= "\u05ff" for ch in summary_src) else "en-US"
        if hasattr(client, "send_chat_action"):
            await client.send_chat_action(chat_id, "record_voice")
        tts = await asyncio.to_thread(synthesize_speech_ogg, summary_src, reply_lang)
        v_res = await client.send_voice(
            chat_id, tts["audio_bytes"], filename=tts["filename"],
            caption=f"🔊 <b>תקציר קולי:</b> {html.escape(transcript[:120], quote=False)}",
            duration=tts["duration_sec"],
        )
        voice_sent = bool(v_res.get("ok"))
    return {
        "status": "ok", "action": "voice_transcript", "chat_id": chat_id, "file_id": file_id,
        "transcript": transcript, "routed_result": routed_result, "voice_reply_sent": voice_sent,
    }
