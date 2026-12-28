"""Static bmesh 3D city geometry & flight-arc builder for Blender 5.3.

Data-driven only: consumes validated JSON footprints/heights and merges each
city's buildings into a single bmesh object to keep RTX 5060 VRAM <= 2.5GB.
"""

from __future__ import annotations

import math
import re
from typing import Any

import bmesh
import bpy
from mathutils import Matrix, Vector

from blender_landmarks import (
    CITY_PALETTES,
    build_city_landmark_blender,
    detect_city_kind,
    make_windowed_building_material,
)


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
    """Create a lightweight procedural Principled BSDF material (no 4K textures)."""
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


def _add_extruded_box(
    bm: bmesh.types.BMesh, cx: float, cy: float, w: float, d: float, h: float
) -> None:
    """Append a single building box directly into a shared city BMesh."""
    mat = Matrix.Translation((cx, cy, h * 0.5)) @ Matrix.Diagonal((w, d, h, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def _add_footprint_prism(
    bm: bmesh.types.BMesh, pts: list[list[float]], h: float
) -> None:
    """Extrude an OSM 2D polygon footprint inside the shared city BMesh."""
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


def build_city_cluster(
    stop: dict[str, Any],
    buildings: list[dict[str, Any]],
    origin: tuple[float, float, float],
    materials: dict[str, bpy.types.Material],
) -> Vector:
    """Build one batched bmesh skyline, reflective water, iconic landmark, and 3D title."""
    ox, oy, oz = origin
    city_name = sanitize_label(stop.get("city", "City"))
    landmark = sanitize_label(stop.get("landmark", ""))
    kind = detect_city_kind(city_name, landmark)
    pal = CITY_PALETTES.get(kind, {"water": (0.04, 0.22, 0.48, 1.0)})

    # Ground base disc + reflective water moat/coast ring
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=56, radius=48.0, depth=1.2, location=(ox, oy, oz - 0.6)
    )
    disc = bpy.context.active_object
    disc.name = f"Ground_{city_name}"
    disc.data.materials.append(materials["ground"])

    water_mat = make_material(f"Water_{city_name}", pal["water"], roughness=0.08, metallic=0.25)
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=56, radius=56.0, depth=0.4, location=(ox, oy, oz - 0.95)
    )
    water = bpy.context.active_object
    water.name = f"Water_{city_name}"
    water.data.materials.append(water_mat)

    # Glowing perimeter halo
    bpy.ops.curve.primitive_bezier_circle_add(radius=48.4, location=(ox, oy, oz + 0.18))
    halo = bpy.context.active_object
    halo.name = f"Halo_{city_name}"
    halo.data.bevel_depth = 0.28
    halo.data.materials.append(materials["accent"])

    # Single batched bmesh for all buildings (clear central 14m plaza for the iconic landmark)
    bm = bmesh.new()
    for b in buildings[:600]:
        bx, by = float(b.get("x", 0.0)), float(b.get("y", 0.0))
        if math.hypot(bx, by) < 13.5 and not b.get("footprint"):
            continue
        h = max(2.2, min(float(b.get("height", 8.0)), 38.0))
        if b.get("footprint"):
            _add_footprint_prism(bm, b["footprint"], h)
        else:
            _add_extruded_box(
                bm, bx, by, max(1.6, float(b.get("w", 3.0))), max(1.6, float(b.get("d", 3.0))), h
            )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"SkylineMesh_{city_name}")
    bm.to_mesh(mesh)
    bm.free()

    city_obj = bpy.data.objects.new(f"Skyline_{city_name}", mesh)
    city_obj.location = (ox, oy, oz)
    city_obj.data.materials.append(make_windowed_building_material(kind))
    bpy.context.collection.objects.link(city_obj)

    # Iconic destination landmark in the central plaza
    build_city_landmark_blender(kind, origin)

    # Floating 3D title above the landmark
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

    pts = [p1 + Vector((0.0, 0.0, 16.0)), mid, p2 + Vector((0.0, 0.0, 16.0))]
    for bp, coord in zip(spline.bezier_points, pts):
        bp.co = coord
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"

    arc_obj = bpy.data.objects.new(f"FlightArc_{idx}", curve_data)
    arc_obj.data.materials.append(mat)
    bpy.context.collection.objects.link(arc_obj)
