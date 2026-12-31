"""Real-world AWS Terrarium DEM topography and OSM roads/water/parks layers."""

from __future__ import annotations

import math
import random
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Matrix, Vector
from photoreal_materials import CITY_PALETTES, make_pbr_mat, make_satellite_surface_material, make_water_material

DEM_CACHE_DIR = Path(__file__).resolve().parents[2] / "data" / "dem_cache"
TERRARIUM_URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
LOCAL_SCENE_SCALE = 0.08
COASTAL_KINDS = {"telaviv", "dubai", "santorini", "barcelona", "newyork", "tokyo", "athens"}

HeightFn = Callable[[float, float], float]


def _latlon_to_tile(lat: float, lon: float, zoom: int) -> tuple[int, int, float, float]:
    n = 2.0**zoom
    xf = (lon + 180.0) / 360.0 * n
    lat_r = math.radians(max(-85.0, min(85.0, lat)))
    yf = (1.0 - math.log(math.tan(lat_r) + 1.0 / math.cos(lat_r)) / math.pi) / 2.0 * n
    return int(xf), int(yf), xf - int(xf), yf - int(yf)


def fetch_dem_heightgrid(
    lat: float | None, lon: float | None, radius_m: float = 1250.0, zoom: int = 13
) -> HeightFn:
    """Fetch AWS Open Data Terrarium PNG tile and return bilinear height_fn(x, y)."""
    if lat is None or lon is None:
        return lambda _x, _y: 0.0
    tx, ty, fx, fy = _latlon_to_tile(lat, lon, zoom)
    DEM_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    tile_path = DEM_CACHE_DIR / f"dem_{zoom}_{tx}_{ty}.png"
    if not tile_path.is_file() or tile_path.stat().st_size < 1024:
        try:
            url = TERRARIUM_URL.format(z=zoom, x=tx, y=ty)
            req = urllib.request.Request(url, headers={"User-Agent": "WanderlustBlenderTour/2.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = resp.read()
            if len(data) > 1024:
                tile_path.write_bytes(data)
        except (OSError, ValueError):
            return lambda _x, _y: 0.0
    if not tile_path.is_file():
        return lambda _x, _y: 0.0
    try:
        img = bpy.data.images.load(str(tile_path), check_existing=True)
        w, h = img.size[0], img.size[1]
        if w < 16 or h < 16:
            return lambda _x, _y: 0.0
        px = list(img.pixels[:])
        bpy.data.images.remove(img)
    except (OSError, RuntimeError, ValueError):
        return lambda _x, _y: 0.0

    meters_per_tile = 40075016.686 * math.cos(math.radians(lat)) / (2.0**zoom)
    px_per_unit = (w / max(100.0, meters_per_tile)) / LOCAL_SCENE_SCALE
    cx_px, cy_px = fx * w, fy * h

    def _sample_m(u: float, v: float) -> float:
        ix = max(0, min(w - 1, int(u)))
        iy_top = max(0, min(h - 1, int(v)))
        iy_bl = (h - 1) - iy_top  # Blender image pixels start at bottom-left
        idx = (iy_bl * w + ix) * 4
        r, g, b = px[idx] * 255.0, px[idx + 1] * 255.0, px[idx + 2] * 255.0
        return (r * 256.0 + g + b / 256.0) - 32768.0

    center_m = _sample_m(cx_px, cy_px)
    max_units = radius_m * LOCAL_SCENE_SCALE

    def height_fn(x: float, y: float) -> float:
        if abs(x) > max_units * 1.4 or abs(y) > max_units * 1.4:
            return 0.0
        elev_m = _sample_m(cx_px + x * px_per_unit, cy_px - y * px_per_unit)
        dz = (elev_m - center_m) * LOCAL_SCENE_SCALE * 1.15
        return max(-14.0, min(28.0, dz))

    return height_fn


def build_real_terrain_mesh(
    city_name: str,
    kind: str,
    origin: tuple[float, float, float],
    radius_units: float,
    sat_image: bpy.types.Image | None,
    height_fn: HeightFn,
) -> None:
    """Build continuous DEM-sculpted urban terrain replacing the circular island."""
    ox, oy, oz = origin
    pal = CITY_PALETTES.get(kind, CITY_PALETTES["newyork"])
    span = radius_units * 2.5
    half = span * 0.5
    segs = 44

    bm = bmesh.new()
    verts: list[list[bmesh.types.BMVert]] = []
    for iy in range(segs + 1):
        row: list[bmesh.types.BMVert] = []
        ty = iy / segs
        y = -half + ty * span
        for ix in range(segs + 1):
            tx = ix / segs
            x = -half + tx * span
            # Smooth edge taper beyond city radius so terrain blends naturally into mist
            dist = math.hypot(x, y)
            edge_fade = max(0.0, min(1.0, (half - dist) / max(1.0, half * 0.25)))
            z = height_fn(x, y) * edge_fade - (1.0 - edge_fade) * 1.2
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)

    uv_layer = bm.loops.layers.uv.verify()
    for iy in range(segs):
        for ix in range(segs):
            f = bm.faces.new((verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]))
            for loop in f.loops:
                u = (loop.vert.co.x + half) / span
                v = (loop.vert.co.y + half) / span
                loop[uv_layer].uv = (max(0.0, min(1.0, u)), max(0.0, min(1.0, v)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"Terrain_{city_name}")
    bm.to_mesh(mesh)
    bm.free()

    ground_mat = make_satellite_surface_material(
        f"Ground_{city_name}", sat_image, value_scale=0.72, fallback_color=(0.15, 0.16, 0.17, 1.0)
    )
    terrain = bpy.data.objects.new(f"Terrain_{city_name}", mesh)
    terrain.location = origin
    terrain.data.materials.append(ground_mat)
    bpy.context.collection.objects.link(terrain)

    # Subtle horizon base plane (ocean for coastal cities, misty urban horizon for inland)
    if "HorizonPlane" not in bpy.data.objects:
        if kind in COASTAL_KINDS:
            h_mat = make_water_material("GlobalHorizonWater", pal["water"])
        else:
            h_mat = make_pbr_mat("GlobalHorizonLand", (0.12, 0.13, 0.14, 1.0), roughness=0.92, noise_scale=0.05)
        bpy.ops.mesh.primitive_plane_add(size=12000.0, location=(ox + 200.0, oy, oz - 1.35))
        plane = bpy.context.active_object
        plane.name = "HorizonPlane"
        plane.data.materials.append(h_mat)


def _link_bm(name: str, bm: bmesh.types.BMesh, origin: tuple[float, float, float], mat: bpy.types.Material) -> None:
    if len(bm.verts) == 0:
        bm.free()
        return
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = origin
    obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)


def build_real_osm_layers(
    city_name: str,
    kind: str,
    origin: tuple[float, float, float],
    layers: list[dict[str, Any]],
    height_fn: HeightFn,
    rng: random.Random,
) -> None:
    """Build real OSM rivers/water, roads with streetlamps & parks with trees."""
    pal = CITY_PALETTES.get(kind, CITY_PALETTES["newyork"])
    bm_water, bm_roads, bm_parks = bmesh.new(), bmesh.new(), bmesh.new()
    bm_foliage, bm_trunk, bm_lamp = bmesh.new(), bmesh.new(), bmesh.new()
    lamp_count = 0
    tree_count = 0

    for item in layers:
        ltype = item.get("layer")
        coords = item.get("coords") or []
        if ltype == "water" and len(coords) >= 3:
            pts = [bm_water.verts.new((float(p[0]), float(p[1]), height_fn(float(p[0]), float(p[1])) + 0.08)) for p in coords]
            try:
                bm_water.faces.new(pts)
            except ValueError:
                pass
        elif ltype == "park" and len(coords) >= 3:
            pts = [bm_parks.verts.new((float(p[0]), float(p[1]), height_fn(float(p[0]), float(p[1])) + 0.06)) for p in coords]
            try:
                bm_parks.faces.new(pts)
            except ValueError:
                pass
            if tree_count < 160:
                cx = sum(float(p[0]) for p in coords) / len(coords)
                cy = sum(float(p[1]) for p in coords) / len(coords)
                for p in coords[:: max(1, len(coords) // 4)][:4]:
                    tx = (cx + float(p[0])) * 0.5 + rng.uniform(-1.2, 1.2)
                    ty = (cy + float(p[1])) * 0.5 + rng.uniform(-1.2, 1.2)
                    tz = height_fn(tx, ty)
                    bmesh.ops.create_cone(bm_trunk, cap_ends=True, segments=6, radius1=0.18, radius2=0.10, depth=1.6, matrix=Matrix.Translation((tx, ty, tz + 0.8)))
                    bmesh.ops.create_icosphere(bm_foliage, subdivisions=1, radius=rng.uniform(1.0, 1.5), matrix=Matrix.Translation((tx, ty, tz + 2.3)))
                    tree_count += 1
        elif ltype == "road" and len(coords) >= 2:
            half_w = float(item.get("width", 1.4)) * 0.5
            for i in range(len(coords) - 1):
                p0 = Vector((float(coords[i][0]), float(coords[i][1]), 0.0))
                p1 = Vector((float(coords[i + 1][0]), float(coords[i + 1][1]), 0.0))
                seg = p1 - p0
                length = seg.length
                if length < 0.4:
                    continue
                perp = Vector((-seg.y, seg.x, 0.0)).normalized() * half_w
                z0 = height_fn(p0.x, p0.y) + 0.14
                z1 = height_fn(p1.x, p1.y) + 0.14
                v0 = bm_roads.verts.new((p0.x - perp.x, p0.y - perp.y, z0))
                v1 = bm_roads.verts.new((p0.x + perp.x, p0.y + perp.y, z0))
                v2 = bm_roads.verts.new((p1.x + perp.x, p1.y + perp.y, z1))
                v3 = bm_roads.verts.new((p1.x - perp.x, p1.y - perp.y, z1))
                try:
                    bm_roads.faces.new((v0, v1, v2, v3))
                except ValueError:
                    pass
                if lamp_count < 90 and length > 5.0 and i % 3 == 0:
                    lx, ly = (p0.x + p1.x) * 0.5 + perp.x * 1.25, (p0.y + p1.y) * 0.5 + perp.y * 1.25
                    lz = height_fn(lx, ly)
                    bmesh.ops.create_cone(bm_trunk, cap_ends=True, segments=5, radius1=0.07, radius2=0.05, depth=2.6, matrix=Matrix.Translation((lx, ly, lz + 1.3)))
                    bmesh.ops.create_uvsphere(bm_lamp, u_segments=6, v_segments=5, radius=0.22, matrix=Matrix.Translation((lx, ly, lz + 2.75)))
                    lamp_count += 1

    _link_bm(f"Water_{city_name}", bm_water, origin, make_water_material(f"RiverWater_{city_name}", pal["water"]))
    _link_bm(f"Roads_{city_name}", bm_roads, origin, make_pbr_mat(f"Asphalt_{city_name}", (0.07, 0.075, 0.085, 1.0), roughness=0.84, noise_scale=5.0))
    _link_bm(f"Parks_{city_name}", bm_parks, origin, make_pbr_mat(f"ParkGrass_{city_name}", (0.12, 0.27, 0.10, 1.0), roughness=0.90, noise_scale=3.5))
    _link_bm(f"ParkTrees_{city_name}", bm_foliage, origin, make_pbr_mat(f"ParkFoliage_{city_name}", (0.10, 0.28, 0.09, 1.0), roughness=0.86, noise_scale=6.0))
    _link_bm(f"ParkTrunks_{city_name}", bm_trunk, origin, make_pbr_mat(f"ParkBark_{city_name}", (0.19, 0.14, 0.09, 1.0), roughness=0.92))
    _link_bm(f"StreetLamps_{city_name}", bm_lamp, origin, make_pbr_mat(f"RoadLamp_{city_name}", (1.0, 0.80, 0.42, 1.0), emission=(1.0, 0.78, 0.36, 1.0), emission_strength=8.0, use_ao=False))
