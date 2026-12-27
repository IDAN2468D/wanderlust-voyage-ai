"""Telegram /tourvideo [preview|cinematic] command handler (Agent #40)."""

from __future__ import annotations

import asyncio
import html
import logging
from typing import Any

import httpx

from app.api.blender_tour_schemas import RenderProfile, TourVideoRequest
from app.bot.telegram_client import TelegramBotClient
from app.services.blender_tour_service import (
    WorkerOfflineError,
    get_capabilities,
    get_tour_video_job,
    stream_tour_video_response,
    submit_tour_video_job,
)

logger = logging.getLogger("tour_video_handler")
MAX_TELEGRAM_VIDEO_BYTES = 50 * 1024 * 1024
DEFAULT_STOPS = ["Paris - Eiffel Tower", "Rome - Colosseum", "Athens - Acropolis"]
_ALLOWED_PROFILES: set[str] = {"preview", "cinematic"}
_OFFLINE_MSG_HE = (
    "🎬 שירות רינדור סרטוני ה-3D (Blender Worker) אינו זמין כרגע.\n"
    "אנא נסו שוב מאוחר יותר או הפעילו את שרת ה-GPU המקומי."
)


def parse_tourvideo_args(arg: str) -> tuple[RenderProfile, list[str]]:
    """Parse '/tourvideo [preview|cinematic] [stop1, stop2, ...]' safely."""
    raw = (arg or "").strip()
    if not raw:
        return "preview", list(DEFAULT_STOPS)
    parts = raw.split(maxsplit=1)
    first = parts[0].lower()
    if first in _ALLOWED_PROFILES:
        profile: RenderProfile = first  # type: ignore[assignment]
        rest = parts[1].strip() if len(parts) > 1 else ""
    else:
        profile, rest = "preview", raw
    stops = [s.strip() for s in rest.split(",") if s.strip()][:6] if rest else list(DEFAULT_STOPS)
    return profile, stops


async def _collect_mp4_bytes(job_id: str) -> tuple[bytes | None, str | None]:
    """Read streamed MP4 up to Telegram's 50MB limit without unbounded buffering."""
    resp = await stream_tour_video_response(job_id)
    if resp is None:
        return None, "קובץ הווידאו לא נמצא."
    chunks: list[bytes] = []
    total = 0
    iterator = resp.body_iterator
    async for raw_chunk in iterator:
        chunk = raw_chunk if isinstance(raw_chunk, bytes) else raw_chunk.encode("utf-8")
        total += len(chunk)
        if total > MAX_TELEGRAM_VIDEO_BYTES:
            return None, "קובץ הווידאו חורג ממגבלת 50MB של טלגרם."
        chunks.append(chunk)
    data = b"".join(chunks)
    if not data:
        return None, "קובץ הווידאו שהתקבל ריק."
    return data, None


async def handle_tourvideo_command(
    client: TelegramBotClient,
    chat_id: str | int,
    arg: str = "",
    poll_interval_sec: float = 2.0,
    max_wait_sec: float = 240.0,
) -> dict[str, Any]:
    """Queue a 3D city tour MP4 render, poll progress, and send via sendVideo."""
    cid = str(chat_id)
    profile, stops = parse_tourvideo_args(arg)

    caps = get_capabilities()
    if not caps.available:
        await client.send_message(cid, _OFFLINE_MSG_HE)
        return {"status": "offline", "action": "tourvideo", "reason": caps.reason or "worker_offline", "chat_id": cid}

    label = "1080p קולנועי" if profile == "cinematic" else "720p תצוגה מקדימה"
    safe_stops = html.escape(" ← ".join(stops))
    await client.send_message(
        cid,
        f"🎬 מתחיל רינדור סרטון סיור 3D (<code>{profile}</code> — {label})\n"
        f"📍 עצירות: {safe_stops}\n"
        "⏳ תקבלו את הסרטון כאן מיד עם סיום הרינדור.",
    )
    await client.send_chat_action(cid, "upload_video")

    try:
        job = await submit_tour_video_job(TourVideoRequest(stops=stops, profile=profile))
    except WorkerOfflineError:
        await client.send_message(cid, _OFFLINE_MSG_HE)
        return {"status": "offline", "action": "tourvideo", "reason": "worker_offline", "chat_id": cid}
    except (RuntimeError, ValueError, OSError, httpx.HTTPError) as exc:
        logger.warning("Failed to submit /tourvideo job: %s", exc)
        await client.send_message(cid, "❌ לא ניתן היה להתחיל את רינדור הסרטון כרגע.")
        return {"status": "error", "action": "tourvideo", "error": str(exc), "chat_id": cid}

    waited = 0.0
    while job.status in ("queued", "rendering") and waited < max_wait_sec:
        await asyncio.sleep(poll_interval_sec)
        waited += poll_interval_sec
        latest = await get_tour_video_job(job.job_id)
        if latest is None:
            break
        job = latest

    if job.status != "completed":
        err = html.escape(job.error or "הרינדור לא הסתיים בזמן.")
        await client.send_message(cid, f"❌ רינדור סרטון הסיור נכשל: {err}")
        return {"status": "failed", "action": "tourvideo", "job_id": job.job_id, "error": job.error, "chat_id": cid}

    if job.file_size_bytes and job.file_size_bytes > MAX_TELEGRAM_VIDEO_BYTES:
        await client.send_message(cid, "⚠️ הסרטון גדול מ-50MB ולא ניתן לשלוח אותו בטלגרם. נסו פרופיל <code>preview</code>.")
        return {"status": "too_large", "action": "tourvideo", "job_id": job.job_id, "chat_id": cid}

    video_bytes, err_msg = await _collect_mp4_bytes(job.job_id)
    if err_msg or not video_bytes:
        await client.send_message(cid, f"❌ {html.escape(err_msg or 'שגיאה בקריאת הקובץ.')}")
        return {"status": "failed", "action": "tourvideo", "job_id": job.job_id, "error": err_msg, "chat_id": cid}

    cache_note = " (מהמטמון ⚡)" if job.cached else ""
    caption = f"🎥 <b>סרטון סיור 3D ({profile}){cache_note}</b>\n📍 {safe_stops}"
    send_res = await client.send_video(cid, video_bytes, filename=f"tour_{job.job_id}.mp4", caption=caption)
    if not send_res.get("ok"):
        await client.send_message(cid, "❌ שליחת הסרטון לטלגרם נכשלה.")
        return {"status": "send_failed", "action": "tourvideo", "job_id": job.job_id, "chat_id": cid}

    return {
        "status": "ok",
        "action": "tourvideo",
        "job_id": job.job_id,
        "profile": profile,
        "cached": job.cached,
        "file_size_bytes": len(video_bytes),
        "chat_id": cid,
    }
