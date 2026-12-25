"""
Telegram Reel / TikTok / YouTube Shorts URL handler (`reel_media_handler.py`).
Detects short-form travel video URLs, invokes `extract_itinerary_from_reel`,
replies with an RTL HTML route summary, and attaches a Google My Maps `.kml` file.
"""
import html
from typing import Any, Dict

from app.tools.reel_itinerary_tools import extract_itinerary_from_reel, extract_reel_urls
from app.tools.route_optimizer_tools import generate_kml


def contains_reel_url(text: str) -> bool:
    """Return True when text contains at least one supported Reel/TikTok/Short URL."""
    return bool(text and extract_reel_urls(text))


async def handle_reel_url_update(client: Any, msg: Dict[str, Any]) -> Dict[str, Any]:
    """Extract POIs from a social video URL in a Telegram message and reply with route + KML."""
    chat_id = str((msg.get("chat") or {}).get("id") or "")
    text = str(msg.get("text") or msg.get("caption") or "")
    urls = extract_reel_urls(text)
    if not chat_id or not urls:
        return {"status": "ignored", "action": "reel_no_url", "chat_id": chat_id}

    if hasattr(client, "send_chat_action"):
        await client.send_chat_action(chat_id, "typing")

    result = await extract_itinerary_from_reel(
        {"url": urls[0], "caption_hint": text, "currency": "ILS", "locale": "he"}
    )
    days = result.get("days") or []
    stops = days[0].get("stops", []) if days else []
    city = str(result.get("detected_city") or "reel")
    date_fmt = days[0].get("date_formatted", "") if days else ""
    title = str(result.get("title") or "Reel Route")

    lines = [
        f"🎬 <b>{html.escape(title, quote=False)}</b>",
        f"📍 {html.escape(city, quote=False)}" + (f" ({date_fmt})" if date_fmt else ""),
        "",
    ]
    for stop in stops:
        name = html.escape(str(stop.get("name_he") or stop.get("name") or ""), quote=False)
        maps_url = html.escape(str(stop.get("google_maps_url") or ""), quote=True)
        time_range = f"{stop.get('start_time', '')}-{stop.get('end_time', '')}".strip("-")
        if maps_url:
            lines.append(f"{stop.get('order_index', '')}. <a href=\"{maps_url}\">{name}</a> ({time_range})")
        else:
            lines.append(f"{stop.get('order_index', '')}. {name} ({time_range})")

    await client.send_message(chat_id, "\n".join(lines)[:4096])

    kml_bytes = generate_kml(title, stops).encode("utf-8")
    if hasattr(client, "send_document"):
        slug = "".join(ch if ch.isalnum() else "-" for ch in city.lower()).strip("-") or "reel"
        await client.send_document(
            chat_id,
            filename=f"{slug}-route.kml",
            content=kml_bytes,
            caption="🗺️ Google My Maps KML",
        )

    return {
        "status": "ok",
        "action": "reel_itinerary",
        "chat_id": chat_id,
        "city": city,
        "stops_count": len(stops),
        "kml_bytes": len(kml_bytes),
    }
