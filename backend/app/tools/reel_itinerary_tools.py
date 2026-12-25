"""
Reel-to-Itinerary POI extractor (TikTok / Instagram Reels / YouTube Shorts).
Lightweight HTTP oEmbed + optional google-genai + OSM Nominatim (5s timeout)
with deterministic offline fallback mocks (no yt-dlp / ffmpeg on Render).
"""
import json
import logging
import os
import re
from typing import Any, AsyncIterator, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import httpx

from app.core.config import settings
from app.tools.route_optimizer_tools import build_optimized_day

logger = logging.getLogger("reel_itinerary_tools")

REEL_URL_PATTERN = re.compile(
    r"https?://(?:www\.|m\.|vm\.|vt\.)?(?:tiktok\.com/[^\s]+|instagram\.com/(?:reel|reels|p)/[^\s]+|"
    r"youtube\.com/shorts/[^\s]+|youtu\.be/[^\s]+)",
    re.IGNORECASE,
)

CITY_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "Rome": ("rome", "roma", "colosseum", "trastevere", "trevi", "vatican", "רומא", "איטליה"),
    "Paris": ("paris", "eiffel", "louvre", "montmartre", "seine", "פריז", "צרפת"),
    "Tokyo": ("tokyo", "shibuya", "shinjuku", "asakusa", "ramen", "טוקיו", "יפן"),
    "London": ("london", "soho", "borough", "camden", "thames", "לונדון", "בריטניה"),
    "Barcelona": ("barcelona", "gaudi", "sagrada", "ramblas", "ברצלונה", "ספרד"),
    "Athens": ("athens", "acropolis", "plaka", "psirri", "אתונה", "יוון"),
    "Tel Aviv": ("tel aviv", "tel-aviv", "jaffa", "carmel", "neve tzedek", "תל אביב", "יפו"),
}


def _poi(pid: str, name: str, name_he: str, cat: str, lat: float, lng: float, dur: int, usd: float, notes: str) -> Dict[str, Any]:
    return {"id": pid, "name": name, "name_he": name_he, "category": cat, "lat": lat, "lng": lng, "duration_minutes": dur, "estimated_cost_usd": usd, "notes": notes}


FALLBACK_CITY_POIS: Dict[str, List[Dict[str, Any]]] = {
    "Rome": [_poi("rm_1", "Colosseum", "הקולוסיאום", "sight", 41.8902, 12.4922, 90, 22, "Morning entry"), _poi("rm_2", "Castel Sant'Angelo Viewpoint", "תצפית קסטל סנט'אנג'לו", "viewpoint", 41.9031, 12.4663, 45, 0, "Tiber panorama"), _poi("rm_3", "Trevi Fountain", "מזרקת טרווי", "sight", 41.9009, 12.4833, 30, 0, "Coin toss stop"), _poi("rm_4", "Da Enzo al 29", "טרטוריה דה אנצו בטרסטוורה", "restaurant", 41.8884, 12.4765, 75, 35, "Roman pasta"), _poi("rm_5", "Pantheon", "הפנתאון", "sight", 41.8986, 12.4769, 45, 6, "Historic dome")],
    "Paris": [_poi("pa_1", "Eiffel Tower Trocadero", "תצפית טרוקדרו ואייפל", "viewpoint", 48.8626, 2.2879, 60, 0, "Panoramic angle"), _poi("pa_2", "Sacré-Cœur Basilica", "הלב הקדוש במונמארטר", "viewpoint", 48.8867, 2.3431, 60, 0, "Hilltop view"), _poi("pa_3", "Café de Flore", "קפה דה פלור", "cafe", 48.8540, 2.3326, 45, 18, "Saint-Germain coffee"), _poi("pa_4", "Louvre Pyramid", "פירמידת הלובר", "sight", 48.8606, 2.3376, 90, 24, "Highlight loop"), _poi("pa_5", "L'As du Fallafel", "לאס דו פלאפל במארה", "restaurant", 48.8574, 2.3591, 50, 14, "Le Marais bite")],
    "Tokyo": [_poi("tk_1", "Senso-ji Temple", "מקדש סנסו-ג'י באסקוסה", "sight", 35.7148, 139.7967, 75, 0, "Old Tokyo gate"), _poi("tk_2", "Shibuya Sky", "תצפית שיבויה סקיי", "viewpoint", 35.6585, 139.7022, 60, 18, "Sunset slot"), _poi("tk_3", "Ichiran Ramen Shibuya", "איצ'יראן ראמן שיבויה", "restaurant", 35.6615, 139.7005, 45, 12, "Ramen booth"), _poi("tk_4", "Meiji Jingu Shrine", "מקדש מייג'י בהרג'וקו", "sight", 35.6764, 139.6993, 60, 0, "Shrine walk")],
    "London": [_poi("ld_1", "Borough Market", "בורו מרקט", "restaurant", 51.5055, -0.0910, 75, 20, "Street food"), _poi("ld_2", "Sky Garden", "סקיי גארדן", "viewpoint", 51.5114, -0.0836, 60, 0, "Free rooftop"), _poi("ld_3", "Covent Garden Piazza", "קובנט גארדן", "shopping", 51.5117, -0.1240, 60, 0, "Boutiques"), _poi("ld_4", "Big Ben & Westminster", "ביג בן ווסטמינסטר", "sight", 51.5007, -0.1246, 45, 0, "Riverside walk")],
    "Barcelona": [_poi("bc_1", "Sagrada Família", "סגרדה פמיליה", "sight", 41.4036, 2.1744, 90, 28, "Gaudi facade"), _poi("bc_2", "El Nacional Tapas", "אל נסיונל טאפאס", "restaurant", 41.3905, 2.1684, 70, 32, "Food hall"), _poi("bc_3", "Gothic Quarter", "הרובע הגותי", "sight", 41.3833, 2.1763, 60, 0, "Medieval alleys"), _poi("bc_4", "Bunkers del Carmel", "בונקרס דל כרמל", "viewpoint", 41.4192, 2.1617, 60, 0, "Sunset view")],
    "Athens": [_poi("at_1", "Acropolis of Athens", "האקרופוליס של אתונה", "sight", 37.9715, 23.7257, 90, 22, "Early entry"), _poi("at_2", "Plaka Old Streets", "סמטאות רובע פלאקה", "sight", 37.9725, 23.7297, 60, 0, "Cafes & lanes"), _poi("at_3", "Little Kook Cafe", "קפה ליטל קוק", "cafe", 37.9781, 23.7235, 45, 14, "Desserts"), _poi("at_4", "Karamanlidika Tavern", "טברנת קרמנלידיקה", "restaurant", 37.9802, 23.7258, 75, 25, "Greek meze")],
    "Tel Aviv": [_poi("tl_1", "Carmel Market", "שוק הכרמל", "restaurant", 32.0672, 34.7694, 75, 18, "Street bites"), _poi("tl_2", "Neve Tzedek", "שכונת נווה צדק", "shopping", 32.0604, 34.7647, 60, 0, "Boutiques"), _poi("tl_3", "Old Jaffa Viewpoint", "תצפית נמל יפו", "viewpoint", 32.0528, 34.7501, 60, 0, "Sunset view"), _poi("tl_4", "Rothschild Boulevard", "שדרות רוטשילד", "sight", 32.0636, 34.7731, 45, 0, "Bauhaus stroll")],
}


def detect_social_platform(url: str) -> str:
    """Classify a URL into tiktok, instagram_reel, youtube_short, or unknown."""
    parsed = urlparse((url or "").strip().lower())
    host = re.sub(r"^(?:www|m|vm|vt)\.", "", parsed.netloc)
    if host == "tiktok.com" or host.endswith(".tiktok.com"):
        return "tiktok"
    if host == "instagram.com" and any(seg in parsed.path for seg in ("/reel/", "/reels/", "/p/")):
        return "instagram_reel"
    if host == "youtu.be" or (host == "youtube.com" and "/shorts/" in parsed.path):
        return "youtube_short"
    return "unknown"


def extract_reel_urls(text: str) -> List[str]:
    """Extract supported TikTok, Instagram Reel, and YouTube Short URLs from free text."""
    return REEL_URL_PATTERN.findall(text or "")


def _detect_city(text: str) -> str:
    lowered = (text or "").lower()
    return next((city for city, keys in CITY_KEYWORDS.items() if any(k in lowered for k in keys)), "Rome")


async def _fetch_oembed_title(url: str, platform: str) -> str:
    if os.getenv("PYTEST_CURRENT_TEST") and not os.getenv("ALLOW_PYTEST_REEL_NETWORK"):
        return ""
    ep = {"tiktok": f"https://www.tiktok.com/oembed?url={url}", "youtube_short": f"https://www.youtube.com/oembed?format=json&url={url}"}.get(platform)
    if not ep:
        return ""
    try:
        async with httpx.AsyncClient(timeout=5.0, follow_redirects=True) as client:
            resp = await client.get(ep, headers={"User-Agent": "WanderlustVoyageAI/1.0"})
            return str(resp.json().get("title") or "").strip() if resp.status_code == 200 else ""
    except Exception as exc:
        logger.info("oEmbed fetch skipped (%s): %s", platform, exc)
        return ""


async def _extract_pois_with_gemini(text: str) -> Optional[List[Dict[str, Any]]]:
    if os.getenv("PYTEST_CURRENT_TEST") and not os.getenv("ALLOW_PYTEST_GEMINI_REEL"):
        return None
    api_key = (settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY", "")).strip()
    if not api_key or len(text.strip()) < 10:
        return None
    try:
        from google import genai
        prompt = ("Extract up to 6 travel POIs as ONLY a JSON array (keys: name, name_he, city, category, "
                  f"duration_minutes, estimated_cost_usd, notes).\nText: {text[:2000]}")
        resp = genai.Client(api_key=api_key).models.generate_content(model=settings.GEMINI_MODEL, contents=prompt)
        data = json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", (resp.text or "").strip(), flags=re.I | re.S))
        return data if isinstance(data, list) and data else None
    except Exception as exc:
        logger.warning("Gemini Reel POI extraction fallback triggered: %s", exc)
        return None


async def geocode_place(name: str, city: str) -> Optional[Tuple[float, float]]:
    """Geocode a place via OSM Nominatim with a strict 5-second timeout."""
    if os.getenv("PYTEST_CURRENT_TEST") and not os.getenv("ALLOW_PYTEST_NOMINATIM"):
        return None
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": f"{name}, {city}", "format": "json", "limit": 1},
                headers={"User-Agent": "WanderlustVoyageAI/1.0"},
            )
            if resp.status_code == 200 and resp.json():
                return float(resp.json()[0]["lat"]), float(resp.json()[0]["lon"])
    except Exception as exc:
        logger.info("Nominatim timeout/fallback for %s (%s): %s", name, city, exc)
    return None


def _deduplicate_pois(pois: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen, unique = set(), []
    for item in pois:
        key = (str(item.get("name") or "").strip().lower(), str(item.get("city") or "").strip().lower())
        if key[0] and key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


async def extract_itinerary_events(payload: Dict[str, Any]) -> AsyncIterator[Tuple[str, Dict[str, Any]]]:
    """Run extraction pipeline yielding SSE stage events followed by final result."""
    url, currency, locale = str(payload.get("url") or "").strip(), str(payload.get("currency") or "ILS"), str(payload.get("locale") or "he")
    platform = detect_social_platform(url)
    start_coords = (float(payload["hotel_lat"]), float(payload["hotel_lng"])) if payload.get("hotel_lat") is not None and payload.get("hotel_lng") is not None else None
    yield ("stage", {"stage": "[STAGE: REEL_EXTRACT]", "title": "מפענח סרטון ומחלץ אתרים", "message": f"Parsing {platform} URL metadata"})
    oembed_title = await _fetch_oembed_title(url, platform)
    combined = " ".join(filter(None, [url, oembed_title, str(payload.get("caption_hint") or ""), str(payload.get("transcript_hint") or "")]))
    detected_city, fallback_used, fallback_reason, warnings = _detect_city(combined), False, None, []
    raw_pois = await _extract_pois_with_gemini(combined)
    if not raw_pois:
        fallback_used, fallback_reason = True, "curated_city_fallback"
        raw_pois = [{**p, "city": detected_city} for p in FALLBACK_CITY_POIS.get(detected_city, FALLBACK_CITY_POIS["Rome"])]
    raw_pois = _deduplicate_pois(raw_pois)

    yield ("stage", {"stage": "[STAGE: GEOCODE_PLACES]", "title": "מאמת קואורדינטות במפה", "message": f"Geocoding {len(raw_pois)} stops (5s timeout)"})
    geocoded: List[Dict[str, Any]] = []
    for idx, poi in enumerate(raw_pois, start=1):
        city = str(poi.get("city") or detected_city)
        if poi.get("lat") is not None and poi.get("lng") is not None:
            lat, lng = float(poi["lat"]), float(poi["lng"])
        else:
            coords = await geocode_place(str(poi.get("name") or ""), city)
            if coords:
                lat, lng = coords
            else:
                fallback_used, fallback_reason = True, fallback_reason or "nominatim_timeout_fallback"
                ref = FALLBACK_CITY_POIS.get(city, FALLBACK_CITY_POIS["Rome"])
                lat, lng = ref[idx % len(ref)]["lat"], ref[idx % len(ref)]["lng"]
                warnings.append(f"Approximate coordinates used for {poi.get('name')}")
        geocoded.append({**poi, "id": str(poi.get("id") or f"stop_{idx}"), "city": city, "lat": lat, "lng": lng})

    yield ("stage", {"stage": "[STAGE: ROUTE_OPTIMIZE]", "title": "מייעל מסלול הליכה (2-Opt)", "message": "Eliminating zigzagging & assigning meal slots"})
    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for stop in geocoded:
        grouped.setdefault(stop["city"], []).append(stop)
    days = [build_optimized_day(city, stops, payload.get("trip_date"), payload.get("hotel_address"), start_coords, currency) for city, stops in grouped.items()]
    yield ("result", {
        "source_url": url, "platform": platform, "detected_city": detected_city,
        "title": oembed_title or (f"מסלול הליכה חכם ב{detected_city}" if locale == "he" else f"Optimized Walking Route in {detected_city}"),
        "currency": currency, "locale": locale, "cities": {d["city"]: d["stops"] for d in days}, "days": days,
        "total_stops": sum(len(d["stops"]) for d in days), "total_distance_km": round(sum(d["total_distance_km"] for d in days), 2),
        "fallback_used": fallback_used, "fallback_reason": fallback_reason, "warnings": warnings,
    })


async def extract_itinerary_from_reel(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Convenience helper returning the final ReelExtractResponse dict directly."""
    final: Dict[str, Any] = {}
    async for event_name, data in extract_itinerary_events(payload):
        if event_name == "result":
            final = data
    return final
