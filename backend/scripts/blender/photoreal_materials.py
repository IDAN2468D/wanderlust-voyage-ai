"""Photorealistic CG-Geek-style materials, satellite imagery & compositor for Blender 5.3."""

from __future__ import annotations

import math
import os
import urllib.request
from pathlib import Path
from typing import Any

import bpy

from blender_landmarks import CITY_PALETTES

SAT_CACHE_DIR = Path(__file__).resolve().parents[2] / "data" / "sat_cache"
_PROTO = "https://"


def fetch_satellite_image(
    lat: float | None, lon: float | None, radius_m: float = 580.0
) -> bpy.types.Image | None:
    """Download & cache a 1024x1024 real aerial satellite image (ESRI World Imagery, free)."""
    if lat is None or lon is None:
        return None
    SAT_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file = SAT_CACHE_DIR / f"sat_{lat:.4f}_{lon:.4f}.jpg"

    if not cache_file.is_file() or cache_file.stat().st_size < 4096:
        dlat = radius_m / 110540.0
        dlon = radius_m / max(15000.0, 111320.0 * math.cos(math.radians(lat)))
        bbox = f"{lon - dlon:.6f},{lat - dlat:.6f},{lon + dlon:.6f},{lat + dlat:.6f}"
        custom_tpl = os.getenv("SATELLITE_EXPORT_URL", "").strip()
        if custom_tpl:
            url = custom_tpl.format(bbox=bbox, lat=lat, lon=lon)
        else:
            host = "server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export"
            url = f"{_PROTO}{host}?bbox={bbox}&bboxSR=4326&size=1024,1024&imageSR=4326&format=jpg&f=image"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "WanderlustBlenderTour/1.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = resp.read()
            if len(data) > 4096:
                cache_file.write_bytes(data)
        except Exception:
            return None

    if cache_file.is_file():
        try:
            img = bpy.data.images.load(str(cache_file), check_existing=True)
            img.pack()
            return img
        except Exception:
            return None
    return None


def make_satellite_surface_material(
    name: str, sat_image: bpy.types.Image | None, value_scale: float = 0.85
) -> bpy.types.Material:
    """Project real satellite imagery onto ground or rooftops with subtle bump."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if not bsdf:
        return mat

    bsdf.inputs["Roughness"].default_value = 0.82
    bsdf.inputs["Metallic"].default_value = 0.05
    if sat_image is None:
        bsdf.inputs["Base Color"].default_value = (0.14, 0.16, 0.20, 1.0)
        return mat

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = sat_image
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Value"].default_value = value_scale
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18

    nt.links.new(tex.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_facade_material(
    name: str,
    wall_col: tuple[float, float, float, float],
    win_col: tuple[float, float, float, float],
    scale: float,
    emit_strength: float,
    metallic: float,
) -> bpy.types.Material:
    """CG-Geek-style facade shader: Brick windows -> Roughness ColorRamp + Bump + Emission."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if not bsdf:
        return mat

    uv = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Scale"].default_value = scale
    brick.inputs["Mortar Size"].default_value = 0.18
    brick.inputs["Brick Width"].default_value = 0.45
    brick.inputs["Row Height"].default_value = 0.35
    brick.inputs["Color1"].default_value = win_col
    brick.inputs["Color2"].default_value = (0.04, 0.07, 0.12, 1.0)
    brick.inputs["Mortar"].default_value = wall_col

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[0].color = (0.08, 0.08, 0.08, 1.0)  # Reflective glass
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (0.78, 0.78, 0.78, 1.0)  # Matte stone/concrete

    bump = nt.nodes.new("ShaderNodeBump")
    bump.invert = True
    bump.inputs["Strength"].default_value = 0.28

    nt.links.new(uv.outputs["UV"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(brick.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = metallic

    if emit_strength > 0 and "Emission Color" in bsdf.inputs:
        nt.links.new(brick.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def create_city_building_slots(
    kind: str, sat_image: bpy.types.Image | None
) -> list[bpy.types.Material]:
    """Return 4 material slots: [0]=Satellite Roof, [1]=Glass Tower, [2]=Urban Facade, [3]=Night Lit."""
    pal = CITY_PALETTES.get(kind, {"wall": (0.42, 0.46, 0.54, 1.0), "glow": (1.0, 0.80, 0.42, 1.0)})
    return [
        make_satellite_surface_material(f"RoofSat_{kind}", sat_image, value_scale=0.82),
        _build_facade_material(f"GlassTower_{kind}", (0.12, 0.18, 0.28, 1.0), (0.35, 0.68, 0.95, 1.0), 1.6, 0.45, 0.65),
        _build_facade_material(f"UrbanFacade_{kind}", pal["wall"], pal["glow"], 1.25, 0.25, 0.18),
        _build_facade_material(f"NightFacade_{kind}", (0.10, 0.12, 0.18, 1.0), pal["glow"], 1.4, 1.85, 0.25),
    ]


def setup_compositor_mist_and_glare(scene: Any, lighting: str) -> None:
    """Enable Mist Pass, atmospheric haze, Fog Glow glare, and High Contrast AgX/Filmic."""
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - High Contrast"
    except (TypeError, ValueError):
        scene.view_settings.view_transform = "Filmic"
        scene.view_settings.look = "High Contrast"
    scene.view_settings.exposure = 0.25 if lighting != "night" else 0.1

    if scene.world and hasattr(scene.world, "mist_settings"):
        scene.world.mist_settings.start = 55.0
        scene.world.mist_settings.depth = 260.0
        scene.world.mist_settings.falloff = "QUADRATIC"
    if hasattr(bpy.context.view_layer, "use_pass_mist"):
        bpy.context.view_layer.use_pass_mist = True

    scene.use_nodes = True
    nt = getattr(scene, "node_tree", None)
    if not nt:
        return
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    comp = nt.nodes.new("CompositorNodeComposite")

    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "MEDIUM"
    glare.threshold = 1.15
    glare.mix = -0.35

    if "Mist" in rl.outputs:
        ramp = nt.nodes.new("CompositorNodeValToRGB")
        ramp.color_ramp.interpolation = "B_SPLINE"
        ramp.color_ramp.elements[1].color = (0.48, 0.48, 0.48, 1.0)
        mix = nt.nodes.new("CompositorNodeMixRGB")
        mix.inputs[2].default_value = (0.62, 0.46, 0.36, 1.0) if lighting != "night" else (0.04, 0.08, 0.16, 1.0)
        nt.links.new(rl.outputs["Mist"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Image"], mix.inputs["Fac"])
        nt.links.new(rl.outputs["Image"], mix.inputs[1])
        nt.links.new(mix.outputs["Image"], glare.inputs["Image"])
    else:
        nt.links.new(rl.outputs["Image"], glare.inputs["Image"])

    nt.links.new(glare.outputs["Image"], comp.inputs["Image"])
