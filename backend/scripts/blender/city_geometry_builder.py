"""Static bmesh 3D city geometry & flight-arc builder for Blender 5.3.

Data-driven only: consumes validated JSON footprints/heights, separates roof
faces (top-down satellite UV) from wall faces (multi-material Cube UV), adds
rooftop AC detail, and merges into one bmesh object per city (<= 2.5GB VRAM).
"""

from __future__ import annotations

import math
import re
from typing import Any

import bmesh
import bpy
from mathutils import Matrix, Vector

from blender_landmarks import CITY_PALETTES, build_city_landmark_blender, detect_city_kind
from photoreal_materials import create_city_building_slots, make_satellite_surface_material

GROUND_RADIUS = 48.0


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
    """Create a lightweight procedural Principled BSDF material."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        if emission and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def _assign_face_uvs_and_mats(bm: bmesh.types.BMesh, faces: list[Any], wall_slot: int) -> None:
    """Assign slot 0 (satellite planar UV) to roofs and wall_slot (box UV) to walls."""
    uv_layer = bm.loops.layers.uv.verify()
    span = GROUND_RADIUS * 2.0
    for f in faces:
        f.normal_update()
        if f.normal.z > 0.65:
            f.material_index = 0
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = ((co.x + GROUND_RADIUS) / span, (co.y + GROUND_RADIUS) / span)
        else:
            f.material_index = wall_slot
            nx, ny = abs(f.normal.x), abs(f.normal.y)
            for loop in f.loops:
                co = loop.vert.co
                u = (co.y if nx > ny else co.x) * 0.12
                v = co.z * 0.12
                loop[uv_layer].uv = (u, v)


def _add_rooftop_ac(bm: bmesh.types.BMesh, cx: float, cy: float, h: float) -> None:
    """Add compact rooftop HVAC/penthouse detail inside the shared city bmesh."""
    mat = Matrix.Translation((cx, cy, h + 0.55)) @ Matrix.Diagonal((1.4, 1.1, 1.1, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    faces = {f for v in res["verts"] for f in v.link_faces}
    for f in faces:
        f.material_index = 0


def _add_extruded_box(
    bm: bmesh.types.BMesh, cx: float, cy: float, w: float, d: float, h: float, wall_slot: int
) -> None:
    mat = Matrix.Translation((cx, cy, h * 0.5)) @ Matrix.Diagonal((w, d, h, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    faces = list({f for v in res["verts"] for f in v.link_faces})
    _assign_face_uvs_and_mats(bm, faces, wall_slot)
    if h >= 9.0:
        _add_rooftop_ac(bm, cx, cy, h)


def _add_footprint_prism(
    bm: bmesh.types.BMesh, pts: list[list[float]], h: float, wall_slot: int
) -> None:
    if len(pts) < 3:
        return
    base_verts = [bm.verts.new((float(p[0]), float(p[1]), 0.0)) for p in pts]
    try:
        face = bm.faces.new(base_verts)
    except ValueError:
        return
    extruded = bmesh.ops.extrude_face_region(bm, geom=[face])
    top_verts = [e for e in extruded["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=top_verts, vec=Vector((0.0, 0.0, max(2.0, h))))
    new_faces = list({f for v in top_verts for f in v.link_faces})
    _assign_face_uvs_and_mats(bm, new_faces, wall_slot)
    if h >= 9.0:
        cx = sum(float(p[0]) for p in pts) / len(pts)
        cy = sum(float(p[1]) for p in pts) / len(pts)
        _add_rooftop_ac(bm, cx, cy, h)


def _build_satellite_ground(
    city_name: str, origin: tuple[float, float, float], sat_image: bpy.types.Image | None
) -> None:
    ox, oy, oz = origin
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=4, y_subdivisions=4, size=GROUND_RADIUS * 2.0, location=(ox, oy, oz))
    plane = bpy.context.active_object
    plane.name = f"Ground_{city_name}"
    plane.data.materials.append(make_satellite_surface_material(f"GroundSat_{city_name}", sat_image, value_scale=0.92))


def build_city_cluster(
    stop: dict[str, Any],
    buildings: list[dict[str, Any]],
    origin: tuple[float, float, float],
    materials: dict[str, bpy.types.Material],
    sat_image: bpy.types.Image | None = None,
) -> Vector:
    """Build photorealistic satellite ground, roof/wall-split bmesh skyline, landmark, and title."""
    ox, oy, oz = origin
    city_name = sanitize_label(stop.get("city", "City"))
    landmark = sanitize_label(stop.get("landmark", ""))
    kind = detect_city_kind(city_name, landmark)
    pal = CITY_PALETTES.get(kind, {"water": (0.04, 0.22, 0.48, 1.0)})

    _build_satellite_ground(city_name, origin, sat_image)

    water_mat = make_material(f"Water_{city_name}", pal["water"], roughness=0.08, metallic=0.25)
    bpy.ops.mesh.primitive_cylinder_add(vertices=56, radius=58.0, depth=0.35, location=(ox, oy, oz - 0.35))
    water = bpy.context.active_object
    water.name = f"Water_{city_name}"
    water.data.materials.append(water_mat)

    bm = bmesh.new()
    for idx, b in enumerate(buildings[:600]):
        bx, by = float(b.get("x", 0.0)), float(b.get("y", 0.0))
        if math.hypot(bx, by) < 13.5 and not b.get("footprint"):
            continue
        h = max(2.2, min(float(b.get("height", 8.0)), 38.0))
        wall_slot = 1 if h >= 16.0 else (3 if idx % 4 == 0 else 2)
        if b.get("footprint"):
            _add_footprint_prism(bm, b["footprint"], h, wall_slot)
        else:
            _add_extruded_box(bm, bx, by, max(1.6, float(b.get("w", 3.0))), max(1.6, float(b.get("d", 3.0))), h, wall_slot)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"SkylineMesh_{city_name}")
    bm.to_mesh(mesh)
    bm.free()

    city_obj = bpy.data.objects.new(f"Skyline_{city_name}", mesh)
    city_obj.location = (ox, oy, oz)
    for slot_mat in create_city_building_slots(kind, sat_image):
        city_obj.data.materials.append(slot_mat)
    bpy.context.collection.objects.link(city_obj)

    build_city_landmark_blender(kind, origin)

    label_text = f"{city_name}\n{landmark}" if landmark else city_name
    bpy.ops.object.text_add(location=(ox, oy, oz + 40.0))
    txt = bpy.context.active_object
    txt.name = f"Title_{city_name}"
    txt.data.body = label_text
    txt.data.align_x = "CENTER"
    txt.data.size = 4.5
    txt.data.extrude = 0.28
    txt.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    txt.data.materials.append(materials["text"])
    return Vector((ox, oy, oz + 12.0))


def build_flight_arc(
    p1: Vector, p2: Vector, arc_height: float, mat: bpy.types.Material, idx: int
) -> None:
    """Create a glowing curved 3D flight path connecting two city centers."""
    curve_data = bpy.data.curves.new(name=f"FlightArc_{idx}", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = 0.42
    curve_data.resolution_u = 24
    spline = curve_data.splines.new("BEZIER")
    spline.bezier_points.add(2)
    mid = (p1 + p2) * 0.5 + Vector((0.0, 0.0, arc_height))
    for bp, coord in zip(spline.bezier_points, [p1 + Vector((0.0, 0.0, 16.0)), mid, p2 + Vector((0.0, 0.0, 16.0))]):
        bp.co = coord
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    arc_obj = bpy.data.objects.new(f"FlightArc_{idx}", curve_data)
    arc_obj.data.materials.append(mat)
    bpy.context.collection.objects.link(arc_obj)
