"""Overpass API multi-layer city geometry cache (buildings, roads, water, parks)."""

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
MAX_RADIUS_M = 1500
DEFAULT_RADIUS_M = 1100
MAX_BUILDINGS_PER_STOP = 600  # procedural fallback ceiling
MAX_OSM_BUILDINGS = 1800
MAX_OSM_LAYERS = 450
LOCAL_SCENE_SCALE = 0.08  # 1100m radius -> ~88 Blender units
HTTP_TIMEOUT_SEC = 14.0

ROAD_WIDTHS: dict[str, float] = {
    "motorway": 2.4,
    "trunk": 2.1,
    "primary": 1.8,
    "secondary": 1.4,
    "tertiary": 1.1,
}


def clamp_radius(radius_m: int) -> int:
    """Restrict Overpass lookup radius to 400m-1500m."""
    return max(MIN_RADIUS_M, min(MAX_RADIUS_M, int(radius_m)))


def make_city_slug(city: str, landmark: str = "") -> str:
    """Create a filesystem-safe slug for a city/landmark stop."""
    raw = f"{city}_{landmark}" if landmark else city
    slug = re.sub(r"[^a-z0-9]+", "_", raw.lower()).strip("_")
    return slug[:40] or "city"


def _cache_file(slug: str, lat: float, lon: float) -> Path:
    return CITY_CACHE_DIR / f"{slug}_{lat:.3f}_{lon:.3f}_v5.json"


def generate_procedural_skyline(
    slug: str, lat: float, lon: float, count: int = 220
) -> list[dict[str, Any]]:
    """Generate a deterministic urban-block skyline when Overpass is unavailable."""
    seed_hex = hashlib.sha256(f"{slug}:{lat:.4f}:{lon:.4f}".encode()).hexdigest()
    rng = random.Random(int(seed_hex[:16], 16))
    buildings: list[dict[str, Any]] = []
    capped = max(12, min(count, MAX_BUILDINGS_PER_STOP))

    # Realistic city-block grid with avenues instead of a small artificial ring
    grid_step = 11.5
    coords: list[tuple[float, float]] = []
    for gx in range(-8, 9):
        for gy in range(-8, 9):
            if gx % 4 == 0 or gy % 4 == 0:
                continue  # leave realistic boulevard / avenue corridors
            cx = gx * grid_step + rng.uniform(-1.8, 1.8)
            cy = gy * grid_step + rng.uniform(-1.8, 1.8)
            dist = math.hypot(cx, cy)
            if 13.5 <= dist <= 94.0:
                coords.append((cx, cy))
    rng.shuffle(coords)

    for cx, cy in coords[:capped]:
        dist = math.hypot(cx, cy)
        ring = min(1.0, dist / 95.0)
        base_h = (1.0 - ring * 0.62) * 34.0
        h = round(max(4.0, min(52.0, base_h + rng.uniform(-4.0, 12.0))), 2)
        buildings.append(
            {
                "x": round(cx, 2),
                "y": round(cy, 2),
                "w": round(rng.uniform(3.2, 6.8), 2),
                "d": round(rng.uniform(3.2, 6.8), 2),
                "height": h,
                "source": "procedural",
            }
        )
    return buildings


def _parse_height(tags: dict[str, Any]) -> float:
    raw_h = str(tags.get("height", "")).replace("m", "").strip()
    if raw_h:
        try:
            return max(3.0, min(58.0, float(raw_h.split()[0]) * 0.52))
        except ValueError:
            pass
    raw_levels = str(tags.get("building:levels", "")).strip()
    if raw_levels:
        try:
            return max(3.0, min(54.0, float(raw_levels) * 1.9))
        except ValueError:
            pass
    return 9.5


def _parse_roof_height(tags: dict[str, Any]) -> float:
    raw_rh = str(tags.get("roof:height", "")).replace("m", "").strip()
    if raw_rh:
        try:
            return max(0.8, min(6.0, float(raw_rh.split()[0]) * 0.52))
        except ValueError:
            pass
    return 0.0


def _project_pts(
    geom: list[dict[str, Any]],
    lat: float,
    lon: float,
    cos_lat: float,
    max_pts: int,
    max_dist: float,
    closed: bool = True,
) -> list[list[float]]:
    nodes = geom[:-1] if (closed and len(geom) > 3) else geom
    step = max(1, len(nodes) // max_pts) if len(nodes) > max_pts else 1
    pts: list[list[float]] = []
    for node in nodes[::step][:max_pts]:
        dx = (float(node["lon"]) - lon) * 111320.0 * cos_lat * LOCAL_SCENE_SCALE
        dy = (float(node["lat"]) - lat) * 110540.0 * LOCAL_SCENE_SCALE
        if math.hypot(dx, dy) <= max_dist:
            pts.append([round(dx, 2), round(dy, 2)])
    return pts


def _project_osm_elements(
    elements: list[dict[str, Any]], lat: float, lon: float, max_dist: float = 104.0
) -> list[dict[str, Any]]:
    """Project Overpass buildings, parts, roads, water & parks into local coords."""
    cos_lat = max(0.1, math.cos(math.radians(lat)))
    buildings: list[dict[str, Any]] = []
    layers: list[dict[str, Any]] = []

    for elem in elements:
        geom = elem.get("geometry")
        if not isinstance(geom, list) or len(geom) < 2:
            continue
        tags = elem.get("tags") or {}

        if "building" in tags or "building:part" in tags:
            if len(buildings) >= MAX_OSM_BUILDINGS or len(geom) < 3:
                continue
            pts = _project_pts(geom, lat, lon, cos_lat, max_pts=28, max_dist=max_dist, closed=True)
            if len(pts) < 3:
                continue
            cx = round(sum(p[0] for p in pts) / len(pts), 2)
            cy = round(sum(p[1] for p in pts) / len(pts), 2)
            item: dict[str, Any] = {
                "x": cx,
                "y": cy,
                "footprint": pts,
                "height": round(_parse_height(tags), 2),
                "source": "osm",
            }
            roof_shape = str(tags.get("roof:shape", "")).strip().lower()
            if roof_shape:
                item["roof_shape"] = roof_shape
            roof_h = _parse_roof_height(tags)
            if roof_h > 0:
                item["roof_height"] = round(roof_h, 2)
            buildings.append(item)
            continue

        if len(layers) >= MAX_OSM_LAYERS:
            continue

        hw = str(tags.get("highway", "")).strip().lower()
        if hw in ROAD_WIDTHS:
            pts = _project_pts(geom, lat, lon, cos_lat, max_pts=40, max_dist=max_dist + 8.0, closed=False)
            if len(pts) >= 2:
                layers.append({"layer": "road", "coords": pts, "width": ROAD_WIDTHS[hw], "source": "osm"})
        elif tags.get("natural") == "water" or tags.get("waterway") == "riverbank":
            pts = _project_pts(geom, lat, lon, cos_lat, max_pts=48, max_dist=max_dist + 10.0, closed=True)
            if len(pts) >= 3:
                layers.append({"layer": "water", "coords": pts, "source": "osm"})
        elif tags.get("leisure") == "park" or tags.get("landuse") in ("park", "forest", "grass"):
            pts = _project_pts(geom, lat, lon, cos_lat, max_pts=36, max_dist=max_dist + 4.0, closed=True)
            if len(pts) >= 3:
                layers.append({"layer": "park", "coords": pts, "source": "osm"})

    return buildings + layers


def _read_cache(path: Path) -> list[dict[str, Any]] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list) and data:
            return data[: MAX_OSM_BUILDINGS + MAX_OSM_LAYERS]
    except (OSError, json.JSONDecodeError):
        return None
    return None


def _write_cache(path: Path, items: list[dict[str, Any]]) -> None:
    try:
        CITY_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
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
    """Fetch expanded OSM buildings, roofs, roads, water & parks with fallback."""
    slug = make_city_slug(city, landmark)
    cache_path = _cache_file(slug, lat, lon)
    if not force_refresh:
        cached = _read_cache(cache_path)
        if cached is not None:
            return cached

    radius = clamp_radius(radius_m)
    query = (
        f"[out:json][timeout:12];("
        f'way["building"](around:{radius},{lat:.5f},{lon:.5f});'
        f'way["building:part"](around:{radius},{lat:.5f},{lon:.5f});'
        f'way["natural"="water"](around:{radius},{lat:.5f},{lon:.5f});'
        f'way["waterway"="riverbank"](around:{radius},{lat:.5f},{lon:.5f});'
        f'way["leisure"="park"](around:{radius},{lat:.5f},{lon:.5f});'
        f'way["highway"~"^(motorway|trunk|primary|secondary|tertiary)$"](around:{radius},{lat:.5f},{lon:.5f});'
        f");out geom {MAX_OSM_BUILDINGS + MAX_OSM_LAYERS};"
    )
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SEC) as client:
            resp = await client.post(OVERPASS_URL, data={"data": query})
        if resp.status_code == 200:
            elements = resp.json().get("elements") or []
            items = _project_osm_elements(elements, lat, lon)
            if items:
                _write_cache(cache_path, items)
                return items
        logger.warning("Overpass returned status=%s for %s; using procedural skyline", resp.status_code, slug)
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        logger.warning("Overpass lookup failed for %s (%s); using procedural skyline", slug, exc)

    fallback = generate_procedural_skyline(slug, lat, lon)
    _write_cache(cache_path, fallback)
    return fallback
