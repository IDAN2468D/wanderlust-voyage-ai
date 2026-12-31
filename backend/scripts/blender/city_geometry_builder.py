"""Architectural bmesh 3D city builder with real DEM terrain, roofs & OSM layers."""

from __future__ import annotations

import math
import random
import re
from collections.abc import Callable
from typing import Any

import bmesh
import bpy
from blender_landmarks import build_city_landmark_blender, detect_city_kind
from mathutils import Matrix, Vector
from photoreal_materials import create_city_building_slots, make_pbr_mat
from terrain_and_layers import build_real_osm_layers, build_real_terrain_mesh, fetch_dem_heightgrid

GROUND_RADIUS = 105.0
LANDMARK_CLEAR_RADIUS = 12.5
HISTORIC_ROOF_KINDS = {"paris", "rome", "athens", "london", "barcelona"}
PITCHED_SHAPES = {"gabled", "hipped", "half-hipped", "mansard", "gambrel", "pyramidal", "dome", "onion", "round"}


def sanitize_label(text: str, max_len: int = 36) -> str:
    """Strip control characters and unsafe symbols from 3D text labels."""
    cleaned = re.sub(r"[^\w\s\-\.,&]", "", str(text or "")).strip()
    return cleaned[:max_len] or "Destination"


def make_material(
    name: str,
    color: tuple[float, float, float, float],
    roughness: float = 0.45,
    metallic: float = 0.15,
    emission: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    """Backward-compatible helper returning a Principled BSDF material."""
    return make_pbr_mat(
        name, color, roughness=roughness, metallic=metallic,
        emission=emission, emission_strength=emission_strength, use_ao=(emission_strength <= 0),
    )


def _assign_uvs(bm: bmesh.types.BMesh, faces: list[Any], wall_slot: int) -> None:
    uv_layer = bm.loops.layers.uv.verify()
    for f in faces:
        f.normal_update()
        if f.normal.z > 0.65:
            f.material_index = 0
            for loop in f.loops:
                loop[uv_layer].uv = (loop.vert.co.x * 0.08, loop.vert.co.y * 0.08)
        else:
            f.material_index = wall_slot
            nx, ny = abs(f.normal.x), abs(f.normal.y)
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = ((co.y if nx > ny else co.x) * 0.42, co.z * 0.46)


def _add_box_mat(bm: bmesh.types.BMesh, pos: tuple[float, float, float], size: tuple[float, float, float], slot: int) -> None:
    mat = Matrix.Translation(pos) @ Matrix.Diagonal((*size, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = slot


def _add_rooftop_details(
    bm: bmesh.types.BMesh, cx: float, cy: float, w: float, d: float, top_z: float, h: float, rng: random.Random, pitched: bool = False
) -> None:
    """Add Mansard/hip roofs or parapet rims + HVAC + antennas."""
    if pitched:
        rh = min(2.6, max(1.0, min(w, d) * 0.34))
        ov = 0.22
        v0 = bm.verts.new((cx - w * 0.5 - ov, cy - d * 0.5 - ov, top_z))
        v1 = bm.verts.new((cx + w * 0.5 + ov, cy - d * 0.5 - ov, top_z))
        v2 = bm.verts.new((cx + w * 0.5 + ov, cy + d * 0.5 + ov, top_z))
        v3 = bm.verts.new((cx - w * 0.5 - ov, cy + d * 0.5 + ov, top_z))
        t0 = bm.verts.new((cx - w * 0.28, cy - d * 0.24, top_z + rh))
        t1 = bm.verts.new((cx + w * 0.28, cy - d * 0.24, top_z + rh))
        t2 = bm.verts.new((cx + w * 0.28, cy + d * 0.24, top_z + rh))
        t3 = bm.verts.new((cx - w * 0.28, cy + d * 0.24, top_z + rh))
        for quad in ([v0, v1, t1, t0], [v1, v2, t2, t1], [v2, v3, t3, t2], [v3, v0, t0, t3], [t0, t1, t2, t3]):
            try:
                f = bm.faces.new(quad)
                f.material_index = 0
            except ValueError:
                pass
        return
    rim_h, rim_t = 0.50, 0.30
    _add_box_mat(bm, (cx, cy + d * 0.5 - rim_t * 0.5, top_z + rim_h * 0.5), (w, rim_t, rim_h), 0)
    _add_box_mat(bm, (cx, cy - d * 0.5 + rim_t * 0.5, top_z + rim_h * 0.5), (w, rim_t, rim_h), 0)
    _add_box_mat(bm, (cx + w * 0.5 - rim_t * 0.5, cy, top_z + rim_h * 0.5), (rim_t, d, rim_h), 0)
    _add_box_mat(bm, (cx - w * 0.5 + rim_t * 0.5, cy, top_z + rim_h * 0.5), (rim_t, d, rim_h), 0)
    if h >= 9.0:
        _add_box_mat(bm, (cx + rng.uniform(-0.18, 0.18) * w, cy + rng.uniform(-0.18, 0.18) * d, top_z + 0.75), (max(1.1, w * 0.32), max(1.0, d * 0.32), 1.5), 0)
    if h >= 22.0 and rng.random() > 0.55:
        _add_box_mat(bm, (cx, cy, top_z + 3.2), (0.15, 0.15, 5.2), 0)


def _add_detailed_building(
    bm: bmesh.types.BMesh, cx: float, cy: float, base_z: float, w: float, d: float, h: float, wall_slot: int, rng: random.Random, pitched: bool = False
) -> None:
    """Build a multi-tier procedural building seated cleanly on DEM terrain."""
    skirt = 1.6
    total_h = h + skirt
    mid_z = base_z - skirt + total_h * 0.5
    top_z = base_z + h
    if h >= 20.0:
        podium_h = h * 0.26 + skirt
        res_p = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, base_z - skirt + podium_h * 0.5)) @ Matrix.Diagonal((w * 1.12, d * 1.12, podium_h, 1.0)))
        _assign_uvs(bm, list({f for v in res_p["verts"] for f in v.link_faces}), wall_slot)
        res_t = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, mid_z)) @ Matrix.Diagonal((w, d, total_h, 1.0)))
        _assign_uvs(bm, list({f for v in res_t["verts"] for f in v.link_faces}), wall_slot)
        _add_rooftop_details(bm, cx, cy, w, d, top_z, h, rng, pitched=False)
    else:
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, mid_z)) @ Matrix.Diagonal((w, d, total_h, 1.0)))
        _assign_uvs(bm, list({f for v in res["verts"] for f in v.link_faces}), wall_slot)
        if pitched and h <= 16.0:
            _add_box_mat(bm, (cx, cy, top_z - 0.12), (w + 0.32, d + 0.32, 0.26), 0)
        _add_rooftop_details(bm, cx, cy, w, d, top_z, h, rng, pitched=pitched)


def _add_polygon_roof(
    bm: bmesh.types.BMesh, top_verts: list[bmesh.types.BMVert], cx: float, cy: float, top_z: float, roof_h: float, shape: str
) -> None:
    """Cap an arbitrary OSM polygon with a pyramidal/hipped/mansard roof."""
    if len(top_verts) < 3 or roof_h <= 0.3:
        return
    if shape in ("dome", "onion", "round"):
        rad = max(1.0, sum(math.hypot(v.co.x - cx, v.co.y - cy) for v in top_verts) / len(top_verts)) * 0.72
        res = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=min(rad, roof_h * 1.4), matrix=Matrix.Translation((cx, cy, top_z)))
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = 0
        return
    # Tapered mansard/hipped cap connecting each polygon edge toward the centroid ridge
    scale = 0.35 if shape in ("mansard", "hipped", "half-hipped", "gabled") else 0.05
    ridge_verts = [
        bm.verts.new((cx + (v.co.x - cx) * scale, cy + (v.co.y - cy) * scale, top_z + roof_h))
        for v in top_verts
    ]
    n = len(top_verts)
    for i in range(n):
        j = (i + 1) % n
        try:
            f = bm.faces.new((top_verts[i], top_verts[j], ridge_verts[j], ridge_verts[i]))
            f.material_index = 0
        except ValueError:
            pass
    try:
        cap = bm.faces.new(ridge_verts)
        cap.material_index = 0
    except ValueError:
        pass


def _add_footprint_prism(
    bm: bmesh.types.BMesh,
    pts: list[list[float]],
    base_z: float,
    h: float,
    wall_slot: int,
    rng: random.Random,
    roof_shape: str = "",
    roof_height: float = 0.0,
    historic_city: bool = False,
) -> None:
    """Extrude real OSM building footprint seated on DEM terrain with roof shape."""
    if len(pts) < 3:
        return
    skirt_z = base_z - 1.6
    base_verts = [bm.verts.new((float(p[0]), float(p[1]), skirt_z)) for p in pts]
    try:
        face = bm.faces.new(base_verts)
    except ValueError:
        return
    extruded = bmesh.ops.extrude_face_region(bm, geom=[face])
    top_verts = [e for e in extruded["geom"] if isinstance(e, bmesh.types.BMVert)]
    extrude_h = max(2.2, h) + 1.6
    bmesh.ops.translate(bm, verts=top_verts, vec=Vector((0.0, 0.0, extrude_h)))
    _assign_uvs(bm, list({f for v in top_verts for f in v.link_faces}), wall_slot)

    cx = sum(float(p[0]) for p in pts) / len(pts)
    cy = sum(float(p[1]) for p in pts) / len(pts)
    top_z = base_z + max(2.2, h)

    want_pitched = roof_shape in PITCHED_SHAPES or (not roof_shape and historic_city and h <= 18.0 and wall_slot != 1)
    if want_pitched and len(pts) <= 12:
        rh = roof_height if roof_height > 0.3 else min(2.4, max(1.0, h * 0.16))
        _add_polygon_roof(bm, top_verts, cx, cy, top_z, rh, roof_shape or "mansard")
    elif h >= 10.0:
        _add_box_mat(bm, (cx, cy, top_z + 0.65), (1.6, 1.3, 1.3), 0)
        if h >= 24.0 and rng.random() > 0.55:
            _add_box_mat(bm, (cx, cy, top_z + 3.0), (0.15, 0.15, 4.6), 0)


def _add_landmark_lights(origin: tuple[float, float, float], ground_z: float) -> None:
    ox, oy, oz = origin
    for ang_deg in (40, 140, 220, 320):
        rad = math.radians(ang_deg)
        bpy.ops.object.light_add(type="POINT", location=(ox + math.cos(rad) * 12.0, oy + math.sin(rad) * 12.0, oz + ground_z + 3.2))
        pl = bpy.context.active_object
        pl.data.energy = 720.0
        pl.data.color = (1.0, 0.72, 0.38)
        pl.data.shadow_soft_size = 2.4


def build_city_cluster(
    stop: dict[str, Any],
    buildings: list[dict[str, Any]],
    origin: tuple[float, float, float],
    materials: dict[str, bpy.types.Material],
    sat_image: bpy.types.Image | None = None,
    lighting: str = "golden_hour",
) -> Vector:
    """Build real-scale DEM city skyline, OSM roads/water/parks & hero landmark."""
    ox, oy, oz = origin
    city_name = sanitize_label(stop.get("city", "City"))
    landmark = sanitize_label(stop.get("landmark", ""))
    kind = detect_city_kind(city_name, landmark)
    rng = random.Random(hash((city_name, landmark)) & 0xFFFFFFFF)

    height_fn: Callable[[float, float], float] = fetch_dem_heightgrid(stop.get("lat"), stop.get("lon"))
    build_real_terrain_mesh(city_name, kind, origin, GROUND_RADIUS, sat_image, height_fn)

    bldg_items = [b for b in buildings if not b.get("layer")]
    layer_items = [b for b in buildings if b.get("layer")]
    if layer_items:
        build_real_osm_layers(city_name, kind, origin, layer_items, height_fn, rng)

    historic = kind in HISTORIC_ROOF_KINDS
    bm = bmesh.new()
    for idx, b in enumerate(bldg_items[:1800]):
        pts = b.get("footprint")
        if pts and len(pts) >= 3:
            bx = float(b.get("x", sum(float(p[0]) for p in pts) / len(pts)))
            by = float(b.get("y", sum(float(p[1]) for p in pts) / len(pts)))
        else:
            bx, by = float(b.get("x", 0.0)), float(b.get("y", 0.0))

        dist = math.hypot(bx, by)
        if dist < LANDMARK_CLEAR_RADIUS or dist > GROUND_RADIUS - 2.0:
            continue
        h = max(3.0, min(float(b.get("height", 9.5)), 58.0))
        base_z = height_fn(bx, by)
        wall_slot = 1 if (kind in ("tokyo", "dubai", "newyork", "telaviv") and h >= 14.0) or h >= 22.0 else (3 if idx % 3 == 0 else 2)

        if pts and len(pts) >= 3:
            _add_footprint_prism(
                bm, pts, base_z, h, wall_slot, rng,
                roof_shape=str(b.get("roof_shape", "")),
                roof_height=float(b.get("roof_height", 0.0)),
                historic_city=historic,
            )
        else:
            use_pitched = historic and h <= 16.5 and wall_slot != 1
            _add_detailed_building(bm, bx, by, base_z, max(2.6, float(b.get("w", 4.2))), max(2.6, float(b.get("d", 4.2))), h, wall_slot, rng, pitched=use_pitched)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"SkylineMesh_{city_name}")
    bm.to_mesh(mesh)
    bm.free()

    city_obj = bpy.data.objects.new(f"Skyline_{city_name}", mesh)
    city_obj.location = origin
    for slot_mat in create_city_building_slots(kind, sat_image, lighting=lighting):
        city_obj.data.materials.append(slot_mat)
    bpy.context.collection.objects.link(city_obj)

    center_z = height_fn(0.0, 0.0)
    _add_landmark_lights(origin, center_z)
    build_city_landmark_blender(kind, (ox, oy, oz + center_z))

    label_text = f"{city_name.upper()}" if not landmark else f"{city_name.upper()}\n{landmark}"
    bpy.ops.object.text_add(location=(ox, oy - 36.0, oz + center_z + 4.5))
    txt = bpy.context.active_object
    txt.name = f"Title_{city_name}"
    txt.data.body = label_text
    txt.data.align_x = "CENTER"
    txt.data.size = 4.2
    txt.data.extrude = 0.28
    txt.rotation_euler = (math.radians(78.0), 0.0, 0.0)
    txt.data.materials.append(materials["text"])
    anchor_z = 52.0 if kind in ("paris", "dubai", "tokyo", "newyork") else 28.0
    return Vector((ox, oy, oz + center_z + anchor_z))


def build_flight_arc(p1: Vector, p2: Vector, arc_height: float, mat: bpy.types.Material, idx: int) -> None:
    """Create a sleek golden silk flight ribbon arcing cleanly ABOVE landmark summits."""
    curve_data = bpy.data.curves.new(name=f"FlightArc_{idx}", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = 0.22
    curve_data.bevel_resolution = 5
    curve_data.resolution_u = 48
    spline = curve_data.splines.new("BEZIER")
    spline.bezier_points.add(2)
    mid = (p1 + p2) * 0.5 + Vector((0.0, 0.0, arc_height))
    for bp, coord in zip(spline.bezier_points, [p1, mid, p2]):
        bp.co = coord
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    arc_obj = bpy.data.objects.new(f"FlightArc_{idx}", curve_data)
    arc_obj.data.materials.append(mat)
    bpy.context.collection.objects.link(arc_obj)
