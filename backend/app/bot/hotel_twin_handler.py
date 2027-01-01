"""Telegram /hoteltwin <hotel name, city> [DD/MM/YYYY] command handler (Agent #48)."""

from __future__ import annotations

import asyncio
import html
import re
from datetime import datetime, timedelta
from typing import Any

from app.api.hotel_twin_schemas import HotelTwinRequest
from app.bot.telegram_client import TelegramBotClient
from app.services.hotel_twin_service import create_hotel_twin, get_hotel_twin_job, stream_hotel_twin_video

_DATE_RE = re.compile(r"\b(\d{2}/\d{2}/\d{4})\b")
_RISK_LABELS_HE = {
    "QUIET": "🟢 שקט מאוד",
    "MODERATE": "🟡 רעש בינוני",
    "HIGH_NIGHTLIFE": "🔴 אזור חיי לילה רועש",
}


def parse_hoteltwin_args(arg: str) -> HotelTwinRequest:
    """Parse '/hoteltwin Hotel Name, City [DD/MM/YYYY]' into a strict request."""
    raw = (arg or "").strip()
    date_match = _DATE_RE.search(raw)
    if date_match:
        check_in = date_match.group(1)
        raw = (raw[: date_match.start()] + raw[date_match.end() :]).strip(" ,-")
    else:
        check_in = (datetime.now() + timedelta(days=30)).strftime("%d/%m/%Y")

    if "," in raw:
        hotel_part, city_part = [p.strip() for p in raw.split(",", 1)]
    elif raw:
        hotel_part, city_part = raw, "Rome"
    else:
        hotel_part, city_part = "Grand Plaza Hotel", "Rome"

    return HotelTwinRequest(
        hotel_name=(hotel_part[:120] if len(hotel_part) >= 2 else "Grand Plaza Hotel"),
        city=(city_part[:80] if len(city_part) >= 2 else "Rome"),
        check_in_date=check_in,
        render_mode="auto_gpu",
    )


async def handle_hoteltwin_command(
    client: TelegramBotClient,
    chat_id: str | int,
    arg: str = "",
    live_network: bool = True,
) -> dict[str, Any]:
    """Run Agent #48 analysis and send bilingual Hebrew RTL report to Telegram."""
    cid = str(chat_id)
    try:
        req = parse_hoteltwin_args(arg)
    except ValueError:
        await client.send_message(
            cid,
            "⚠️ פורמט לא תקין. דוגמה:\n<code>/hoteltwin Hotel Eden, Rome 15/07/2027</code>",
        )
        return {"status": "invalid_args", "action": "hoteltwin", "chat_id": cid}

    # Immediate ack: never leave the user in silence while analysis/render runs.
    await client.send_message(cid, "⏳ יוצר תאום 3D למלון… הסרטון יישלח כאן כשיהיה מוכן (עד כשתי דקות).")
    analysis = await create_hotel_twin(req, live_network=live_network)
    risk_txt = _RISK_LABELS_HE.get(analysis.noise_risk_level, analysis.noise_risk_level)
    anchor_lines = [
        f"• {html.escape(a.name)}: {a.distance_m}מ׳ (~{a.walk_minutes} דק׳, עלייה {a.elevation_gain_m}מ׳)"
        for a in analysis.anchors[:3]
    ]
    engine = getattr(analysis, "render_engine", "webgl")
    if analysis.render_status in ("queued", "rendering"):
        mode_note = ("🎥 מרנדר סרטון 3D בענן (CPU) ושולח כאן…" if engine == "cpu_fallback"
                     else "🎥 רינדור MP4 בתור ב-GPU Worker (Blender 5.3)")
    elif analysis.render_status == "completed":
        mode_note = "🎥 סרטון 3D מוכן לצפייה"
    else:
        mode_note = "🌐 תצוגת WebGL אינטראקטיבית זמינה באפליקציה"
    msg = (
        f"🏨 <b>תאום 3D למלון — {html.escape(analysis.hotel_name)}</b> ({html.escape(analysis.city)})\n"
        f"📅 צ׳ק-אין: <code>{html.escape(req.check_in_date)}</code>\n\n"
        f"🔇 <b>שקט אקוסטי:</b> {analysis.quietness_score}/100 — {risk_txt}\n"
        f"🚶 <b>נגישות רגלית:</b> {analysis.walkability_score}/100 (שיפוע מרבי: {analysis.max_slope_percent}%)\n"
        f"☀️ <b>שמש ישירה משוערת:</b> {analysis.estimated_direct_sun_hours} שעות\n\n"
        f"📍 <b>עוגנים קרובים:</b>\n" + "\n".join(anchor_lines) + f"\n\n{mode_note}"
    )
    await client.send_message(cid, msg)
    video_sent = False
    if analysis.job_id and analysis.render_status in ("queued", "rendering", "completed"):
        job = None
        for _ in range(240):
            job = await get_hotel_twin_job(analysis.job_id)
            if job is None or job.render_status in ("completed", "webgl_fallback"):
                break
            await asyncio.sleep(1.0)
        if job is not None and job.render_status == "completed" and hasattr(client, "send_video"):
            resp = await stream_hotel_twin_video(analysis.job_id)
            if resp is not None:
                chunks = [c async for c in resp.body_iterator]
                data = b"".join(c if isinstance(c, bytes) else c.encode() for c in chunks)
                if data:
                    caption = ("🎥 תאום 3D למלון — סרטון CPU בענן (לא Blender)" if job.render_engine == "cpu_fallback"
                               else "🎥 תאום 3D למלון — Blender GPU")
                    res = await client.send_video(cid, data, filename=f"hotel_twin_{analysis.job_id}.mp4",
                                                  caption=caption, duration=6)
                    video_sent = bool(res.get("ok")) if isinstance(res, dict) else False
                    analysis.render_status = "completed"
        if not video_sent:
            await client.send_message(
                cid, "⚠️ הסרטון עדיין מתרנדר או נכשל הפעם — נסו שוב בעוד רגע, "
                     "או צפו בתאום ה־3D באתר: https://wanderlust-frontend-rvw9.onrender.com/demo")
    return {
        "status": "ok",
        "action": "hoteltwin",
        "chat_id": cid,
        "render_status": analysis.render_status,
        "fallback_used": analysis.fallback_used,
        "quietness_score": analysis.quietness_score,
        "walkability_score": analysis.walkability_score,
        "video_sent": video_sent,
        "render_engine": getattr(analysis, "render_engine", "webgl"),
    }
