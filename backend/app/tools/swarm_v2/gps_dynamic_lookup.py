"""Dynamic global POI discovery for Agent #42 (zero-retention, zero DB/logging)."""
import html
import os
import re
from typing import Any, Awaitable, Callable, Optional
from urllib.parse import quote, urlparse

import httpx

from .schemas import GuidePoiMatch

ALLOWED_HOSTS = frozenset({"he.wikipedia.org", "en.wikipedia.org", "nominatim.openstreetmap.org"})
USER_AGENT = "WanderlustVoyageAI/2.0 (Telegram GPS Audio Guide; zero-retention)"
LOOKUP_TIMEOUT_S, GEMINI_TIMEOUT_S, DYNAMIC_RADIUS_M, MAX_SCRIPT_WORDS = 3.0, 4.0, 1000.0, 80
SOURCE_LABELS_HE = {"wikipedia_he": "ויקיפדיה עברית", "wikipedia_en": "ויקיפדיה אנגלית", "nominatim": "OpenStreetMap"}
_PAREN_RE, _WS_RE = re.compile(r"\([^)]*\)"), re.compile(r"\s+")
_CITY_IN_RE, _SLUG_RE = re.compile(r"\bin\s+([A-Z][\w\s'-]{1,35}?)(?:[,.]|$)"), re.compile(r"[^a-z0-9]+")


def is_null_island(lat: float, lon: float) -> bool:
    """Return True for uninhabited Null Island sentinel coordinates."""
    return abs(float(lat)) < 0.01 and abs(float(lon)) < 0.01


def _slug(value: str) -> str:
    return _SLUG_RE.sub("_", value.lower()).strip("_")[:32] or "spot"


def _clean_text(text: str) -> str:
    return _WS_RE.sub(" ", _PAREN_RE.sub("", text or "")).strip()


def _clamp_words(text: str, max_words: int = MAX_SCRIPT_WORDS) -> str:
    words = text.split()
    return " ".join(words[:max_words])


def _infer_city(desc: str) -> str:
    m = _CITY_IN_RE.search(desc or "")
    if m:
        return m.group(1).strip()
    short = _clean_text(desc)
    return short[:36] if short and len(short) <= 36 and "," not in short else ""


async def _with_client(client: Optional[httpx.AsyncClient], fn: Callable[[httpx.AsyncClient], Awaitable[Any]]) -> Any:
    try:
        if client is not None:
            return await fn(client)
        async with httpx.AsyncClient(timeout=LOOKUP_TIMEOUT_S, headers={"User-Agent": USER_AGENT}) as local:
            return await fn(local)
    except Exception:
        return None


async def _safe_get_json(
    client: httpx.AsyncClient, url: str,
    params: Optional[dict[str, Any]] = None, headers: Optional[dict[str, str]] = None,
) -> Optional[dict[str, Any]]:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        return None
    req_headers = {"User-Agent": USER_AGENT, **(headers or {})}
    try:
        resp = await client.get(url, params=params, headers=req_headers, timeout=LOOKUP_TIMEOUT_S)
        data = resp.json() if resp.status_code == 200 else None
        return data if isinstance(data, dict) else None
    except Exception:
        return None


async def fetch_wikipedia_poi(
    lat: float, lon: float, lang: str,
    radius_m: float = DYNAMIC_RADIUS_M, client: Optional[httpx.AsyncClient] = None,
) -> Optional[dict[str, Any]]:
    """Query Wikipedia GeoSearch + REST summary for the closest landmark."""
    if lang not in ("he", "en"):
        return None
    params = {
        "action": "query", "list": "geosearch", "gscoord": f"{lat}|{lon}",
        "gsradius": int(min(DYNAMIC_RADIUS_M, max(100.0, float(radius_m)))), "gslimit": 3, "format": "json",
    }

    async def _run(c: httpx.AsyncClient) -> Optional[dict[str, Any]]:
        geo = await _safe_get_json(c, f"https://{lang}.wikipedia.org/w/api.php", params=params)
        hits = [h for h in (((geo or {}).get("query") or {}).get("geosearch") or []) if isinstance(h, dict) and h.get("title")]
        if not hits:
            return None
        best = min(hits, key=lambda h: float(h.get("dist", 99999.0)))
        title = str(best["title"]).strip()
        dist = round(min(DYNAMIC_RADIUS_M, max(0.0, float(best.get("dist", 0.0)))), 1)
        summary = await _safe_get_json(c, f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{quote(title, safe='')}") or {}
        name = str(summary.get("title") or title).strip()
        pageid = best.get("pageid") or summary.get("pageid") or _slug(name)
        return {
            "poi_id": f"dyn_wiki_{lang}_{pageid}", "name": name,
            "city": _infer_city(str(summary.get("description") or "")), "distance_m": dist,
            "extract": str(summary.get("extract") or "").strip(), "source": f"wikipedia_{lang}",
        }

    return await _with_client(client, _run)


async def fetch_nominatim_poi(lat: float, lon: float, client: Optional[httpx.AsyncClient] = None) -> Optional[dict[str, Any]]:
    """Reverse geocode via OpenStreetMap Nominatim for neighborhood/street fallback."""
    params = {"lat": lat, "lon": lon, "format": "jsonv2", "zoom": 16, "addressdetails": 1, "accept-language": "he,en"}

    async def _run(c: httpx.AsyncClient) -> Optional[dict[str, Any]]:
        data = await _safe_get_json(c, "https://nominatim.openstreetmap.org/reverse", params=params)
        if not data or "error" in data:
            return None
        addr = data.get("address") if isinstance(data.get("address"), dict) else {}
        name = next((str(v).strip() for v in (
            data.get("name"), addr.get("attraction"), addr.get("tourism"),
            addr.get("park"), addr.get("suburb"), addr.get("neighbourhood"), addr.get("road"),
        ) if v and str(v).strip()), "")
        if not name:
            return None
        city = next((str(v).strip() for v in (
            addr.get("city"), addr.get("town"), addr.get("village"),
            addr.get("municipality"), addr.get("state"), addr.get("country"),
        ) if v and str(v).strip()), "")
        osm_type, osm_id = _slug(str(data.get("osm_type") or "node")), data.get("osm_id") or _slug(name)
        return {
            "poi_id": f"dyn_osm_{osm_type}_{osm_id}", "name": name, "city": city, "distance_m": 100.0,
            "extract": str(data.get("display_name") or "").strip(), "source": "nominatim",
        }

    return await _with_client(client, _run)


async def discover_dynamic_poi_async(
    lat: float, lon: float, radius_m: float = DYNAMIC_RADIUS_M, client: Optional[httpx.AsyncClient] = None,
) -> Optional[dict[str, Any]]:
    """Run strict dynamic cascade: wikipedia_he -> wikipedia_en -> nominatim."""
    if is_null_island(lat, lon):
        return None

    async def _cascade(c: httpx.AsyncClient) -> Optional[dict[str, Any]]:
        for lang in ("he", "en"):
            hit = await fetch_wikipedia_poi(lat, lon, lang, radius_m=radius_m, client=c)
            if hit:
                return hit
        return await fetch_nominatim_poi(lat, lon, client=c)

    return await _with_client(client, _cascade)


async def _try_gemini_narration(name: str, city: str, extract: str, source: str, distance_m: float) -> Optional[tuple[str, str]]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or os.getenv("PYTEST_CURRENT_TEST"):
        return None
    model = os.getenv("GEMINI_GUIDE_MODEL", "gemini-2.0-flash").strip() or "gemini-2.0-flash"
    prompt = (
        "כתוב בעברית מדריך אודיו קצר וחם לתייר ב-2 שורות בלבד:\n"
        "שורה 1: תסריט דיבור טבעי של 45-70 מילים (ללא כותרות או Markdown).\n"
        "שורה 2: טיפ מקומי קצר ומעשי לצילום או קפה.\n"
        f"מקום: {name} | עיר: {city or 'לא צוינה'} | מקור: {source} | מרחק: {distance_m:.0f} מ'\n"
        f"רקע: {_clean_text(extract)[:600]}"
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    try:
        async with httpx.AsyncClient(timeout=GEMINI_TIMEOUT_S) as c:
            resp = await c.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, headers={"x-goog-api-key": api_key})
        if resp.status_code != 200:
            return None
        parts = (((resp.json().get("candidates") or [{}])[0].get("content") or {}).get("parts") or [{}])
        lines = [ln.strip(" -•*") for ln in str(parts[0].get("text") or "").splitlines() if ln.strip()]
        return (_clamp_words(lines[0]), _clamp_words(lines[1].removeprefix("טיפ:").strip(), 30)) if len(lines) >= 2 else None
    except Exception:
        return None


async def build_hebrew_narration(
    name: str, city: str, extract: str, source: str, distance_m: float, enable_llm: bool = True,
) -> tuple[str, str]:
    """Generate Hebrew spoken tour script (<= 80 words) and practical local tip."""
    if enable_llm and (llm_out := await _try_gemini_narration(name, city, extract, source, distance_m)):
        return llm_out
    loc, cleaned = (f" ב{city}" if city else ""), _clean_text(extract)
    if source == "wikipedia_he" and cleaned:
        return _clamp_words(cleaned), f"המקום נמצא כ-{distance_m:.0f} מטר מכם — עצרו לצילום קצר וקפה מקומי בסביבה."
    if source == "wikipedia_en":
        script = f"אתם נמצאים סמוך אל {name}{loc}, במרחק של כ-{distance_m:.0f} מטר בלבד. זוהי נקודת עניין מקומית בולטת שכדאי לעצור בה לרגע, להתרשם מהמראה ומהאווירה, ולהמשיך לטייל ברחובות הסמוכים."
        return _clamp_words(script), "חפשו זווית צילום באור רך ובדקו את בתי הקפה שברחובות הצמודים."
    script = f"אתם מסתובבים כעת באזור {name}{loc}, במרחק קצר של כ-{distance_m:.0f} מטר מנקודת הציון. שווה להאט את הקצב, לספוג את האווירה המקומית של השכונה ולגלות פינות חמד בסביבה."
    return _clamp_words(script), "שימו לב לפינות צילום מקומיות ומאפייה או קפה שכונתי בקרבת הרחוב."


def format_guide_caption(poi: GuidePoiMatch) -> str:
    """Format HTML-escaped Telegram caption for curated or dynamically discovered POIs."""
    name, city, tip = html.escape(poi.name), html.escape(poi.city), html.escape(poi.tip)
    loc_part = f" — {city}" if city else ""
    if poi.source == "curated":
        footer = "🔒 <i>המיקום מעובד בזיכרון בלבד ואינו נשמר.</i>"
    else:
        footer = f"🌍 <i>זוהה בזמן אמת ({html.escape(SOURCE_LABELS_HE.get(poi.source, 'מקור חי'))}) · המיקום מעובד בזיכרון בלבד ואינו נשמר.</i>"
    return f"🎧 <b>{name}</b>{loc_part} (~{poi.distance_m:.0f} מ')\n☕📸 <b>טיפ מקומי:</b> {tip}\n{footer}"
