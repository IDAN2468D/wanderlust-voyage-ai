"""Realistic CPU MP4 fallback for Hotel 3D Twin (no Blender/GPU needed).

Renders a 1280x720, 6-second orbital city scene with Pillow: gradient sky
with a moving sun, shaded buildings with lit windows, cast shadows, streets
with moving cars, trees, acoustic rings and labelled anchor pins. Encoded as
H.264 MP4 via ffmpeg. Used only when the local Blender GPU worker is
offline; results are honestly labelled ``cpu_fallback``, never Blender.
"""

from __future__ import annotations

import math
import random
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app.api.hotel_twin_schemas import HotelTwinSceneJSON

WIDTH, HEIGHT, FPS, FRAMES = 1280, 720, 15, 90  # 720p, 6 seconds (fewer frames: free-tier CPU)
_RISK_COLORS = {"QUIET": (46, 204, 113), "MODERATE": (241, 196, 15), "HIGH_NIGHTLIFE": (231, 76, 60)}
_SCALE = 1.45  # world units -> pixels (isometric)


def _font(size: int) -> ImageFont.ImageFont:
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # very old Pillow
        return ImageFont.load_default()


_F_TITLE, _F_SUB, _F_PIN = _font(30), _font(21), _font(17)


def _lerp(a: tuple, b: tuple, t: float) -> tuple:
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _shade(color: tuple, factor: float) -> tuple:
    return tuple(max(0, min(255, int(c * factor))) for c in color)


def _project(x: float, y: float, z: float, angle: float) -> tuple[float, float]:
    ca, sa = math.cos(angle), math.sin(angle)
    rx, ry = x * ca - y * sa, x * sa + y * ca
    return (WIDTH / 2 + (rx - ry) * 0.72 * _SCALE,
            HEIGHT * 0.74 + (rx + ry) * 0.36 * _SCALE - z * _SCALE)


def _depth(x: float, y: float, angle: float) -> float:
    ca, sa = math.cos(angle), math.sin(angle)
    return (x * ca - y * sa) + (x * sa + y * ca)


def _sky(t: float) -> Image.Image:
    """Vertical gradient: dawn -> midday blue -> golden hour."""
    if t < 0.5:
        top, horizon = _lerp((70, 110, 180), (52, 130, 205), t * 2), _lerp((250, 190, 140), (185, 220, 245), t * 2)
    else:
        top, horizon = _lerp((52, 130, 205), (58, 82, 150), (t - 0.5) * 2), _lerp((185, 220, 245), (252, 176, 110), (t - 0.5) * 2)
    strip = Image.new("RGB", (1, HEIGHT))
    px = strip.load()
    for yy in range(HEIGHT):
        px[0, yy] = _lerp(top, horizon, (yy / HEIGHT) ** 1.4)
    return strip.resize((WIDTH, HEIGHT))


def _quad_point(quad: list, u: float, v: float) -> tuple[float, float]:
    """Bilinear point in a quad ordered TL, TR, BR, BL."""
    top = (quad[0][0] + (quad[1][0] - quad[0][0]) * u, quad[0][1] + (quad[1][1] - quad[0][1]) * u)
    bot = (quad[3][0] + (quad[2][0] - quad[3][0]) * u, quad[3][1] + (quad[2][1] - quad[3][1]) * u)
    return (top[0] + (bot[0] - top[0]) * v, top[1] + (bot[1] - top[1]) * v)


def _windows(draw: ImageDraw.ImageDraw, quad: list, cols: int, rows: int, rng: random.Random,
             lit_ratio: float) -> None:
    for c in range(cols):
        for r in range(rows):
            u0, u1 = (c + 0.22) / cols, (c + 0.78) / cols
            v0, v1 = (r + 0.25) / rows, (r + 0.72) / rows
            lit = rng.random() < lit_ratio
            color = (255, 214, 130, 235) if lit else (38, 58, 86, 220)
            draw.polygon([_quad_point(quad, u0, v0), _quad_point(quad, u1, v0),
                          _quad_point(quad, u1, v1), _quad_point(quad, u0, v1)], fill=color)


def _building(draw: ImageDraw.ImageDraw, cx: float, cy: float, w: float, h: float, angle: float,
              base: tuple, sun_angle: float, rng: random.Random, lit_ratio: float = 0.32,
              windows: bool = True) -> None:
    corners = {(dx, dy): _project(cx + dx, cy + dy, 0, angle) for dx in (-w, w) for dy in (-w, w)}
    tops = {(dx, dy): _project(cx + dx, cy + dy, h, angle) for dx in (-w, w) for dy in (-w, w)}
    # Cast shadow: roof footprint shifted away from the sun, on the ground.
    shx, shy = -math.cos(sun_angle) * h * 0.55, -math.sin(sun_angle) * h * 0.55
    shadow = [_project(cx + dx + shx, cy + dy + shy, 0, angle)
              for dx, dy in ((-w, -w), (w, -w), (w, w), (-w, w))]
    draw.polygon(shadow, fill=(20, 34, 30, 90))
    # Two visible faces in rotated space (+x and +y sides face the camera).
    faces = [
        ([tops[(w, -w)], tops[(w, w)], corners[(w, w)], corners[(w, -w)]], 0.82),
        ([tops[(w, w)], tops[(-w, w)], corners[(-w, w)], corners[(w, w)]], 0.62),
    ]
    for quad, shade in faces:
        draw.polygon(quad, fill=_shade(base, shade))
        if windows:
            cols = max(2, int(w / 7))
            rows = max(2, int(h / 13))
            _windows(draw, quad, cols, rows, rng, lit_ratio)
    roof = [tops[(-w, -w)], tops[(w, -w)], tops[(w, w)], tops[(-w, w)]]
    draw.polygon(roof, fill=_shade(base, 1.12), outline=_shade(base, 0.7))


def _city(scene: HotelTwinSceneJSON) -> list[dict]:
    rng = random.Random(int(abs(scene.lat * 10000 + scene.lon * 1000)) % 100000)
    palette = [(196, 178, 158), (176, 160, 146), (205, 190, 170), (164, 150, 140),
               (188, 166, 150), (172, 168, 160), (198, 172, 148)]
    buildings = []
    for gx in range(-4, 5):
        for gy in range(-4, 5):
            if gx == 0 and gy == 0:
                continue
            if rng.random() < 0.18:
                continue  # park / plaza gaps
            bx, by = gx * 62 + rng.uniform(-9, 9), gy * 62 + rng.uniform(-9, 9)
            dist = math.hypot(bx, by)
            height = rng.uniform(26, 78) * max(0.45, 1.15 - dist / 420)
            buildings.append({"x": bx, "y": by, "w": rng.uniform(15, 23), "h": height,
                              "color": rng.choice(palette), "seed": rng.randrange(10**6)})
    return buildings


def _frame(scene: HotelTwinSceneJSON, buildings: list[dict], idx: int) -> Image.Image:
    t = idx / FRAMES
    angle = -0.6 + t * math.tau * 0.85  # smooth near-full orbit
    img = _sky(t)
    draw = ImageDraw.Draw(img, "RGBA")

    # Sun with glow, travelling across the sky; drives shading/shadows.
    sun_az = math.radians(25 + t * 130)
    sx, sy = WIDTH * (0.12 + 0.76 * t), HEIGHT * 0.42 - math.sin(t * math.pi) * HEIGHT * 0.30
    for r, alpha in ((95, 36), (62, 55), (40, 90)):
        draw.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 214, 110, alpha))
    draw.ellipse([sx - 26, sy - 26, sx + 26, sy + 26], fill=(255, 226, 140))
    # Clouds drifting
    rng_cloud = random.Random(7)
    for _ in range(9):
        cx = (rng_cloud.uniform(0, WIDTH) + idx * rng_cloud.uniform(0.4, 1.1)) % (WIDTH + 240) - 120
        cy = rng_cloud.uniform(36, 210)
        s = rng_cloud.uniform(38, 86)
        for dx, dy, rr in ((0, 0, 1.0), (0.75, 0.12, 0.72), (-0.75, 0.15, 0.66)):
            draw.ellipse([cx + dx * s - rr * s, cy + dy * s - rr * s * 0.42,
                          cx + dx * s + rr * s, cy + dy * s + rr * s * 0.42], fill=(255, 255, 255, 120))
    # Distant skyline silhouette for depth
    rng_far = random.Random(11)
    x = -20
    while x < WIDTH + 20:
        bw, bh = rng_far.uniform(36, 84), rng_far.uniform(50, 150)
        draw.rectangle([x, HEIGHT * 0.60 - bh, x + bw, HEIGHT * 0.60], fill=(110, 140, 175, 70))
        x += bw + rng_far.uniform(4, 18)

    # Ground, parks and street grid
    ground = [_project(x, y, 0, angle) for x, y in ((-320, -320), (320, -320), (320, 320), (-320, 320))]
    draw.polygon(ground, fill=(104, 138, 96))
    for gx in range(-4, 5):
        for gy in range(-4, 5):
            if (gx * 7 + gy * 13) % 5 == 0:
                park = [_project(gx * 62 + dx, gy * 62 + dy, 0.4, angle)
                        for dx, dy in ((-27, -27), (27, -27), (27, 27), (-27, 27))]
                draw.polygon(park, fill=(86, 150, 92))
    for s in range(-4, 5):
        for horiz in (True, False):
            a = _project(-300, s * 62 + 31, 0.6, angle) if horiz else _project(s * 62 + 31, -300, 0.6, angle)
            b = _project(300, s * 62 + 31, 0.6, angle) if horiz else _project(s * 62 + 31, 300, 0.6, angle)
            draw.line([a, b], fill=(74, 78, 84), width=13)
            draw.line([a, b], fill=(235, 225, 170), width=2)
    # Acoustic rings above streets
    for ring in scene.acoustic_rings:
        r = min(240.0, ring.radius_m * 0.62)
        pts = [_project(ring.offset_x_m * 0.4 + r * math.cos(a), ring.offset_y_m * 0.4 + r * math.sin(a), 1.2, angle)
               for a in [i * math.tau / 64 for i in range(65)]]
        draw.line(pts, fill=_RISK_COLORS.get(ring.risk_level, (200, 200, 200)) + (170,), width=4)

    # Buildings + hotel, painter-sorted far -> near
    items = [( _depth(b["x"], b["y"], angle), b) for b in buildings]
    hotel = {"x": 0.0, "y": 0.0, "w": 27.0, "h": max(84.0, scene.hotel_height_m * 3.4),
             "color": (232, 196, 128), "seed": 42}
    items.append((_depth(0, 0, angle), hotel))
    for _, b in sorted(items, key=lambda it: it[0]):
        is_hotel = b is hotel
        _building(draw, b["x"], b["y"], b["w"], b["h"], angle, b["color"], sun_az,
                  random.Random(b["seed"]), lit_ratio=0.55 if is_hotel else 0.30)
        if is_hotel:  # entrance canopy + rooftop sign glow
            ex, ey = _project(0, b["w"] + 7, 9, angle)
            draw.ellipse([ex - 34, ey - 9, ex + 34, ey + 9], fill=(150, 52, 48))
            tx, ty = _project(0, 0, b["h"] + 12, angle)
            draw.rounded_rectangle([tx - 74, ty - 17, tx + 74, ty + 15], radius=9, fill=(24, 32, 54, 225))
            label = scene.hotel_label[:22]
            draw.text((tx, ty - 1), label, font=_F_PIN, fill=(255, 220, 140), anchor="mm")

    # Trees along streets
    rng_tree = random.Random(23)
    trees = []
    for _ in range(70):
        tx = rng_tree.choice([s * 62 + 22 for s in range(-4, 5)]) + rng_tree.uniform(-4, 4)
        ty = rng_tree.uniform(-270, 270)
        if rng_tree.random() < 0.5:
            tx, ty = ty, tx
        trees.append((_depth(tx, ty, angle), tx, ty, rng_tree.uniform(7, 12)))
    for _, tx, ty, ts in sorted(trees):
        px, py = _project(tx, ty, 0, angle)
        draw.line([(px, py), (px, py - ts * 1.5)], fill=(92, 66, 44), width=4)
        draw.ellipse([px - ts, py - ts * 2.6, px + ts, py - ts * 0.7], fill=(58, 128, 66))
        draw.ellipse([px - ts * 0.6, py - ts * 3.0, px + ts * 0.6, py - ts * 1.4], fill=(76, 152, 80))

    # Cars moving along two avenues
    for i, (lane, speed, color) in enumerate([( -31, 2.6, (214, 72, 60)), (31, -2.1, (70, 120, 200)),
                                              (93, 1.8, (240, 240, 240)), (-93, -2.9, (250, 190, 60))]):
        pos = ((idx * speed * 3 + i * 170) % 600) - 300
        cx, cy = (pos, lane) if i % 2 == 0 else (lane, pos)
        px, py = _project(cx, cy, 2.5, angle)
        draw.rounded_rectangle([px - 13, py - 6, px + 13, py + 6], radius=5, fill=color)
        draw.rounded_rectangle([px - 7, py - 10, px + 7, py - 3], radius=4, fill=_shade(color, 0.75))

    # Anchor pins with labels
    for a in scene.anchors[:6]:
        px, py = _project(a.offset_x_m * 0.45, a.offset_y_m * 0.45, 34, angle)
        draw.line([(px, py + 30), (px, py)], fill=(255, 255, 255), width=3)
        draw.ellipse([px - 9, py - 9, px + 9, py + 9], fill=(38, 132, 220), outline=(255, 255, 255), width=3)
        label = a.label[:20]
        tw = draw.textlength(label, font=_F_PIN)
        draw.rounded_rectangle([px + 13, py - 13, px + 23 + tw, py + 13], radius=7, fill=(16, 26, 44, 215))
        draw.text((px + 18, py), label, font=_F_PIN, fill=(255, 255, 255), anchor="lm")

    # Header bar with scores
    draw.rectangle([0, 0, WIDTH, 86], fill=(10, 18, 34, 218))
    draw.text((22, 12), f"{scene.hotel_label} - {scene.city_label}   {scene.check_in_date}",
              font=_F_TITLE, fill=(255, 255, 255))
    draw.text((22, 50), f"Quiet {scene.quietness_score}/100    Walk {scene.walkability_score}/100    "
                        f"Sun {scene.estimated_direct_sun_hours}h    CPU 3D preview (not Blender)",
              font=_F_SUB, fill=(190, 208, 230))
    return img


def render_cpu_mp4(scene: HotelTwinSceneJSON, progress_cb=None) -> bytes:
    """Render the realistic orbital scene to MP4 bytes.

    ``progress_cb(pct)`` is called as frames complete (20..95).
    Raises RuntimeError if ffmpeg is missing or encoding fails.
    """
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not available for CPU render fallback")
    buildings = _city(scene)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "hotel_twin_cpu.mp4"
        proc = subprocess.Popen(
            [ffmpeg, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}",
             "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
             "-preset", "ultrafast", "-crf", "24", "-threads", "1", "-movflags", "+faststart", str(out)],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            assert proc.stdin is not None
            for i in range(FRAMES):
                proc.stdin.write(_frame(scene, buildings, i).tobytes())
                if progress_cb is not None and (i % 6 == 0 or i == FRAMES - 1):
                    progress_cb(20 + int(75 * (i + 1) / FRAMES))
            proc.stdin.close()
            proc.wait(timeout=180)
        except Exception:
            proc.kill()
            raise
        if proc.returncode != 0 or not out.exists() or out.stat().st_size == 0:
            raise RuntimeError("ffmpeg CPU render failed")
        return out.read_bytes()
