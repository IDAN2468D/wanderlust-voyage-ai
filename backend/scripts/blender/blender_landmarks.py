"""Recognizable 3D architectural landmarks and procedural window shaders for Blender 5.3."""

from __future__ import annotations

import math
import re

import bpy

CITY_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("paris", re.compile(r"paris|פריז|פאריז|eiffel|אייפל", re.I)),
    ("rome", re.compile(r"rome|roma|רומא|רומה|colosseum|קולוסיאום", re.I)),
    ("tokyo", re.compile(r"tokyo|טוקיו|japan|יפן|shibuya|kyoto", re.I)),
    ("dubai", re.compile(r"dubai|דובאי|uae|burj|בורג", re.I)),
    ("london", re.compile(r"london|לונדון|thames|big ben", re.I)),
    ("santorini", re.compile(r"santorini|סנטוריני|mykonos|oia", re.I)),
    ("athens", re.compile(r"athens|אתונה|greece|יוון|acropolis", re.I)),
    ("barcelona", re.compile(r"barcelona|ברצלונה|spain|ספרד|gaudi", re.I)),
    ("telaviv", re.compile(r"tel aviv|תל אביב|eilat|אילת|israel|ישראל", re.I)),
    ("newyork", re.compile(r"new york|nyc|ניו יורק|manhattan|מנהטן", re.I)),
]

CITY_PALETTES: dict[str, dict[str, tuple[float, float, float, float]]] = {
    "paris": {"wall": (0.78, 0.72, 0.60, 1.0), "glow": (1.0, 0.82, 0.42, 1.0), "water": (0.04, 0.18, 0.45, 1.0)},
    "rome": {"wall": (0.74, 0.48, 0.30, 1.0), "glow": (1.0, 0.74, 0.38, 1.0), "water": (0.05, 0.25, 0.38, 1.0)},
    "tokyo": {"wall": (0.14, 0.18, 0.28, 1.0), "glow": (0.20, 0.82, 1.0, 1.0), "water": (0.03, 0.14, 0.30, 1.0)},
    "dubai": {"wall": (0.62, 0.72, 0.84, 1.0), "glow": (1.0, 0.88, 0.45, 1.0), "water": (0.02, 0.35, 0.62, 1.0)},
    "london": {"wall": (0.45, 0.48, 0.54, 1.0), "glow": (1.0, 0.80, 0.40, 1.0), "water": (0.05, 0.16, 0.38, 1.0)},
    "santorini": {"wall": (0.94, 0.95, 0.98, 1.0), "glow": (1.0, 0.92, 0.62, 1.0), "water": (0.02, 0.36, 0.72, 1.0)},
    "athens": {"wall": (0.86, 0.80, 0.66, 1.0), "glow": (1.0, 0.84, 0.45, 1.0), "water": (0.03, 0.30, 0.58, 1.0)},
    "barcelona": {"wall": (0.78, 0.58, 0.40, 1.0), "glow": (1.0, 0.78, 0.38, 1.0), "water": (0.03, 0.34, 0.62, 1.0)},
    "telaviv": {"wall": (0.76, 0.80, 0.86, 1.0), "glow": (1.0, 0.86, 0.48, 1.0), "water": (0.02, 0.36, 0.66, 1.0)},
    "newyork": {"wall": (0.24, 0.28, 0.36, 1.0), "glow": (1.0, 0.85, 0.40, 1.0), "water": (0.04, 0.16, 0.34, 1.0)},
}


def detect_city_kind(city_name: str, landmark: str = "") -> str:
    text = f"{city_name} {landmark}"
    for kind, pattern in CITY_PATTERNS:
        if pattern.search(text):
            return kind
    return "generic"


def make_windowed_building_material(kind: str) -> bpy.types.Material:
    """Create a procedural lit-window facade shader using Blender Brick Texture nodes."""
    pal = CITY_PALETTES.get(kind, {"wall": (0.28, 0.34, 0.46, 1.0), "glow": (1.0, 0.80, 0.42, 1.0)})
    mat = bpy.data.materials.new(name=f"CityFacade_{kind}")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if not bsdf:
        return mat

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Scale"].default_value = 0.55
    brick.inputs["Mortar Size"].default_value = 0.22
    brick.inputs["Brick Width"].default_value = 0.5
    brick.inputs["Row Height"].default_value = 0.45
    brick.inputs["Color1"].default_value = pal["glow"]
    brick.inputs["Color2"].default_value = (0.05, 0.08, 0.14, 1.0)
    brick.inputs["Mortar"].default_value = pal["wall"]

    nt.links.new(tex_coord.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.38
    bsdf.inputs["Metallic"].default_value = 0.28
    if "Emission Color" in bsdf.inputs:
        nt.links.new(brick.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 0.65
    return mat


def _mat(name: str, color: tuple[float, float, float, float], emit: float = 0.0) -> bpy.types.Material:
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = 0.35
        bsdf.inputs["Metallic"].default_value = 0.35
        if emit > 0 and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = color
            bsdf.inputs["Emission Strength"].default_value = emit
    return m


def _add(op_fn, mat: bpy.types.Material, **kwargs) -> bpy.types.Object:
    op_fn(**kwargs)
    obj = bpy.context.active_object
    obj.data.materials.append(mat)
    return obj


def build_city_landmark_blender(kind: str, origin: tuple[float, float, float]) -> None:
    """Build a recognizable multi-part 3D architectural landmark at the city center."""
    ox, oy, oz = origin
    gold = _mat(f"Gold_{kind}", (1.0, 0.78, 0.25, 1.0), emit=3.2)

    if kind == "paris":
        iron = _mat("EiffelIron", (0.48, 0.36, 0.24, 1.0), emit=0.25)
        for sx in (-3.2, 3.2):
            for sy in (-3.2, 3.2):
                leg = _add(bpy.ops.mesh.primitive_cylinder_add, iron, vertices=6, radius=0.95, depth=12.0, location=(ox + sx, oy + sy, oz + 5.8))
                leg.rotation_euler = (math.radians(14 if sy < 0 else -14), math.radians(-14 if sx < 0 else 14), 0.0)
        _add(bpy.ops.mesh.primitive_cube_add, iron, size=1.0, scale=(6.8, 6.8, 1.2), location=(ox, oy, oz + 11.4))
        _add(bpy.ops.mesh.primitive_cone_add, iron, vertices=4, radius1=3.2, radius2=0.45, depth=24.0, location=(ox, oy, oz + 23.5))
        _add(bpy.ops.mesh.primitive_uv_sphere_add, gold, radius=0.9, location=(ox, oy, oz + 36.2))
        return

    if kind == "rome":
        stone = _mat("ColosseumStone", (0.82, 0.68, 0.48, 1.0), emit=0.2)
        ring = _add(bpy.ops.mesh.primitive_cylinder_add, stone, vertices=36, radius=11.0, depth=8.5, end_fill_type="NOTHING", location=(ox, oy, oz + 4.25))
        ring.scale = (1.22, 0.94, 1.0)
        _add(bpy.ops.mesh.primitive_torus_add, gold, major_radius=9.8, minor_radius=0.35, location=(ox, oy, oz + 8.6))
        return

    if kind == "tokyo":
        red = _mat("TokyoRed", (0.95, 0.18, 0.16, 1.0), emit=1.1)
        white = _mat("TokyoWhite", (0.96, 0.98, 1.0, 1.0), emit=0.6)
        _add(bpy.ops.mesh.primitive_cone_add, red, vertices=4, radius1=5.2, radius2=0.5, depth=32.0, location=(ox, oy, oz + 16.0))
        _add(bpy.ops.mesh.primitive_cube_add, white, size=1.0, scale=(4.8, 4.8, 1.6), location=(ox, oy, oz + 13.0))
        _add(bpy.ops.mesh.primitive_cylinder_add, red, vertices=10, radius=0.4, depth=7.0, location=(ox - 3.2, oy - 10.0, oz + 3.5))
        _add(bpy.ops.mesh.primitive_cylinder_add, red, vertices=10, radius=0.4, depth=7.0, location=(ox + 3.2, oy - 10.0, oz + 3.5))
        _add(bpy.ops.mesh.primitive_cube_add, red, size=1.0, scale=(9.0, 1.1, 0.9), location=(ox, oy - 10.0, oz + 7.2))
        return

    if kind == "dubai":
        glass = _mat("BurjGlass", (0.55, 0.78, 0.98, 1.0), emit=0.55)
        for i, (r, h) in enumerate([(4.6, 12.0), (3.4, 21.0), (2.4, 29.0), (1.5, 36.0), (0.8, 42.0)]):
            _add(bpy.ops.mesh.primitive_cylinder_add, glass, vertices=6, radius=r, depth=h, location=(ox + math.cos(i) * 0.6, oy + math.sin(i) * 0.6, oz + h * 0.5))
        _add(bpy.ops.mesh.primitive_cone_add, gold, vertices=8, radius1=0.5, radius2=0.05, depth=10.0, location=(ox, oy, oz + 46.0))
        return

    if kind == "london":
        stone = _mat("LondonStone", (0.76, 0.72, 0.64, 1.0), emit=0.2)
        _add(bpy.ops.mesh.primitive_cube_add, stone, size=1.0, scale=(3.6, 3.6, 24.0), location=(ox - 8.0, oy, oz + 12.0))
        _add(bpy.ops.mesh.primitive_cube_add, gold, size=1.0, scale=(3.85, 3.85, 3.4), location=(ox - 8.0, oy, oz + 20.0))
        _add(bpy.ops.mesh.primitive_cone_add, stone, vertices=4, radius1=2.7, radius2=0.1, depth=7.0, location=(ox - 8.0, oy, oz + 27.5))
        wheel = _add(bpy.ops.mesh.primitive_torus_add, _mat("EyeWhite", (0.95, 0.98, 1.0, 1.0), emit=1.5), major_radius=9.5, minor_radius=0.45, location=(ox + 8.5, oy, oz + 12.0))
        wheel.rotation_euler = (math.radians(90.0), 0.0, 0.0)
        return

    if kind == "santorini":
        white = _mat("SantoriniWhite", (0.96, 0.97, 1.0, 1.0), emit=0.2)
        blue = _mat("SantoriniBlue", (0.10, 0.36, 0.92, 1.0), emit=0.7)
        for dx, dy, r in [(-6.0, 0.0, 3.4), (0.0, 2.0, 4.4), (6.5, -1.0, 3.0)]:
            _add(bpy.ops.mesh.primitive_cube_add, white, size=1.0, scale=(r * 1.9, r * 1.9, r * 1.8), location=(ox + dx, oy + dy, oz + r * 0.9))
            _add(bpy.ops.mesh.primitive_uv_sphere_add, blue, radius=r * 0.95, location=(ox + dx, oy + dy, oz + r * 1.85))
        return

    if kind == "barcelona":
        sand = _mat("SagradaSand", (0.82, 0.62, 0.42, 1.0), emit=0.25)
        _add(bpy.ops.mesh.primitive_cube_add, sand, size=1.0, scale=(11.0, 8.0, 10.0), location=(ox, oy, oz + 5.0))
        for dx, dy, h in [(-4.0, -2.5, 22.0), (-1.4, -2.5, 25.0), (1.4, -2.5, 25.0), (4.0, -2.5, 22.0), (0.0, 2.0, 31.0)]:
            _add(bpy.ops.mesh.primitive_cone_add, sand, vertices=8, radius1=1.35, radius2=0.2, depth=h, location=(ox + dx, oy + dy, oz + h * 0.5))
            _add(bpy.ops.mesh.primitive_uv_sphere_add, gold, radius=0.65, location=(ox + dx, oy + dy, oz + h + 0.5))
        return

    if kind == "telaviv":
        glass = _mat("AzrieliGlass", (0.32, 0.62, 0.95, 1.0), emit=0.65)
        _add(bpy.ops.mesh.primitive_cylinder_add, glass, vertices=28, radius=3.2, depth=29.0, location=(ox - 6.5, oy, oz + 14.5))
        _add(bpy.ops.mesh.primitive_cylinder_add, glass, vertices=3, radius=3.4, depth=25.0, location=(ox + 0.5, oy - 3.5, oz + 12.5))
        _add(bpy.ops.mesh.primitive_cube_add, glass, size=1.0, scale=(5.4, 5.4, 21.0), location=(ox + 7.2, oy + 1.5, oz + 10.5))
        return

    if kind == "athens":
        marble = _mat("ParthenonMarble", (0.94, 0.90, 0.80, 1.0), emit=0.25)
        _add(bpy.ops.mesh.primitive_cube_add, marble, size=1.0, scale=(16.0, 9.0, 2.0), location=(ox, oy, oz + 1.0))
        for dx in (-6.5, -3.9, -1.3, 1.3, 3.9, 6.5):
            for dy in (-3.4, 3.4):
                _add(bpy.ops.mesh.primitive_cylinder_add, marble, vertices=12, radius=0.45, depth=8.0, location=(ox + dx, oy + dy, oz + 6.0))
        _add(bpy.ops.mesh.primitive_cube_add, marble, size=1.0, scale=(16.4, 9.4, 1.6), location=(ox, oy, oz + 10.8))
        return

    # New York / Generic Empire-style landmark tower
    steel = _mat("EmpireSteel", (0.58, 0.68, 0.82, 1.0), emit=0.4)
    _add(bpy.ops.mesh.primitive_cube_add, steel, size=1.0, scale=(7.5, 6.5, 15.0), location=(ox, oy, oz + 7.5))
    _add(bpy.ops.mesh.primitive_cube_add, steel, size=1.0, scale=(4.8, 4.4, 14.0), location=(ox, oy, oz + 22.0))
    _add(bpy.ops.mesh.primitive_cone_add, gold, vertices=8, radius1=0.6, radius2=0.08, depth=10.0, location=(ox, oy, oz + 34.0))
