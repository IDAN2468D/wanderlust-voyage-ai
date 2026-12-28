"""Agent #45 (/diary): Daily RTL Hebrew travel diary, HTML album & Blender handoff."""
from __future__ import annotations

import html
import re
from collections import OrderedDict
from datetime import datetime
from typing import Any

from app.tools.swarm_v2.schemas import DiaryCompileResponse, sanitize_text

_TYPE_ICON: dict[str, str] = {"photo": "📸", "voice": "🎙", "stop": "📍", "note": "📝"}
_TYPE_LABEL: dict[str, str] = {"photo": "תמונה", "voice": "הודעה קולית", "stop": "עצירה", "note": "רשומה"}


def _format_entry_date(raw: Any) -> str:
    if isinstance(raw, datetime):
        return raw.strftime("%d/%m/%Y")
    if isinstance(raw, str) and raw.strip():
        s = raw.strip()
        for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
            try:
                return datetime.strptime(s[:10], fmt).strftime("%d/%m/%Y")
            except ValueError:
                continue
        try:
            return datetime.fromisoformat(s.replace("Z", "+00:00")).strftime("%d/%m/%Y")
        except ValueError:
            pass
    return "ללא תאריך"


def _group_and_extract(entries: list[dict[str, Any]]) -> tuple[OrderedDict[str, list[dict[str, str]]], list[str]]:
    grouped: OrderedDict[str, list[dict[str, str]]] = OrderedDict()
    stops: list[str] = []
    seen_stops: set[str] = set()
    for item in entries:
        day_key = _format_entry_date(item.get("created_at"))
        etype = sanitize_text(str(item.get("entry_type") or "note"), 16).lower()
        if etype not in _TYPE_ICON:
            etype = "note"
        city = sanitize_text(str(item.get("city") or ""), 80)
        body = sanitize_text(str(item.get("caption_or_transcript") or ""), 2000)
        if not body and not city:
            continue
        if city and city.lower() not in seen_stops:
            seen_stops.add(city.lower())
            stops.append(city)
        grouped.setdefault(day_key, []).append({"entry_type": etype, "city": city, "body": body})
    return grouped, stops


def build_daily_rtl_summary(
    trip_id: str,
    entries: list[dict[str, Any]],
    trip_title: str | None = None,
) -> DiaryCompileResponse:
    """Group sanitized entries by DD/MM/YYYY and build RTL Hebrew diary highlights."""
    clean_id = sanitize_text(trip_id, 64) or "trip"
    inferred_title = trip_title or (entries[0].get("trip_title") if entries else None) or "היומן שלי"
    clean_title = sanitize_text(str(inferred_title), 120) or "היומן שלי"
    grouped, stops = _group_and_extract(entries)
    total = sum(len(items) for items in grouped.values())

    lines: list[str] = [f"📖 סיכום יומן מסע: {clean_title}"]
    if stops:
        lines.append(f"🗺 תחנות במסלול ({len(stops)}): {' ← '.join(stops)}")
    if not grouped:
        lines.append("טרם נוספו רשומות ליומן הטיול.")
    else:
        for day_str, day_items in grouped.items():
            lines.append(f"\n🗓 {day_str} ({len(day_items)} רגעים)")
            for row in day_items:
                icon = _TYPE_ICON[row["entry_type"]]
                prefix = f"[{row['city']}] " if row["city"] else ""
                lines.append(f"  {icon} {prefix}{row['body']}")

    compiled = DiaryCompileResponse(
        trip_id=clean_id,
        trip_title=clean_title,
        entry_count=total,
        cities=stops,
        summary_rtl_he="\n".join(lines),
        blender_stops=list(stops),
        blender_ready=bool(stops),
    )
    compiled.export_html = render_diary_html_album(compiled, entries)
    return compiled


def render_diary_html_album(compiled: DiaryCompileResponse, entries: list[dict[str, Any]]) -> str:
    """Render a standalone XSS-safe RTL HTML travel album ready for PDF printing."""
    grouped, stops = _group_and_extract(entries)
    esc_title = html.escape(compiled.trip_title)
    esc_trip_id = html.escape(compiled.trip_id)
    pills = "".join(f'<span class="stop">{html.escape(s)}</span>' for s in (stops or compiled.cities))
    sections: list[str] = []
    for day_str, day_items in grouped.items():
        cards = []
        for row in day_items:
            icon = _TYPE_ICON[row["entry_type"]]
            label = _TYPE_LABEL[row["entry_type"]]
            city_html = f'<span class="city">{html.escape(row["city"])}</span>' if row["city"] else ""
            cards.append(
                f'<div class="entry"><div class="meta">{icon} <b>{label}</b> {city_html}</div>'
                f'<p>{html.escape(row["body"])}</p></div>'
            )
        sections.append(f'<section class="day"><h2>🗓 {html.escape(day_str)}</h2>{"".join(cards)}</section>')
    body_html = "".join(sections) or '<p class="empty">אין עדיין רשומות ביומן זה.</p>'
    return (
        '<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="utf-8">'
        f'<title>{esc_title} — אלבום מסע</title>'
        '<style>'
        'body{font-family:Arial,Helvetica,sans-serif;background:#0f172a;color:#f8fafc;margin:0;padding:24px;line-height:1.6;}'
        '.wrap{max-width:820px;margin:0 auto;background:rgba(30,41,59,0.88);border:1px solid rgba(255,255,255,0.14);border-radius:18px;padding:28px;}'
        'h1{margin:0 0 6px;font-size:26px;}h2{font-size:18px;color:#7dd3fc;border-bottom:1px solid rgba(255,255,255,0.12);padding-bottom:6px;}'
        '.sub{color:#cbd5e1;font-size:13px;margin-bottom:14px;}'
        '.stops{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 20px;}'
        '.stop{background:#0284c7;color:#fff;padding:4px 12px;border-radius:999px;font-size:13px;}'
        '.entry{background:rgba(15,23,42,0.65);border-radius:12px;padding:12px 16px;margin:10px 0;}'
        '.meta{font-size:13px;color:#bae6fd;margin-bottom:4px;}.city{background:#334155;padding:2px 8px;border-radius:6px;margin-right:6px;}'
        'p{margin:0;white-space:pre-wrap;}.empty{color:#94a3b8;}'
        '@media print{body{background:#fff;color:#0f172a;}.wrap{background:#fff;border:none;}.entry{background:#f1f5f9;}h2{color:#0369a1;}}'
        '</style></head><body><div class="wrap">'
        f'<h1>📖 {esc_title}</h1>'
        f'<div class="sub">מזהה טיול: {esc_trip_id} · סה"כ רשומות: {compiled.entry_count}</div>'
        f'<div class="stops">{pills}</div>{body_html}</div></body></html>'
    )


def build_blender_tour_payload(compiled: DiaryCompileResponse) -> dict[str, Any]:
    """Build handoff job payload for Agent #40 (generate_blender_city_tour_video)."""
    stops = list(compiled.blender_stops or compiled.cities)
    duration = max(6, len(stops) * 4)
    return {
        "agent": "agent_40_blender_city_tour",
        "tool": "generate_blender_city_tour_video",
        "trip_id": compiled.trip_id,
        "title": compiled.trip_title,
        "stops": stops,
        "status": "queued_or_fallback",
        "render_spec": {
            "worker": "blender_5_3_rtx_5060",
            "resolution": "1920x1080",
            "fps": 30,
            "rtl_subtitles": True,
            "duration_per_stop_sec": 4,
            "total_duration_sec": duration,
            "fallback_mode": "storyboard_html",
        },
    }


def format_diary_card_html(compiled: DiaryCompileResponse) -> tuple[str, dict[str, Any]]:
    """Render Telegram HTML summary card with Blender & Export inline buttons."""
    esc_summary = html.escape(compiled.summary_rtl_he[:3400])
    safe_id = re.sub(r"[^a-zA-Z0-9_-]+", "_", compiled.trip_id).strip("_")[:48] or "trip"
    text = (
        f"{esc_summary}\n\n"
        f"<i>סה\"כ {compiled.entry_count} רגעים · {len(compiled.blender_stops)} תחנות מוכנות לסרטון 3D.</i>"
    )
    keyboard = {
        "inline_keyboard": [[
            {"text": "🎬 סרטון Blender 3D", "callback_data": f"dy_blender:{safe_id}"[:64]},
            {"text": "📄 ייצוא אלבום HTML", "callback_data": f"dy_export:{safe_id}"[:64]},
        ]]
    }
    return text, keyboard
