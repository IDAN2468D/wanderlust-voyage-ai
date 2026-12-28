"""Headless Blender 5.3 3D City Tour Renderer (RTX 5060 optimized).

Usage:
  blender --background --factory-startup --threads 8 \
    --python render_city_tour.py -- --plan plan.json --geo geo.json --out out.mp4
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector

SCRIPT_DIR = str(Path(__file__).resolve().parent)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from city_geometry_builder import build_city_cluster, build_flight_arc, make_material
from photoreal_materials import fetch_satellite_image, setup_compositor_mist_and_glare


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render 3D city tour MP4.")
    parser.add_argument("--plan", required=True, help="Path to TourVideoPlan JSON")
    parser.add_argument("--geo", required=True, help="Path to city geometry JSON")
    parser.add_argument("--out", required=True, help="Output MP4 file path")
    return parser.parse_args(argv)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_world_and_lights(lighting: str) -> None:
    world = bpy.data.worlds.new("TourWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    if bg:
        if lighting == "night":
            bg.inputs[0].default_value = (0.012, 0.022, 0.055, 1.0)
            bg.inputs[1].default_value = 0.75
        else:
            # Golden-hour procedural sky (Blender 5.3 MULTIPLE_SCATTERING / legacy NISHITA)
            try:
                sky = nt.nodes.new("ShaderNodeTexSky")
                for stype in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
                    try:
                        sky.sky_type = stype
                        break
                    except TypeError:
                        continue
                if hasattr(sky, "sun_elevation"):
                    sky.sun_elevation = math.radians(11.0)
                if hasattr(sky, "sun_rotation"):
                    sky.sun_rotation = math.radians(38.0)
                if hasattr(sky, "altitude"):
                    sky.altitude = 120.0
                nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
                bg.inputs[1].default_value = 0.45
            except (AttributeError, RuntimeError, TypeError):
                bg.inputs[0].default_value = (0.14, 0.10, 0.22, 1.0)
                bg.inputs[1].default_value = 1.0

    # Warm golden-hour key sun + cool rim light
    bpy.ops.object.light_add(type="SUN", location=(60.0, -80.0, 120.0))
    sun = bpy.context.active_object
    sun.data.energy = 3.6 if lighting != "night" else 1.5
    sun.data.color = (1.0, 0.84, 0.64)
    sun.rotation_euler = (math.radians(56.0), math.radians(15.0), math.radians(-30.0))

    bpy.ops.object.light_add(type="AREA", location=(-40.0, 90.0, 80.0))
    fill = bpy.context.active_object
    fill.data.energy = 1400.0
    fill.data.size = 60.0
    fill.data.color = (0.45, 0.72, 1.0)


def setup_camera_animation(
    centers: list[Vector], total_frames: int
) -> None:
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=centers[0])
    target = bpy.context.active_object
    target.name = "CameraTarget"

    bpy.ops.object.camera_add(location=centers[0] + Vector((0.0, -75.0, 38.0)))
    cam = bpy.context.active_object
    cam.name = "TourCamera"
    cam.data.lens = 35.0
    cam.data.clip_end = 1500.0
    bpy.context.scene.camera = cam

    track = cam.constraints.new(type="TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    n = max(1, len(centers))
    seg = total_frames / n
    for idx, center in enumerate(centers):
        f_start = int(idx * seg) + 1
        f_mid = int((idx + 0.5) * seg)
        f_end = int((idx + 1.0) * seg)

        # Glide target onto the city center
        target.location = center
        target.keyframe_insert(data_path="location", frame=f_start)
        target.keyframe_insert(data_path="location", frame=f_end)

        # Cinematic sweeping orbit per city
        cam.location = center + Vector((-42.0, -72.0, 34.0))
        cam.keyframe_insert(data_path="location", frame=f_start)

        cam.location = center + Vector((0.0, -64.0, 26.0))
        cam.keyframe_insert(data_path="location", frame=f_mid)

        cam.location = center + Vector((42.0, -72.0, 38.0))
        cam.keyframe_insert(data_path="location", frame=f_end)


def _configure_cycles_optix(scene: Any, profile: dict[str, Any], samples: int) -> None:
    scene.render.engine = "CYCLES"
    # Fast RTX OptiX preset: 16 denoised samples + 4 bounces gives photoreal Cycles in ~45-60s
    scene.cycles.samples = min(samples, 16)
    scene.cycles.use_adaptive_sampling = bool(profile.get("adaptive_sampling", True))
    scene.cycles.adaptive_threshold = max(float(profile.get("adaptive_threshold", 0.05)), 0.08)
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 2
    scene.cycles.volume_bounces = 0
    scene.cycles.transparent_max_bounces = 4
    scene.render.use_persistent_data = bool(profile.get("use_persistent_data", True))
    dev_type = str(profile.get("device", "OPTIX"))
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = dev_type
        prefs.get_devices()
        for dev in getattr(prefs, "devices", ()):
            dev.use = getattr(dev, "type", "") == dev_type
        scene.cycles.device = "GPU"
        scene.cycles.denoiser = str(profile.get("denoiser", "OPTIX"))
    except (KeyError, AttributeError, TypeError, RuntimeError, ValueError):
        scene.cycles.device = "CPU"
        scene.cycles.denoiser = "OPENIMAGEDENOISE"


def configure_render(plan: dict[str, Any], out_path: str) -> int:
    scene = bpy.context.scene
    profile = plan.get("profile_config", {})
    width, height = int(profile.get("width", 1280)), int(profile.get("height", 720))
    fps, samples = int(profile.get("fps", 24)), int(profile.get("samples", 16))
    is_cycles = profile.get("engine") == "CYCLES"
    raw_frames = max(48, fps * int(plan.get("duration_sec", 15)))
    total_frames = min(raw_frames, 144) if is_cycles else min(raw_frames, 240)
    res_pct = 75 if is_cycles else 100
    if is_cycles:
        _configure_cycles_optix(scene, profile, samples)
    else:
        scene.render.engine = "BLENDER_EEVEE"
        if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = samples
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = width, height, res_pct
    scene.render.fps, scene.frame_start, scene.frame_end = fps, 1, total_frames
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    scene.render.filepath = os.path.abspath(out_path)
    img = scene.render.image_settings
    if hasattr(img, "media_type"):
        img.media_type = "VIDEO"
    else:
        img.file_format = "FFMPEG"
    scene.render.ffmpeg.format, scene.render.ffmpeg.codec = "MPEG4", "H264"
    scene.render.ffmpeg.constant_rate_factor, scene.render.ffmpeg.ffmpeg_preset = "MEDIUM", "GOOD"
    return total_frames


def main() -> None:
    args = parse_args()
    plan = json.loads(Path(args.plan).read_text(encoding="utf-8-sig"))
    geo = json.loads(Path(args.geo).read_text(encoding="utf-8-sig"))

    clear_scene()
    setup_world_and_lights(plan.get("lighting", "golden_hour"))

    materials = {
        "ground": make_material("GroundMat", (0.06, 0.08, 0.12, 1.0), 0.75, 0.1),
        "building": make_material("BuildingMat", (0.24, 0.30, 0.42, 1.0), 0.35, 0.4),
        "accent": make_material(
            "AccentMat", (0.1, 0.75, 1.0, 1.0), 0.2, 0.2, (0.1, 0.75, 1.0, 1.0), 4.5
        ),
        "beacon": make_material(
            "BeaconMat", (1.0, 0.55, 0.15, 1.0), 0.2, 0.3, (1.0, 0.62, 0.18, 1.0), 6.0
        ),
        "text": make_material(
            "TextMat", (1.0, 1.0, 1.0, 1.0), 0.2, 0.0, (0.95, 0.97, 1.0, 1.0), 2.5
        ),
    }

    stops = plan.get("stops", [])
    centers: list[Vector] = []
    spacing = 135.0
    for idx, stop in enumerate(stops):
        slug = stop.get("slug", f"stop_{idx}")
        buildings = geo.get(slug, [])
        origin = (idx * spacing, math.sin(idx * 0.9) * 28.0, 0.0)
        sat_img = fetch_satellite_image(stop.get("lat"), stop.get("lon"))
        centers.append(build_city_cluster(stop, buildings, origin, materials, sat_image=sat_img))

    for idx in range(len(centers) - 1):
        build_flight_arc(centers[idx], centers[idx + 1], 42.0, materials["accent"], idx)

    total_frames = configure_render(plan, args.out)
    setup_compositor_mist_and_glare(bpy.context.scene, plan.get("lighting", "golden_hour"))
    setup_camera_animation(centers, total_frames)
    bpy.ops.render.render(animation=True)
    print(f"RENDER_DONE: {args.out} ({total_frames} frames)")


if __name__ == "__main__":
    main()
