"""Agent #40 data-driven scene planner (zero LLM Python/bpy code execution)."""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from typing import Any

from app.api.blender_tour_schemas import TourStop, TourVideoPlan, TourVideoRequest
from app.services.blender_profiles import get_profile_config
from app.services.osm_city_cache import make_city_slug

LANDMARK_CATALOG: dict[str, tuple[str, str, float, float]] = {
    "paris": ("Paris", "Eiffel Tower", 48.8584, 2.2945),
    "פריז": ("Paris", "Eiffel Tower", 48.8584, 2.2945),
    "eiffel": ("Paris", "Eiffel Tower", 48.8584, 2.2945),
    "rome": ("Rome", "Colosseum", 41.8902, 12.4922),
    "רומא": ("Rome", "Colosseum", 41.8902, 12.4922),
    "colosseum": ("Rome", "Colosseum", 41.8902, 12.4922),
    "athens": ("Athens", "Acropolis", 37.9715, 23.7257),
    "אתונה": ("Athens", "Acropolis", 37.9715, 23.7257),
    "acropolis": ("Athens", "Acropolis", 37.9715, 23.7257),
    "london": ("London", "Big Ben", 51.5007, -0.1246),
    "לונדון": ("London", "Big Ben", 51.5007, -0.1246),
    "tokyo": ("Tokyo", "Tokyo Tower", 35.6586, 139.7454),
    "טוקיו": ("Tokyo", "Tokyo Tower", 35.6586, 139.7454),
    "new york": ("New York", "Midtown Skyline", 40.7580, -73.9855),
    "ניו יורק": ("New York", "Midtown Skyline", 40.7580, -73.9855),
    "barcelona": ("Barcelona", "Sagrada Familia", 41.4036, 2.1744),
    "ברצלונה": ("Barcelona", "Sagrada Familia", 41.4036, 2.1744),
    "amsterdam": ("Amsterdam", "Canal Ring", 52.3676, 4.9041),
    "אמסטרדם": ("Amsterdam", "Canal Ring", 52.3676, 4.9041),
    "prague": ("Prague", "Charles Bridge", 50.0865, 14.4114),
    "פראג": ("Prague", "Charles Bridge", 50.0865, 14.4114),
    "dubai": ("Dubai", "Burj Khalifa", 25.1972, 55.2744),
    "דובאי": ("Dubai", "Burj Khalifa", 25.1972, 55.2744),
    "tel aviv": ("Tel Aviv", "Azrieli Center", 32.0744, 34.7924),
    "תל אביב": ("Tel Aviv", "Azrieli Center", 32.0744, 34.7924),
    "jerusalem": ("Jerusalem", "Old City", 31.7767, 35.2345),
    "ירושלים": ("Jerusalem", "Old City", 31.7767, 35.2345),
    "lisbon": ("Lisbon", "Belem Tower", 38.6916, -9.2160),
    "vienna": ("Vienna", "Stephansdom", 48.2085, 16.3731),
    "budapest": ("Budapest", "Parliament", 47.5071, 19.0457),
    "berlin": ("Berlin", "Brandenburg Gate", 52.5163, 13.3777),
    "milan": ("Milan", "Duomo", 45.4642, 9.1900),
    "venice": ("Venice", "San Marco", 45.4342, 12.3385),
    "madrid": ("Madrid", "Plaza Mayor", 40.4155, -3.7074),
    "bangkok": ("Bangkok", "Grand Palace", 13.7500, 100.4913),
    "singapore": ("Singapore", "Marina Bay", 1.2834, 103.8607),
    "istanbul": ("Istanbul", "Hagia Sophia", 41.0086, 28.9802),
    "kyoto": ("Kyoto", "Fushimi Inari", 34.9671, 135.7727),
    "sydney": ("Sydney", "Opera House", -33.8568, 151.2153),
}

_VALID_LIGHTING = {"golden_hour", "daylight", "sunset", "night"}


def sanitize_3d_label(text: str, max_len: int = 36) -> str:
    """Strip quotes, control chars, and unsafe symbols from 3D callout labels."""
    collapsed = " ".join(str(text or "").split())
    cleaned = re.sub(r"[^\w\s\-\.,&]", "", collapsed, flags=re.UNICODE).strip()
    return cleaned[:max_len] or "Destination"


def resolve_stop_coords(stop_str: str) -> tuple[str, str, float, float]:
    """Resolve a city/landmark string into (city, landmark, lat, lon)."""
    raw = str(stop_str or "").strip()
    parts = [p.strip() for p in re.split(r"\s*[-–—,:]\s*", raw, maxsplit=1) if p.strip()]
    city_part = parts[0] if parts else "Destination"
    landmark_part = parts[1] if len(parts) > 1 else ""
    lowered = raw.lower()
    for key, (cat_city, cat_landmark, lat, lon) in LANDMARK_CATALOG.items():
        if key in lowered:
            return cat_city, (sanitize_3d_label(landmark_part) if landmark_part else cat_landmark), lat, lon
    digest = hashlib.sha256(lowered.encode("utf-8")).digest()
    lat = round(30.0 + (digest[0] / 255.0) * 24.0, 4)
    lon = round(-8.0 + (digest[1] / 255.0) * 42.0, 4)
    return sanitize_3d_label(city_part), (sanitize_3d_label(landmark_part) if landmark_part else ""), lat, lon


def _normalize_stop(raw: str | dict[str, Any], default_lighting: str) -> TourStop:
    if isinstance(raw, str):
        city, landmark, lat, lon = resolve_stop_coords(raw)
        label_en = sanitize_3d_label(f"{city} - {landmark}" if landmark else city, 60)
        return TourStop(
            city=city, landmark=landmark, slug=make_city_slug(city, landmark),
            lat=lat, lon=lon, label_en=label_en, lighting=default_lighting,
        )
    city_raw = str(raw.get("city") or raw.get("name") or "").strip()
    landmark_raw = str(raw.get("landmark") or "").strip()
    if raw.get("lat") is not None and raw.get("lon") is not None:
        city = sanitize_3d_label(city_raw or "City")
        landmark = sanitize_3d_label(landmark_raw, 40) if landmark_raw else ""
        lat, lon = float(raw["lat"]), float(raw["lon"])
    else:
        query = f"{city_raw} - {landmark_raw}" if landmark_raw else city_raw
        city, landmark, lat, lon = resolve_stop_coords(query)
    label_en = sanitize_3d_label(raw.get("label_en") or (f"{city} - {landmark}" if landmark else city), 60)
    label_he = sanitize_3d_label(raw["label_he"], 60) if raw.get("label_he") else None
    return TourStop(
        city=city, landmark=landmark, slug=make_city_slug(city, landmark),
        lat=lat, lon=lon, duration_sec=float(raw.get("duration_sec", 5.0)),
        label_en=label_en, label_he=label_he, lighting=str(raw.get("lighting") or default_lighting),
    )


def compute_plan_hash(payload: dict[str, Any]) -> str:
    """Compute canonical SHA-256 hash for TourVideoPlan cache deduplication."""
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_tour_video_plan(
    stops: list[str | dict[str, Any]],
    profile: str = "preview",
    title: str | None = None,
    trip_id: str | None = None,
    lighting: str = "golden_hour",
) -> TourVideoPlan:
    """Build a strict Pydantic v2 TourVideoPlan JSON (zero executable code)."""
    if not stops:
        raise ValueError("At least one city stop is required.")
    profile_cfg = get_profile_config(profile)
    safe_lighting = lighting if lighting in _VALID_LIGHTING else "golden_hour"
    parsed_stops = [_normalize_stop(s, safe_lighting) for s in stops[:12]]
    fps = int(profile_cfg["fps"])
    duration_sec = max(4, min(180, round(sum(s.duration_sec for s in parsed_stops))))
    total_frames = max(48, fps * duration_sec)
    safe_title = sanitize_3d_label(title or f"{parsed_stops[0].city} 3D City Tour", 80)
    hash_payload = {
        "profile": profile, "width": profile_cfg["width"], "height": profile_cfg["height"],
        "fps": fps, "lighting": safe_lighting, "duration_sec": duration_sec,
        "stops": [s.model_dump() for s in parsed_stops],
    }
    return TourVideoPlan(
        plan_id=f"plan_{uuid.uuid4().hex[:10]}", trip_id=trip_id, title=safe_title,
        profile=profile, fps=fps, width=int(profile_cfg["width"]),  # type: ignore[arg-type]
        height=int(profile_cfg["height"]), stops=parsed_stops, total_frames=total_frames,
        plan_hash=compute_plan_hash(hash_payload), lighting=safe_lighting,
        duration_sec=duration_sec, profile_config=profile_cfg,
    )


async def generate_blender_city_tour_video(
    stops: list[str | dict[str, Any]],
    profile: str = "preview",
    title: str | None = None,
    trip_id: str | None = None,
    lighting: str = "golden_hour",
) -> dict[str, Any]:
    """MCP/Orchestrator entry point submitting a validated 3D city tour render job."""
    from app.services.blender_tour_service import (
        WorkerOfflineError,
        submit_tour_video_job,
    )

    req = TourVideoRequest(
        trip_id=trip_id, stops=stops, title=title,
        profile=profile, lighting=lighting,  # type: ignore[arg-type]
    )
    try:
        return (await submit_tour_video_job(req)).model_dump()
    except WorkerOfflineError:
        return {"available": False, "status": "offline", "reason": "worker_offline", "profile": profile}
