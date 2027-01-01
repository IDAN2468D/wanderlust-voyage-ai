"""Lightweight CPU MP4 fallback for Hotel 3D Twin (no Blender/GPU needed).

Renders an isometric turntable (hotel, buildings, acoustic rings, sun arc,
anchor pins) with Pillow and encodes H.264 MP4 via ffmpeg. Used only when
the local Blender GPU worker is offline; results are honestly labelled
``cpu_fallback`` and never presented as a Blender render.
"""

from __future__ import annotations

import math
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

from app.api.hotel_twin_schemas import HotelTwinSceneJSON

WIDTH, HEIGHT, FPS, FRAMES = 640, 360, 24, 72
_RISK_COLORS = {"QUIET": (46, 204, 113), "MODERATE": (241, 196, 15), "HIGH_NIGHTLIFE": (231, 76, 60)}


def _project(x: float, y: float, z: float, angle: float) -> tuple[float, float]:
    """Rotate around Z then isometric-project to screen space."""
    ca, sa = math.cos(angle), math.sin(angle)
    rx, ry = x * ca - y * sa, x * sa + y * ca
    return (WIDTH / 2 + (rx - ry) * 0.62, HEIGHT * 0.72 + (rx + ry) * 0.31 - z)


def _box(draw: ImageDraw.ImageDraw, cx: float, cy: float, w: float, h: float, angle: float,
         top: tuple[int, int, int], left: tuple[int, int, int], right: tuple[int, int, int]) -> None:
    pts = {(dx, dy): _project(cx + dx, cy + dy, 0, angle) for dx in (-w, w) for dy in (-w, w)}
    top_pts = {(dx, dy): _project(cx + dx, cy + dy, h, angle) for dx in (-w, w) for dy in (-w, w)}
    draw.polygon([pts[(-w, w)], pts[(w, w)], top_pts[(w, w)], top_pts[(-w, w)]], fill=left)
    draw.polygon([pts[(w, -w)], pts[(w, w)], top_pts[(w, w)], top_pts[(w, -w)]], fill=right)
    draw.polygon([top_pts[(-w, -w)], top_pts[(w, -w)], top_pts[(w, w)], top_pts[(-w, w)]], fill=top)


def _frame(scene: HotelTwinSceneJSON, idx: int) -> Image.Image:
    angle = (idx / FRAMES) * math.tau
    img = Image.new("RGB", (WIDTH, HEIGHT), (16, 24, 43))
    draw = ImageDraw.Draw(img, "RGBA")
    # Ground + acoustic rings
    ground = [_project(x, y, 0, angle) for x, y in ((-190, -190), (190, -190), (190, 190), (-190, 190))]
    draw.polygon(ground, fill=(30, 46, 66))
    for ring in scene.acoustic_rings:
        r = min(180.0, ring.radius_m * 0.55)
        pts = [_project(ring.offset_x_m * 0.4 + r * math.cos(t), ring.offset_y_m * 0.4 + r * math.sin(t), 1, angle)
               for t in [i * math.tau / 48 for i in range(49)]]
        draw.line(pts, fill=_RISK_COLORS.get(ring.risk_level, (200, 200, 200)) + (190,), width=3)
    # Surrounding buildings (deterministic pseudo-random from lat/lon)
    seed = int(abs(scene.lat * 1000 + scene.lon * 100)) % 997
    buildings = []
    for i in range(26):
        bx = ((seed * (i + 7) * 37) % 320) - 160
        by = ((seed * (i + 3) * 53) % 320) - 160
        if abs(bx) < 42 and abs(by) < 42:
            continue
        bh = 18 + ((seed + i * 29) % 55)
        depth = (bx + by) * math.cos(angle) + (by - bx) * math.sin(angle)
        buildings.append((depth, bx, by, bh))
    for _, bx, by, bh in sorted(buildings):
        _box(draw, bx, by, 13, bh, angle, (96, 116, 140), (62, 78, 100), (78, 96, 120))
    # Hotel (gold, centre) + sun arc + anchor pins
    _box(draw, 0, 0, 22, max(45.0, scene.hotel_height_m * 2.2), angle, (250, 205, 90), (196, 148, 52), (224, 176, 70))
    sun_t = idx / FRAMES
    sun_az = math.radians(60 + sun_t * 240)
    sx, sy = WIDTH / 2 + 250 * math.cos(sun_az), 105 - 70 * math.sin(sun_t * math.pi)
    draw.line([(WIDTH / 2, HEIGHT * 0.55), (sx, sy)], fill=(255, 220, 120, 120), width=2)
    draw.ellipse([sx - 13, sy - 13, sx + 13, sy + 13], fill=(255, 214, 64))
    for a in scene.anchors[:6]:
        px, py = _project(a.offset_x_m * 0.45, a.offset_y_m * 0.45, 26, angle)
        draw.line([(px, py + 18), (px, py)], fill=(255, 255, 255), width=2)
        draw.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(52, 152, 219), outline=(255, 255, 255))
    draw.rectangle([0, 0, WIDTH, 44], fill=(10, 16, 30, 215))
    draw.text((12, 7), f"{scene.hotel_label} - {scene.city_label}  {scene.check_in_date}", fill=(255, 255, 255))
    draw.text((12, 25), f"Quiet {scene.quietness_score}/100   Walk {scene.walkability_score}/100   "
                        f"Sun {scene.estimated_direct_sun_hours}h   CPU 3D preview (not Blender)", fill=(190, 205, 225))
    return img


def render_cpu_mp4(scene: HotelTwinSceneJSON) -> bytes:
    """Render the turntable to MP4 bytes. Raises RuntimeError if ffmpeg missing/fails."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not available for CPU render fallback")
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "hotel_twin_cpu.mp4"
        proc = subprocess.Popen(
            [ffmpeg, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}",
             "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
             "-preset", "veryfast", "-crf", "26", "-movflags", "+faststart", str(out)],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            assert proc.stdin is not None
            for i in range(FRAMES):
                proc.stdin.write(_frame(scene, i).tobytes())
            proc.stdin.close()
            proc.wait(timeout=90)
        except Exception:
            proc.kill()
            raise
        if proc.returncode != 0 or not out.exists() or out.stat().st_size == 0:
            raise RuntimeError("ffmpeg CPU render failed")
        return out.read_bytes()
