"""Static, Zero-RCE Blender 5.3 Analytical Hotel 3D Twin Turntable Renderer.

Consumes a Pydantic-validated HotelTwinSceneJSON file (utf-8-sig) and renders
a 6s 360-degree 720p H.264 turntable MP4 (solar sweep, acoustic rings, arcs).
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

_RING_COLORS = {"QUIET": (0.16, 0.78, 0.45, 1.0), "MODERATE": (0.96, 0.68, 0.16, 1.0), "HIGH_NIGHTLIFE": (0.94, 0.24, 0.26, 1.0)}
_PIN_COLORS = {"metro": (0.20, 0.56, 0.98, 1.0), "chabad_kosher": (0.92, 0.76, 0.24, 1.0), "landmark": (0.68, 0.42, 0.96, 1.0), "nightlife": (0.94, 0.24, 0.26, 1.0)}


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render Hotel 3D Twin turntable MP4.")
    parser.add_argument("--scene", required=True, help="Path to HotelTwinSceneJSON")
    parser.add_argument("--out", required=True, help="Output MP4 file path")
    return parser.parse_args(argv)


def make_mat(name: str, rgba: tuple[float, float, float, float], rough: float = 0.5, emit: float = 0.0) -> Any:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        if emit > 0.0 and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = rgba
            bsdf.inputs["Emission Strength"].default_value = emit
    return mat


def build_ground_and_massing(hotel_h: float) -> None:
    bpy.ops.mesh.primitive_plane_add(size=600.0, location=(0.0, 0.0, 0.0))
    bpy.context.active_object.data.materials.append(make_mat("GroundMat", (0.14, 0.16, 0.20, 1.0), 0.85))
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, hotel_h * 0.5))
    hotel = bpy.context.active_object
    hotel.name, hotel.scale = "HeroHotel", (26.0, 18.0, hotel_h)
    hotel.data.materials.append(make_mat("HotelMat", (0.96, 0.94, 0.90, 1.0), 0.35, 0.12))
    context_mat = make_mat("BlockMat", (0.34, 0.37, 0.43, 1.0), 0.72)
    offsets = [(-52, -38, 22, 16, 15), (48, -42, 24, 18, 19), (-58, 36, 20, 22, 14), (56, 38, 26, 20, 21),
               (0, 62, 34, 16, 12), (0, -62, 28, 18, 17), (-95, 0, 22, 28, 18), (95, 0, 24, 24, 13)]
    for idx, (ox, oy, sx, sy, sz) in enumerate(offsets):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(ox, oy, sz * 0.5))
        blk = bpy.context.active_object
        blk.name, blk.scale = f"ContextBlock_{idx}", (sx, sy, sz)
        blk.data.materials.append(context_mat)


def build_acoustic_rings(rings: list[dict[str, Any]]) -> None:
    for idx, ring in enumerate(rings[:8]):
        radius = max(12.0, min(220.0, float(ring.get("radius_m", 60.0)) * 0.55))
        ox = max(-150.0, min(150.0, float(ring.get("offset_x_m", 0.0)) * 0.55))
        oy = max(-150.0, min(150.0, float(ring.get("offset_y_m", 0.0)) * 0.55))
        color = _RING_COLORS.get(str(ring.get("risk_level", "QUIET")), _RING_COLORS["QUIET"])
        bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=1.1, major_segments=48, minor_segments=8, location=(ox, oy, 0.35 + idx * 0.05))
        tor = bpy.context.active_object
        tor.name = f"AcousticRing_{idx}"
        tor.data.materials.append(make_mat(f"RingMat_{idx}", color, 0.25, 2.2))


def build_anchor_arcs(anchors: list[dict[str, Any]]) -> None:
    for idx, pin in enumerate(anchors[:10]):
        tx = max(-180.0, min(180.0, float(pin.get("offset_x_m", 60.0)) * 0.6))
        ty = max(-180.0, min(180.0, float(pin.get("offset_y_m", 60.0)) * 0.6))
        pz = max(1.0, 2.5 + max(-40.0, min(40.0, float(pin.get("elevation_gain_m", 0.0)))) * 0.25)
        mat = make_mat(f"PinMat_{idx}", _PIN_COLORS.get(str(pin.get("category", "landmark")), _PIN_COLORS["landmark"]), 0.2, 3.0)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=3.2, segments=12, ring_count=8, location=(tx, ty, pz + 6.0))
        bpy.context.active_object.data.materials.append(mat)
        curve_data = bpy.data.curves.new(f"WalkArc_{idx}", type="CURVE")
        curve_data.dimensions, curve_data.bevel_depth = "3D", 0.65
        spline = curve_data.splines.new("BEZIER")
        spline.bezier_points.add(2)
        for bp, co in zip(spline.bezier_points, (Vector((0.0, 0.0, 2.0)), Vector((tx * 0.5, ty * 0.5, max(16.0, pz + 14.0))), Vector((tx, ty, pz + 4.0)))):
            bp.co, bp.handle_left_type, bp.handle_right_type = co, "AUTO", "AUTO"
        arc_obj = bpy.data.objects.new(f"WalkArc_{idx}", curve_data)
        bpy.context.collection.objects.link(arc_obj)
        arc_obj.data.materials.append(mat)


def setup_solar_sweep(solar_kf: list[dict[str, Any]], total_frames: int) -> None:
    bpy.ops.object.light_add(type="SUN", location=(0.0, 0.0, 120.0))
    sun = bpy.context.active_object
    sun.name, sun.data.energy, sun.data.color = "SolarTwinSun", 4.2, (1.0, 0.90, 0.72)
    frames = solar_kf or [{"azimuth_deg": 110.0, "elevation_deg": 24.0}, {"azimuth_deg": 245.0, "elevation_deg": 26.0}]
    for idx, kf in enumerate(frames):
        frame = max(1, int(round(1 + (total_frames - 1) * (idx / max(1, len(frames) - 1)))))
        el = max(4.0, float(kf.get("elevation_deg", 30.0)))
        sun.rotation_euler = (math.radians(90.0 - el), 0.0, math.radians(float(kf.get("azimuth_deg", 180.0))))
        sun.keyframe_insert(data_path="rotation_euler", frame=frame)


def setup_turntable_camera(total_frames: int) -> None:
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.0, 0.0, 10.0))
    target = bpy.context.active_object
    bpy.ops.object.camera_add(location=(0.0, -145.0, 76.0))
    cam = bpy.context.active_object
    cam.data.lens = 30.0
    bpy.context.scene.camera = cam
    track = cam.constraints.new(type="TRACK_TO")
    track.target, track.track_axis, track.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"
    for step in range(9):
        frame = max(1, int(round(1 + (total_frames - 1) * (step / 8.0))))
        ang = math.radians(step * 45.0)
        cam.location = Vector((math.sin(ang) * 145.0, -math.cos(ang) * 145.0, 76.0))
        cam.keyframe_insert(data_path="location", frame=frame)


def configure_render(scene_data: dict[str, Any], out_path: str) -> int:
    scene = bpy.context.scene
    total_frames = max(48, min(144, int(scene_data.get("total_frames", 144))))
    scene.render.engine = "BLENDER_EEVEE"
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 12  # VRAM <= 2.5GB safe
    scene.render.resolution_x, scene.render.resolution_y = min(1280, int(scene_data.get("width", 1280))), min(720, int(scene_data.get("height", 720)))
    scene.render.resolution_percentage, scene.render.fps = 100, min(24, int(scene_data.get("fps", 24)))
    scene.frame_start, scene.frame_end = 1, total_frames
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
    data = json.loads(Path(args.scene).read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or data.get("schema_version") != "1.0":
        raise ValueError("Invalid HotelTwinSceneJSON schema_version")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_ground_and_massing(float(data.get("hotel_height_m", 24.0)))
    build_acoustic_rings(list(data.get("acoustic_rings", [])))
    build_anchor_arcs(list(data.get("anchors", [])))
    total_frames = configure_render(data, args.out)
    setup_solar_sweep(list(data.get("solar_keyframes", [])), total_frames)
    setup_turntable_camera(total_frames)
    bpy.ops.render.render(animation=True)
    print(f"HOTEL_TWIN_DONE: {args.out} ({total_frames} frames)")


if __name__ == "__main__":
    main()
