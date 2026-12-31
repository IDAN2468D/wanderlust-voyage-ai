"""Headless Blender 5.3 Cinematic 3D City Tour Renderer (RTX 5060 optimized).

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
            bg.inputs[0].default_value = (0.010, 0.018, 0.048, 1.0)
            bg.inputs[1].default_value = 0.65
        else:
            try:
                sky = nt.nodes.new("ShaderNodeTexSky")
                for stype in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "HOSEK_WILKIE"):
                    try:
                        sky.sky_type = stype
                        break
                    except TypeError:
                        continue
                if hasattr(sky, "sun_disc"):
                    sky.sun_disc = False
                if hasattr(sky, "sun_elevation"):
                    sky.sun_elevation = math.radians(10.5)
                if hasattr(sky, "sun_rotation"):
                    sky.sun_rotation = math.radians(128.0)
                if hasattr(sky, "air_density"):
                    sky.air_density = 1.6
                if hasattr(sky, "dust_density"):
                    sky.dust_density = 2.2
                if hasattr(sky, "ozone_density"):
                    sky.ozone_density = 2.0
                # Subtle procedural golden sunset clouds mixed into sky horizon
                tc = nt.nodes.new("ShaderNodeTexCoord")
                mp = nt.nodes.new("ShaderNodeMapping")
                mp.inputs["Scale"].default_value = (1.6, 1.6, 9.0)
                cn = nt.nodes.new("ShaderNodeTexNoise")
                cn.inputs["Scale"].default_value = 3.2
                cn.inputs["Detail"].default_value = 7.0
                cn.inputs["Roughness"].default_value = 0.62
                cr = nt.nodes.new("ShaderNodeValToRGB")
                cr.color_ramp.elements[0].position = 0.50
                cr.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
                cr.color_ramp.elements[1].position = 0.78
                cr.color_ramp.elements[1].color = (0.55, 0.55, 0.55, 1.0)
                mx = nt.nodes.new("ShaderNodeMix")
                mx.data_type = "RGBA"
                mx.inputs[7].default_value = (1.0, 0.62, 0.36, 1.0)
                nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
                nt.links.new(mp.outputs["Vector"], cn.inputs["Vector"])
                nt.links.new(cn.outputs["Fac"], cr.inputs["Fac"])
                nt.links.new(cr.outputs["Color"], mx.inputs[0])
                nt.links.new(sky.outputs["Color"], mx.inputs[6])
                nt.links.new(mx.outputs[2], bg.inputs["Color"])
                bg.inputs[1].default_value = 0.42
            except (AttributeError, RuntimeError, TypeError):
                bg.inputs[0].default_value = (0.14, 0.09, 0.16, 1.0)
                bg.inputs[1].default_value = 0.8

    # Warm raking golden-hour sun aligned with sky elevation for long architectural shadows
    bpy.ops.object.light_add(type="SUN", location=(65.0, -70.0, 90.0))
    sun = bpy.context.active_object
    sun.name = "KeySun"
    sun.data.energy = 4.4 if lighting != "night" else 0.75
    sun.data.color = (1.0, 0.72, 0.40) if lighting != "night" else (0.48, 0.66, 1.0)
    if hasattr(sun.data, "angle"):
        sun.data.angle = math.radians(2.2)
    sun.rotation_euler = (math.radians(78.0), math.radians(6.0), math.radians(52.0))


def _smooth_object_fcurves(obj: Any) -> None:
    """Apply smooth AUTO_CLAMPED Bezier handles (compatible with Blender 4.x & 5.3)."""
    anim = getattr(obj, "animation_data", None)
    action = getattr(anim, "action", None)
    if not action:
        return
    fcurves = list(getattr(action, "fcurves", []) or [])
    for layer in getattr(action, "layers", []) or []:
        for strip in getattr(layer, "strips", []) or []:
            for bag in getattr(strip, "channelbags", []) or []:
                fcurves.extend(getattr(bag, "fcurves", []) or [])
    for fc in fcurves:
        for kp in getattr(fc, "keyframe_points", []) or []:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"


def setup_camera_animation(centers: list[Vector], total_frames: int) -> None:
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(centers[0].x, centers[0].y, 12.0))
    target = bpy.context.active_object
    target.name = "CameraTarget"

    bpy.ops.object.camera_add(location=(centers[0].x - 44.0, centers[0].y - 86.0, 36.0))
    cam = bpy.context.active_object
    cam.name = "TourCamera"
    cam.data.lens = 32.0
    cam.data.clip_end = 15000.0
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = target
    cam.data.dof.aperture_fstop = 8.0
    bpy.context.scene.camera = cam

    track = cam.constraints.new(type="TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    # Smooth 5-point circular drone arc (~54 deg sweep) anchored at ground level (z=0), NOT flight-arc center.z
    arc_steps = [
        (0.00, -27.0, 104.0, 44.0, 11.0),
        (0.25, -13.5, 94.0, 38.0, 12.0),
        (0.50, 0.0, 88.0, 34.0, 13.0),
        (0.75, 13.5, 92.0, 36.0, 12.5),
        (1.00, 27.0, 98.0, 40.0, 11.5),
    ]
    n = max(1, len(centers))
    seg = total_frames / n
    for idx, center in enumerate(centers):
        for t_frac, ang_deg, rad, alt, tgt_z in arc_steps:
            frame = max(1, int(round((idx + t_frac) * seg)))
            ang = math.radians(ang_deg)
            cam.location = Vector((center.x + math.sin(ang) * rad, center.y - math.cos(ang) * rad, alt))
            cam.keyframe_insert(data_path="location", frame=frame)
            target.location = Vector((center.x, center.y, tgt_z))
            target.keyframe_insert(data_path="location", frame=frame)

    _smooth_object_fcurves(cam)
    _smooth_object_fcurves(target)


def _configure_cycles_optix(scene: Any, profile: dict[str, Any], samples: int) -> None:
    scene.render.engine = "CYCLES"
    scene.cycles.samples = min(samples, 24)
    scene.cycles.use_adaptive_sampling = bool(profile.get("adaptive_sampling", True))
    scene.cycles.adaptive_threshold = float(profile.get("adaptive_threshold", 0.05))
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
        if hasattr(scene, "eevee"):
            if hasattr(scene.eevee, "taa_render_samples"):
                scene.eevee.taa_render_samples = samples
            if hasattr(scene.eevee, "use_raytracing"):
                scene.eevee.use_raytracing = True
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
    lighting = str(plan.get("lighting", "golden_hour"))

    clear_scene()
    setup_world_and_lights(lighting)

    materials = {
        "accent": make_material("AccentMat", (1.0, 0.72, 0.25, 1.0), 0.18, 0.6, (1.0, 0.72, 0.28, 1.0), 6.5),
        "text": make_material("TextMat", (0.98, 0.96, 0.92, 1.0), 0.22, 0.45, (1.0, 0.95, 0.85, 1.0), 1.4),
    }

    stops = plan.get("stops", [])
    centers: list[Vector] = []
    spacing = 340.0
    for idx, stop in enumerate(stops):
        slug = stop.get("slug", f"stop_{idx}")
        buildings = geo.get(slug, [])
        origin = (idx * spacing, math.sin(idx * 0.9) * 34.0, 0.0)
        sat_img = fetch_satellite_image(stop.get("lat"), stop.get("lon"))
        centers.append(build_city_cluster(stop, buildings, origin, materials, sat_image=sat_img, lighting=lighting))

    for idx in range(len(centers) - 1):
        build_flight_arc(centers[idx], centers[idx + 1], 68.0, materials["accent"], idx)

    total_frames = configure_render(plan, args.out)
    setup_compositor_mist_and_glare(bpy.context.scene, lighting)
    setup_camera_animation(centers, total_frames)
    bpy.ops.render.render(animation=True)
    print(f"RENDER_DONE: {args.out} ({total_frames} frames)")


if __name__ == "__main__":
    main()
