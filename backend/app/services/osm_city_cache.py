"""Overpass API city geometry cache with deterministic procedural fallback."""

from __future__ import annotations

import hashlib
import json
import logging
import math
import random
import re
from pathlib import Path
from typing import Any

import httpx

logger = logging.getLogger("osm_city_cache")

CITY_CACHE_DIR = Path(__file__).resolve().parents[2] / "data" / "city_cache"
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
MIN_RADIUS_M = 400
MAX_RADIUS_M = 600
DEFAULT_RADIUS_M = 500
MAX_BUILDINGS_PER_STOP = 600
LOCAL_SCENE_SCALE = 0.08  # 500m radius -> ~40 Blender units
HTTP_TIMEOUT_SEC = 8.0


def clamp_radius(radius_m: int) -> int:
    """Restrict Overpass lookup radius strictly to 400m-600m."""
    return max(MIN_RADIUS_M, min(MAX_RADIUS_M, int(radius_m)))


def make_city_slug(city: str, landmark: str = "") -> str:
    """Create a filesystem-safe slug for a city/landmark stop."""
    raw = f"{city}_{landmark}" if landmark else city
    slug = re.sub(r"[^a-z0-9]+", "_", raw.lower()).strip("_")
    return slug[:40] or "city"


def _cache_file(slug: str, lat: float, lon: float) -> Path:
    return CITY_CACHE_DIR / f"{slug}_{lat:.3f}_{lon:.3f}.json"


def generate_procedural_skyline(
    slug: str, lat: float, lon: float, count: int = 84
) -> list[dict[str, Any]]:
    """Generate a deterministic low-poly skyline JSON when Overpass is unavailable."""
    seed_hex = hashlib.sha256(f"{slug}:{lat:.4f}:{lon:.4f}".encode()).hexdigest()
    rng = random.Random(int(seed_hex[:16], 16))
    buildings: list[dict[str, Any]] = []
    capped = max(12, min(count, MAX_BUILDINGS_PER_STOP))

    for i in range(capped):
        ring = i / max(1, capped - 1)
        dist = 7.5 + ring * 31.0 + rng.uniform(-1.5, 1.5)
        angle = i * 2.399963 + rng.uniform(-0.18, 0.18)
        cx = round(math.cos(angle) * dist, 2)
        cy = round(math.sin(angle) * dist, 2)
        base_h = (1.0 - ring * 0.55) * 26.0
        h = round(max(4.0, min(38.0, base_h + rng.uniform(-3.0, 9.0))), 2)
        buildings.append(
            {
                "x": cx,
                "y": cy,
                "w": round(rng.uniform(2.2, 4.8), 2),
                "d": round(rng.uniform(2.2, 4.8), 2),
                "height": h,
                "source": "procedural",
            }
        )
    return buildings


def _parse_height(tags: dict[str, Any]) -> float:
    raw_h = str(tags.get("height", "")).replace("m", "").strip()
    if raw_h:
        try:
            return max(3.0, min(42.0, float(raw_h.split()[0]) * 0.65))
        except ValueError:
            pass
    raw_levels = str(tags.get("building:levels", "")).strip()
    if raw_levels:
        try:
            return max(3.0, min(42.0, float(raw_levels) * 2.1))
        except ValueError:
            pass
    return 10.0


def _project_osm_elements(
    elements: list[dict[str, Any]], lat: float, lon: float
) -> list[dict[str, Any]]:
    """Project Overpass building ways into local Blender meter coordinates."""
    cos_lat = max(0.1, math.cos(math.radians(lat)))
    buildings: list[dict[str, Any]] = []

    for elem in elements:
        if len(buildings) >= MAX_BUILDINGS_PER_STOP:
            break
        geom = elem.get("geometry")
        if not isinstance(geom, list) or len(geom) < 3:
            continue
        pts: list[list[float]] = []
        for node in geom[:-1][:24]:
            dx = (float(node["lon"]) - lon) * 111320.0 * cos_lat * LOCAL_SCENE_SCALE
            dy = (float(node["lat"]) - lat) * 110540.0 * LOCAL_SCENE_SCALE
            if math.hypot(dx, dy) <= 44.0:
                pts.append([round(dx, 2), round(dy, 2)])
        if len(pts) >= 3:
            buildings.append(
                {
                    "footprint": pts,
                    "height": round(_parse_height(elem.get("tags") or {}), 2),
                    "source": "osm",
                }
            )
    return buildings


def _read_cache(path: Path) -> list[dict[str, Any]] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list) and data:
            return data[:MAX_BUILDINGS_PER_STOP]
    except (OSError, json.JSONDecodeError):
        return None
    return None


def _write_cache(path: Path, buildings: list[dict[str, Any]]) -> None:
    try:
        CITY_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(buildings, ensure_ascii=False), encoding="utf-8")
    except OSError as exc:
        logger.debug("Skipping city cache write for %s: %s", path.name, exc)


async def fetch_city_geometry(
    city: str,
    landmark: str,
    lat: float,
    lon: float,
    radius_m: int = DEFAULT_RADIUS_M,
    force_refresh: bool = False,
) -> list[dict[str, Any]]:
    """Fetch <=600 OSM building footprints (400m-600m) with cache and fallback."""
    slug = make_city_slug(city, landmark)
    cache_path = _cache_file(slug, lat, lon)
    if not force_refresh:
        cached = _read_cache(cache_path)
        if cached is not None:
            return cached

    radius = clamp_radius(radius_m)
    query = f'[out:json][timeout:6];way["building"](around:{radius},{lat:.5f},{lon:.5f});out geom {MAX_BUILDINGS_PER_STOP};'
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SEC) as client:
            resp = await client.post(OVERPASS_URL, data={"data": query})
        if resp.status_code == 200:
            elements = resp.json().get("elements") or []
            buildings = _project_osm_elements(elements, lat, lon)
            if buildings:
                _write_cache(cache_path, buildings)
                return buildings
        logger.warning("Overpass returned status=%s for %s; using procedural skyline", resp.status_code, slug)
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        logger.warning("Overpass lookup failed for %s (%s); using procedural skyline", slug, exc)

    fallback = generate_procedural_skyline(slug, lat, lon)
    _write_cache(cache_path, fallback)
    return fallback
