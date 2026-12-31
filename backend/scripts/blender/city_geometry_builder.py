"""Architectural bmesh 3D city builder with parapets, plazas, trees & water."""

from __future__ import annotations

import math
import random
import re
from typing import Any

import bmesh
import bpy
from blender_landmarks import build_city_landmark_blender, detect_city_kind
from mathutils import Matrix, Vector
from photoreal_materials import (
    CITY_PALETTES,
    create_city_building_slots,
    make_pbr_mat,
    make_satellite_surface_material,
    make_water_material,
)

GROUND_RADIUS = 50.0
PLAZA_RADIUS = 17.5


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
    faces = list({f for v in res["verts"] for f in v.link_faces})
    for f in faces:
        f.material_index = slot


def _add_rooftop_details(
    bm: bmesh.types.BMesh, cx: float, cy: float, w: float, d: float, h: float, rng: random.Random, pitched: bool = False
) -> None:
    """Add Mansard/terracotta hip roofs or parapet rims + HVAC + antennas."""
    if pitched:
        # Authentic sloped European hip/mansard roof cap
        rh = min(2.4, max(1.1, min(w, d) * 0.36))
        ov = 0.25
        v0 = bm.verts.new((cx - w * 0.5 - ov, cy - d * 0.5 - ov, h))
        v1 = bm.verts.new((cx + w * 0.5 + ov, cy - d * 0.5 - ov, h))
        v2 = bm.verts.new((cx + w * 0.5 + ov, cy + d * 0.5 + ov, h))
        v3 = bm.verts.new((cx - w * 0.5 - ov, cy + d * 0.5 + ov, h))
        t0 = bm.verts.new((cx - w * 0.28, cy - d * 0.24, h + rh))
        t1 = bm.verts.new((cx + w * 0.28, cy - d * 0.24, h + rh))
        t2 = bm.verts.new((cx + w * 0.28, cy + d * 0.24, h + rh))
        t3 = bm.verts.new((cx - w * 0.28, cy + d * 0.24, h + rh))
        for quad in ([v0, v1, t1, t0], [v1, v2, t2, t1], [v2, v3, t3, t2], [v3, v0, t0, t3], [t0, t1, t2, t3]):
            try:
                f = bm.faces.new(quad)
                f.material_index = 0
            except ValueError:
                pass
        return
    rim_h, rim_t = 0.55, 0.32
    _add_box_mat(bm, (cx, cy + d * 0.5 - rim_t * 0.5, h + rim_h * 0.5), (w, rim_t, rim_h), 0)
    _add_box_mat(bm, (cx, cy - d * 0.5 + rim_t * 0.5, h + rim_h * 0.5), (w, rim_t, rim_h), 0)
    _add_box_mat(bm, (cx + w * 0.5 - rim_t * 0.5, cy, h + rim_h * 0.5), (rim_t, d, rim_h), 0)
    _add_box_mat(bm, (cx - w * 0.5 + rim_t * 0.5, cy, h + rim_h * 0.5), (rim_t, d, rim_h), 0)
    if h >= 8.5:
        _add_box_mat(bm, (cx + rng.uniform(-0.18, 0.18) * w, cy + rng.uniform(-0.18, 0.18) * d, h + 0.75), (max(1.1, w * 0.32), max(1.0, d * 0.32), 1.5), 0)
    if h >= 19.0 and rng.random() > 0.55:
        _add_box_mat(bm, (cx, cy, h + 3.0), (0.14, 0.14, 4.6), 0)


def _add_detailed_building(
    bm: bmesh.types.BMesh, cx: float, cy: float, w: float, d: float, h: float, wall_slot: int, rng: random.Random, pitched: bool = False
) -> None:
    """Build a multi-tier building with cornice band, podium setback & pitched/parapet roof."""
    if h >= 17.5:
        podium_h = h * 0.28
        res_p = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, podium_h * 0.5)) @ Matrix.Diagonal((w * 1.12, d * 1.12, podium_h, 1.0)))
        _assign_uvs(bm, list({f for v in res_p["verts"] for f in v.link_faces}), wall_slot)
        res_t = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, h * 0.5)) @ Matrix.Diagonal((w, d, h, 1.0)))
        _assign_uvs(bm, list({f for v in res_t["verts"] for f in v.link_faces}), wall_slot)
        _add_rooftop_details(bm, cx, cy, w, d, h, rng, pitched=False)
    else:
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, h * 0.5)) @ Matrix.Diagonal((w, d, h, 1.0)))
        _assign_uvs(bm, list({f for v in res["verts"] for f in v.link_faces}), wall_slot)
        if pitched and h <= 15.0:
            # Classic horizontal cornice trim band right below the roof
            _add_box_mat(bm, (cx, cy, h - 0.12), (w + 0.34, d + 0.34, 0.28), 0)
        _add_rooftop_details(bm, cx, cy, w, d, h, rng, pitched=pitched)


def _add_footprint_prism(bm: bmesh.types.BMesh, pts: list[list[float]], h: float, wall_slot: int, rng: random.Random) -> None:
    if len(pts) < 3:
        return
    base_verts = [bm.verts.new((float(p[0]), float(p[1]), 0.0)) for p in pts]
    try:
        face = bm.faces.new(base_verts)
    except ValueError:
        return
    extruded = bmesh.ops.extrude_face_region(bm, geom=[face])
    top_verts = [e for e in extruded["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=top_verts, vec=Vector((0.0, 0.0, max(2.2, h))))
    _assign_uvs(bm, list({f for v in top_verts for f in v.link_faces}), wall_slot)
    if h >= 9.0:
        cx = sum(float(p[0]) for p in pts) / len(pts)
        cy = sum(float(p[1]) for p in pts) / len(pts)
        _add_box_mat(bm, (cx, cy, h + 0.65), (1.5, 1.2, 1.3), 0)
        if h >= 20.0 and rng.random() > 0.6:
            _add_box_mat(bm, (cx, cy, h + 2.8), (0.14, 0.14, 3.8), 0)


def _build_environment_ring(
    city_name: str, kind: str, origin: tuple[float, float, float], sat_image: bpy.types.Image | None, rng: random.Random
) -> None:
    """Build beveled stone island, piazza, lawn ring, trees, warm lamps & shared sea."""
    ox, oy, oz = origin
    pal = CITY_PALETTES.get(kind, CITY_PALETTES["newyork"])

    # Shared seamless ocean plane extending cleanly past the horizon (created once!)
    if "GlobalOcean" not in bpy.data.objects:
        water_mat = make_water_material("GlobalOceanWater", pal["water"])
        bpy.ops.mesh.primitive_plane_add(size=8000.0, location=(140.0, 0.0, oz - 0.72))
        ocean = bpy.context.active_object
        ocean.name = "GlobalOcean"
        ocean.data.materials.append(water_mat)

    # Raised beveled stone city island base with top-down planar UV for real satellite imagery
    ground_mat = make_satellite_surface_material(f"Ground_{city_name}", sat_image, value_scale=0.66, fallback_color=(0.14, 0.14, 0.16, 1.0))
    bm_g = bmesh.new()
    bmesh.ops.create_cone(bm_g, cap_ends=True, cap_tris=False, segments=64, radius1=GROUND_RADIUS + 0.8, radius2=GROUND_RADIUS, depth=0.95, matrix=Matrix.Translation((0.0, 0.0, -0.45)))
    uv_g = bm_g.loops.layers.uv.verify()
    span = GROUND_RADIUS * 2.0
    for f in bm_g.faces:
        for loop in f.loops:
            loop[uv_g].uv = ((loop.vert.co.x + GROUND_RADIUS) / span, (loop.vert.co.y + GROUND_RADIUS) / span)
    g_mesh = bpy.data.meshes.new(f"Ground_{city_name}")
    bm_g.to_mesh(g_mesh)
    bm_g.free()
    island = bpy.data.objects.new(f"Ground_{city_name}", g_mesh)
    island.location = origin
    island.data.materials.append(ground_mat)
    bpy.context.collection.objects.link(island)
    rim_mat = make_pbr_mat(f"QuayRim_{city_name}", (0.34, 0.31, 0.27, 1.0), roughness=0.78, noise_scale=2.2)
    bpy.ops.mesh.primitive_torus_add(major_radius=GROUND_RADIUS, minor_radius=0.58, location=(ox, oy, oz - 0.06))
    bpy.context.active_object.data.materials.append(rim_mat)

    # Hero landmark stone piazza + curb ring + warm architectural uplights
    piazza_mat = make_pbr_mat(f"Piazza_{city_name}", (0.36, 0.32, 0.27, 1.0), roughness=0.74, noise_scale=2.6, bump_strength=0.18)
    bpy.ops.mesh.primitive_cylinder_add(vertices=56, radius=PLAZA_RADIUS, depth=0.22, location=(ox, oy, oz + 0.08))
    piazza = bpy.context.active_object
    piazza.name = f"Piazza_{city_name}"
    piazza.data.materials.append(piazza_mat)

    for ang_deg in (40, 140, 220, 320):
        rad = math.radians(ang_deg)
        lx, ly = ox + math.cos(rad) * 11.5, oy + math.sin(rad) * 11.5
        bpy.ops.object.light_add(type="POINT", location=(lx, ly, oz + 2.8))
        pl = bpy.context.active_object
        pl.data.energy = 680.0
        pl.data.color = (1.0, 0.72, 0.38)
        pl.data.shadow_soft_size = 2.2

    # Park greenery lawn ring + avenue trees & warm golden streetlamps (single bmesh each)
    grass_mat = make_pbr_mat(f"Grass_{city_name}", (0.14, 0.28, 0.11, 1.0), roughness=0.90, noise_scale=3.0, bump_strength=0.22)
    bpy.ops.mesh.primitive_torus_add(major_radius=PLAZA_RADIUS + 0.6, minor_radius=0.55, location=(ox, oy, oz + 0.08))
    bpy.context.active_object.data.materials.append(grass_mat)

    bm_foliage, bm_trunk, bm_lamp = bmesh.new(), bmesh.new(), bmesh.new()
    is_med = kind in ("rome", "athens", "santorini", "barcelona")
    for i in range(22):
        ang = (2.0 * math.pi * i) / 22.0 + rng.uniform(-0.07, 0.07)
        r = PLAZA_RADIUS - 0.4 if i % 2 == 0 else PLAZA_RADIUS + 1.9
        tx, ty = math.cos(ang) * r, math.sin(ang) * r
        bmesh.ops.create_cone(bm_trunk, cap_ends=True, segments=7, radius1=0.20, radius2=0.11, depth=1.9, matrix=Matrix.Translation((tx, ty, 0.95)))
        if is_med:
            # Tall layered Mediterranean cypress silhouette
            for dz, r1, r2, dh in [(2.6, 0.95, 0.48, 2.5), (4.2, 0.68, 0.14, 2.2)]:
                bmesh.ops.create_cone(bm_foliage, cap_ends=True, segments=10, radius1=r1, radius2=r2, depth=dh, matrix=Matrix.Translation((tx, ty, dz)))
        else:
            # Organic multi-lobe deciduous park tree canopy
            for ox_t, oy_t, oz_t, rad_t in [(0.0, 0.0, 2.8, 1.15), (0.65, 0.35, 2.45, 0.85), (-0.6, 0.4, 2.55, 0.88), (0.1, -0.58, 2.35, 0.80)]:
                bmesh.ops.create_icosphere(bm_foliage, subdivisions=2, radius=rad_t * rng.uniform(0.9, 1.1), matrix=Matrix.Translation((tx + ox_t, ty + oy_t, oz_t)))
        if i % 3 == 0:
            lx, ly = math.cos(ang) * (PLAZA_RADIUS - 2.3), math.sin(ang) * (PLAZA_RADIUS - 2.3)
            bmesh.ops.create_cone(bm_trunk, cap_ends=True, segments=6, radius1=0.09, radius2=0.06, depth=2.9, matrix=Matrix.Translation((lx, ly, 1.45)))
            bmesh.ops.create_uvsphere(bm_lamp, u_segments=10, v_segments=8, radius=0.24, matrix=Matrix.Translation((lx, ly, 3.05)))

    for name, bm, mat in [
        (f"Trees_{city_name}", bm_foliage, make_pbr_mat(f"Foliage_{city_name}", (0.11, 0.29, 0.10, 1.0), roughness=0.86, noise_scale=7.0)),
        (f"Trunks_{city_name}", bm_trunk, make_pbr_mat(f"Bark_{city_name}", (0.20, 0.14, 0.09, 1.0), roughness=0.92)),
        (f"Lamps_{city_name}", bm_lamp, make_pbr_mat(f"LampGlow_{city_name}", (1.0, 0.82, 0.45, 1.0), emission=(1.0, 0.80, 0.40, 1.0), emission_strength=9.0, use_ao=False)),
    ]:
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        obj.location = origin
        obj.data.materials.append(mat)
        bpy.context.collection.objects.link(obj)


def build_city_cluster(
    stop: dict[str, Any],
    buildings: list[dict[str, Any]],
    origin: tuple[float, float, float],
    materials: dict[str, bpy.types.Material],
    sat_image: bpy.types.Image | None = None,
    lighting: str = "golden_hour",
) -> Vector:
    """Build architectural city skyline, hero landmark, plaza, foliage & subtle title badge."""
    ox, oy, oz = origin
    city_name = sanitize_label(stop.get("city", "City"))
    landmark = sanitize_label(stop.get("landmark", ""))
    kind = detect_city_kind(city_name, landmark)
    rng = random.Random(hash((city_name, landmark)) & 0xFFFFFFFF)

    _build_environment_ring(city_name, kind, origin, sat_image, rng)

    bm = bmesh.new()
    for idx, b in enumerate(buildings[:600]):
        bx, by = float(b.get("x", 0.0)), float(b.get("y", 0.0))
        dist = math.hypot(bx, by)
        if dist < PLAZA_RADIUS + 1.5 and not b.get("footprint"):
            continue
        if dist > GROUND_RADIUS - 3.0:
            continue
        # Keep front camera sightline boulevard lower/clear for postcard landmark framing!
        if by < -12.0 and abs(bx) < 15.0 and not b.get("footprint"):
            continue
        h = max(3.2, min(float(b.get("height", 9.0)), 32.0))
        if by < -6.0 and abs(bx) < 26.0:
            h = min(h, 9.5)
        wall_slot = 1 if (kind in ("tokyo", "dubai", "newyork", "telaviv") and h >= 13.0) or h >= 20.0 else (3 if idx % 3 == 0 else 2)
        if b.get("footprint"):
            _add_footprint_prism(bm, b["footprint"], h, wall_slot, rng)
        else:
            use_pitched = kind in ("paris", "rome", "athens", "london", "barcelona") and h <= 16.5 and wall_slot != 1
            _add_detailed_building(bm, bx, by, max(2.4, float(b.get("w", 3.8))), max(2.4, float(b.get("d", 3.8))), h, wall_slot, rng, pitched=use_pitched)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"SkylineMesh_{city_name}")
    bm.to_mesh(mesh)
    bm.free()

    city_obj = bpy.data.objects.new(f"Skyline_{city_name}", mesh)
    city_obj.location = (ox, oy, oz)
    for slot_mat in create_city_building_slots(kind, sat_image, lighting=lighting):
        city_obj.data.materials.append(slot_mat)
    bpy.context.collection.objects.link(city_obj)

    build_city_landmark_blender(kind, origin)

    # Sleek glowing architectural waterfront title positioned cleanly in front boulevard
    label_text = f"{city_name.upper()}" if not landmark else f"{city_name.upper()}\n{landmark}"
    bpy.ops.object.text_add(location=(ox, oy - GROUND_RADIUS + 8.0, oz + 3.2))
    txt = bpy.context.active_object
    txt.name = f"Title_{city_name}"
    txt.data.body = label_text
    txt.data.align_x = "CENTER"
    txt.data.size = 3.2
    txt.data.extrude = 0.25
    txt.rotation_euler = (math.radians(78.0), 0.0, 0.0)
    txt.data.materials.append(materials["text"])
    anchor_z = 48.0 if kind in ("paris", "dubai", "tokyo", "newyork") else 22.0
    return Vector((ox, oy, oz + anchor_z))


def build_flight_arc(p1: Vector, p2: Vector, arc_height: float, mat: bpy.types.Material, idx: int) -> None:
    """Create a sleek golden silk flight ribbon arcing cleanly ABOVE landmark summits."""
    curve_data = bpy.data.curves.new(name=f"FlightArc_{idx}", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = 0.16
    curve_data.bevel_resolution = 5
    curve_data.resolution_u = 40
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
