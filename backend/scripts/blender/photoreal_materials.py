"""Architectural PBR materials, Blender 5.3 compositor & world lighting."""

from __future__ import annotations

import math
import os
import urllib.request
from pathlib import Path
from typing import Any

import bpy

SAT_CACHE_DIR = Path(__file__).resolve().parents[2] / "data" / "sat_cache"
_PROTO = "https://"

CITY_PALETTES: dict[str, dict[str, tuple[float, float, float, float]]] = {
    "paris": {"wall": (0.46, 0.41, 0.34, 1.0), "roof": (0.11, 0.14, 0.19, 1.0), "glow": (1.0, 0.72, 0.30, 1.0), "water": (0.02, 0.08, 0.16, 1.0)},
    "rome": {"wall": (0.48, 0.28, 0.18, 1.0), "roof": (0.34, 0.13, 0.07, 1.0), "glow": (1.0, 0.68, 0.26, 1.0), "water": (0.02, 0.10, 0.15, 1.0)},
    "tokyo": {"wall": (0.13, 0.15, 0.21, 1.0), "roof": (0.08, 0.09, 0.12, 1.0), "glow": (0.28, 0.78, 1.0, 1.0), "water": (0.01, 0.06, 0.14, 1.0)},
    "dubai": {"wall": (0.48, 0.42, 0.34, 1.0), "roof": (0.26, 0.24, 0.22, 1.0), "glow": (1.0, 0.78, 0.34, 1.0), "water": (0.01, 0.15, 0.26, 1.0)},
    "london": {"wall": (0.32, 0.30, 0.28, 1.0), "roof": (0.10, 0.12, 0.15, 1.0), "glow": (1.0, 0.72, 0.30, 1.0), "water": (0.02, 0.08, 0.14, 1.0)},
    "santorini": {"wall": (0.72, 0.72, 0.70, 1.0), "roof": (0.62, 0.64, 0.68, 1.0), "glow": (1.0, 0.80, 0.42, 1.0), "water": (0.01, 0.14, 0.34, 1.0)},
    "athens": {"wall": (0.54, 0.49, 0.39, 1.0), "roof": (0.38, 0.17, 0.10, 1.0), "glow": (1.0, 0.74, 0.32, 1.0), "water": (0.01, 0.12, 0.28, 1.0)},
    "barcelona": {"wall": (0.52, 0.36, 0.24, 1.0), "roof": (0.36, 0.16, 0.09, 1.0), "glow": (1.0, 0.72, 0.30, 1.0), "water": (0.01, 0.13, 0.28, 1.0)},
    "telaviv": {"wall": (0.54, 0.51, 0.46, 1.0), "roof": (0.30, 0.29, 0.27, 1.0), "glow": (1.0, 0.76, 0.34, 1.0), "water": (0.01, 0.16, 0.30, 1.0)},
    "newyork": {"wall": (0.20, 0.20, 0.22, 1.0), "roof": (0.10, 0.11, 0.13, 1.0), "glow": (1.0, 0.76, 0.32, 1.0), "water": (0.02, 0.07, 0.15, 1.0)},
}


def fetch_satellite_image(
    lat: float | None, lon: float | None, radius_m: float = 1640.0, size: int = 2048
) -> bpy.types.Image | None:
    """Download & cache a high-res aerial satellite image (ESRI World Imagery) with 1024px fallback."""
    if lat is None or lon is None:
        return None
    SAT_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    dlat = radius_m / 110540.0
    dlon = radius_m / max(15000.0, 111320.0 * math.cos(math.radians(lat)))
    bbox = f"{lon - dlon:.6f},{lat - dlat:.6f},{lon + dlon:.6f},{lat + dlat:.6f}"
    custom_tpl = os.getenv("SATELLITE_EXPORT_URL", "").strip()
    host = "server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export"

    # Try requested resolution first, then fast 1024px fallback so satellite projection never drops out
    sizes_to_try = [size] if size <= 1024 else [size, 1024]
    chosen_file: Path | None = None
    for req_size in sizes_to_try:
        cache_file = SAT_CACHE_DIR / f"sat_{lat:.4f}_{lon:.4f}_{int(radius_m)}_{req_size}.jpg"
        if cache_file.is_file() and cache_file.stat().st_size >= 4096:
            chosen_file = cache_file
            break
        url = (
            custom_tpl.format(bbox=bbox, lat=lat, lon=lon)
            if custom_tpl
            else f"{_PROTO}{host}?bbox={bbox}&bboxSR=4326&size={req_size},{req_size}&imageSR=4326&format=jpg&f=image"
        )
        req_timeout = 18 if req_size >= 2048 else 12
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "WanderlustBlenderTour/2.0"})
            with urllib.request.urlopen(req, timeout=req_timeout) as resp:
                data = resp.read()
            if len(data) >= 4096:
                cache_file.write_bytes(data)
                chosen_file = cache_file
                break
        except (OSError, ValueError):
            continue

    if chosen_file is None:
        legacy_file = SAT_CACHE_DIR / f"sat_{lat:.4f}_{lon:.4f}.jpg"
        if legacy_file.is_file() and legacy_file.stat().st_size >= 4096:
            chosen_file = legacy_file

    if chosen_file is not None and chosen_file.is_file():
        try:
            img = bpy.data.images.load(str(chosen_file), check_existing=True)
            img.pack()
            return img
        except (OSError, RuntimeError, ValueError):
            return None
    return None


def make_pbr_mat(
    name: str,
    color: tuple[float, float, float, float],
    roughness: float = 0.65,
    metallic: float = 0.0,
    noise_scale: float = 8.0,
    noise_var: float = 0.12,
    bump_strength: float = 0.14,
    coat: float = 0.0,
    emission: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
    use_ao: bool = True,
) -> bpy.types.Material:
    """Create a realistic weathered PBR material with subtle noise, bump & AO."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if not bsdf:
        return mat

    tex = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.6
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])

    dark = (color[0] * (1.0 - noise_var), color[1] * (1.0 - noise_var), color[2] * (1.0 - noise_var), 1.0)
    light = (min(1.0, color[0] * (1.0 + noise_var)), min(1.0, color[1] * (1.0 + noise_var)), min(1.0, color[2] * (1.0 + noise_var)), 1.0)
    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs[6].default_value = dark
    mix_col.inputs[7].default_value = light
    nt.links.new(noise.outputs["Fac"], mix_col.inputs[0])

    col_out = mix_col.outputs[2]
    if use_ao:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 4
        ao.inputs["Distance"].default_value = 2.8
        ao_mul = nt.nodes.new("ShaderNodeMix")
        ao_mul.data_type = "RGBA"
        ao_mul.blend_type = "MULTIPLY"
        ao_mul.inputs[0].default_value = 0.55
        nt.links.new(col_out, ao_mul.inputs[6])
        nt.links.new(ao.outputs["Color"], ao_mul.inputs[7])
        col_out = ao_mul.outputs[2]
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = max(0.04, roughness - 0.1)
    rmap.inputs["To Max"].default_value = min(0.98, roughness + 0.12)
    nt.links.new(noise.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = metallic
    if coat > 0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if bump_strength > 0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.08
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    if emission and emission_strength > 0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_water_material(name: str, color: tuple[float, float, float, float]) -> bpy.types.Material:
    """Create a realistic dark reflective multi-scale rippled ocean shader."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if not bsdf:
        return mat
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Metallic"].default_value = 0.08
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.333
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
    tex = nt.nodes.new("ShaderNodeTexCoord")
    swell = nt.nodes.new("ShaderNodeTexNoise")
    swell.inputs["Scale"].default_value = 0.08
    swell.inputs["Detail"].default_value = 6.0
    swell.inputs["Roughness"].default_value = 0.55
    ripple = nt.nodes.new("ShaderNodeTexNoise")
    ripple.inputs["Scale"].default_value = 1.4
    ripple.inputs["Detail"].default_value = 10.0
    ripple.inputs["Roughness"].default_value = 0.62
    add_n = nt.nodes.new("ShaderNodeMath")
    add_n.operation = "MULTIPLY_ADD"
    add_n.inputs[1].default_value = 0.35
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.25
    nt.links.new(tex.outputs["Object"], swell.inputs["Vector"])
    nt.links.new(tex.outputs["Object"], ripple.inputs["Vector"])
    nt.links.new(ripple.outputs["Fac"], add_n.inputs[0])
    nt.links.new(swell.outputs["Fac"], add_n.inputs[2])
    nt.links.new(add_n.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_satellite_surface_material(
    name: str,
    sat_image: bpy.types.Image | None,
    value_scale: float = 0.85,
    fallback_color: tuple[float, float, float, float] = (0.20, 0.21, 0.23, 1.0),
) -> bpy.types.Material:
    """Project real satellite imagery if available, else procedural urban avenue paving."""
    if sat_image is None:
        return make_pbr_mat(name, fallback_color, roughness=0.80, noise_scale=0.55, noise_var=0.20, bump_strength=0.18)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if not bsdf:
        return mat
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = sat_image
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Value"].default_value = value_scale
    hsv.inputs["Saturation"].default_value = 1.08
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.26
    bump.inputs["Distance"].default_value = 0.12
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.78
    return mat


def _build_facade_material(
    name: str,
    wall_col: tuple[float, float, float, float],
    win_glow: tuple[float, float, float, float],
    scale: float,
    mortar: float,
    brick_w: float,
    row_h: float,
    lit_ratio: float,
    emit_strength: float,
    metallic_wall: float,
) -> bpy.types.Material:
    """v4 architectural facade: matte AO stone + dark glossy glass + multi-temp lit rooms."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if not bsdf:
        return mat

    uv = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = scale
    brick.inputs["Mortar Size"].default_value = mortar
    brick.inputs["Mortar Smooth"].default_value = 0.02
    brick.inputs["Brick Width"].default_value = brick_w
    brick.inputs["Row Height"].default_value = row_h
    brick.inputs["Color1"].default_value = (0.015, 0.028, 0.055, 1.0)
    brick.inputs["Color2"].default_value = (0.04, 0.075, 0.125, 1.0)
    brick.inputs["Mortar"].default_value = wall_col
    nt.links.new(uv.outputs["UV"], brick.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.6
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(uv.outputs["Object"], noise.inputs["Vector"])

    wall_var = nt.nodes.new("ShaderNodeMix")
    wall_var.data_type = "RGBA"
    wall_var.blend_type = "MULTIPLY"
    wall_var.inputs[0].default_value = 0.18
    nt.links.new(brick.outputs["Color"], wall_var.inputs[6])
    nt.links.new(noise.outputs["Fac"], wall_var.inputs[7])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 4
    ao.inputs["Distance"].default_value = 3.6
    ao_mul = nt.nodes.new("ShaderNodeMix")
    ao_mul.data_type = "RGBA"
    ao_mul.blend_type = "MULTIPLY"
    ao_mul.inputs[0].default_value = 0.68
    nt.links.new(wall_var.outputs[2], ao_mul.inputs[6])
    nt.links.new(ao.outputs["Color"], ao_mul.inputs[7])
    nt.links.new(ao_mul.outputs[2], bsdf.inputs["Base Color"])

    r_ramp = nt.nodes.new("ShaderNodeValToRGB")
    r_ramp.color_ramp.elements[0].position = 0.05
    r_ramp.color_ramp.elements[0].color = (0.05, 0.05, 0.05, 1.0)
    r_ramp.color_ramp.elements[1].position = 0.42
    r_ramp.color_ramp.elements[1].color = (0.84, 0.84, 0.84, 1.0)
    nt.links.new(brick.outputs["Fac"], r_ramp.inputs["Fac"])
    nt.links.new(r_ramp.outputs["Color"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.50
    bump.inputs["Distance"].default_value = 0.18
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = metallic_wall
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.35

    if emit_strength > 0 and "Emission Color" in bsdf.inputs:
        win_mask = nt.nodes.new("ShaderNodeMath")
        win_mask.operation = "LESS_THAN"
        win_mask.inputs[1].default_value = 0.15
        nt.links.new(brick.outputs["Fac"], win_mask.inputs[0])

        lit_noise = nt.nodes.new("ShaderNodeTexVoronoi")
        lit_noise.inputs["Scale"].default_value = scale * 1.4
        lit_noise.inputs["Randomness"].default_value = 0.12
        nt.links.new(uv.outputs["UV"], lit_noise.inputs["Vector"])

        lit_thresh = nt.nodes.new("ShaderNodeMath")
        lit_thresh.operation = "LESS_THAN"
        lit_thresh.inputs[1].default_value = lit_ratio
        nt.links.new(lit_noise.outputs["Color"], lit_thresh.inputs[0])

        temp_noise = nt.nodes.new("ShaderNodeTexVoronoi")
        temp_noise.inputs["Scale"].default_value = scale * 0.9
        temp_noise.inputs["Randomness"].default_value = 0.25
        nt.links.new(uv.outputs["UV"], temp_noise.inputs["Vector"])
        temp_ramp = nt.nodes.new("ShaderNodeValToRGB")
        temp_ramp.color_ramp.elements[0].position = 0.18
        temp_ramp.color_ramp.elements[0].color = (0.72, 0.86, 1.0, 1.0)
        e_mid = temp_ramp.color_ramp.elements.new(0.45)
        e_mid.color = (1.0, 0.88, 0.62, 1.0)
        temp_ramp.color_ramp.elements[-1].position = 0.82
        temp_ramp.color_ramp.elements[-1].color = win_glow
        nt.links.new(temp_noise.outputs["Distance"], temp_ramp.inputs["Fac"])

        lit_mul = nt.nodes.new("ShaderNodeMath")
        lit_mul.operation = "MULTIPLY"
        nt.links.new(win_mask.outputs["Value"], lit_mul.inputs[0])
        nt.links.new(lit_thresh.outputs["Value"], lit_mul.inputs[1])

        emit_mul = nt.nodes.new("ShaderNodeMath")
        emit_mul.operation = "MULTIPLY"
        emit_mul.inputs[1].default_value = emit_strength
        nt.links.new(lit_mul.outputs["Value"], emit_mul.inputs[0])

        nt.links.new(temp_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        nt.links.new(emit_mul.outputs["Value"], bsdf.inputs["Emission Strength"])
    return mat


def create_city_building_slots(
    kind: str, sat_image: bpy.types.Image | None, lighting: str = "golden_hour"
) -> list[bpy.types.Material]:
    """Return 4 architectural slots: [0] Roof, [1] Glass Tower, [2] Classic Stone, [3] Boutique Lit."""
    pal = CITY_PALETTES.get(kind, {"wall": (0.48, 0.44, 0.38, 1.0), "roof": (0.18, 0.16, 0.15, 1.0), "glow": (1.0, 0.74, 0.32, 1.0)})
    is_night = lighting == "night"
    roof_mat = make_pbr_mat(f"Roof_{kind}", pal["roof"], roughness=0.86, noise_scale=0.9, noise_var=0.18, bump_strength=0.22)
    glass_tower = _build_facade_material(
        f"GlassTower_{kind}", (0.08, 0.12, 0.18, 1.0), (0.85, 0.92, 1.0, 1.0),
        scale=1.0, mortar=0.055, brick_w=0.50, row_h=0.45,
        lit_ratio=0.38 if is_night else 0.22, emit_strength=3.6 if is_night else 1.4, metallic_wall=0.68,
    )
    stone_facade = _build_facade_material(
        f"UrbanFacade_{kind}", pal["wall"], pal["glow"],
        scale=1.0, mortar=0.085, brick_w=0.52, row_h=0.52,
        lit_ratio=0.44 if is_night else 0.26, emit_strength=4.2 if is_night else 1.8, metallic_wall=0.04,
    )
    warm_accent = _build_facade_material(
        f"BoutiqueFacade_{kind}",
        (pal["wall"][0] * 0.78, pal["wall"][1] * 0.74, pal["wall"][2] * 0.70, 1.0),
        pal["glow"],
        scale=1.0, mortar=0.075, brick_w=0.46, row_h=0.46,
        lit_ratio=0.52 if is_night else 0.32, emit_strength=4.8 if is_night else 2.2, metallic_wall=0.06,
    )
    return [roof_mat, glass_tower, stone_facade, warm_accent]


def setup_compositor_mist_and_glare(scene: Any, lighting: str) -> None:
    """Configure AgX filmic grading & Blender 5.3 native compositing_node_group Fog Glow."""
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - High Contrast"
    except (TypeError, ValueError):
        scene.view_settings.view_transform = "Filmic"
        scene.view_settings.look = "High Contrast"
    scene.view_settings.exposure = -1.65 if lighting != "night" else 0.20

    if not hasattr(scene, "compositing_node_group"):
        return
    ng = bpy.data.node_groups.new("TourCompositor", "CompositorNodeTree")
    scene.compositing_node_group = ng
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = ng.nodes.new("CompositorNodeRLayers")
    glare = ng.nodes.new("CompositorNodeGlare")
    out = ng.nodes.new("NodeGroupOutput")
    if "Type" in glare.inputs:
        glare.inputs["Type"].default_value = "Fog Glow"
    if "Quality" in glare.inputs:
        glare.inputs["Quality"].default_value = "Medium"
    if "Threshold" in glare.inputs:
        glare.inputs["Threshold"].default_value = 1.65
    if "Strength" in glare.inputs:
        glare.inputs["Strength"].default_value = 0.28 if lighting != "night" else 0.55
    if "Size" in glare.inputs:
        glare.inputs["Size"].default_value = 0.65

    ng.links.new(rl.outputs["Image"], glare.inputs["Image"])
    ng.links.new(glare.outputs["Image"], out.inputs["Image"])
