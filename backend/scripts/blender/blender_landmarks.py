"""High-detail architectural 3D hero landmarks for Blender 5.3 city tours."""

from __future__ import annotations

import math
import re

import bmesh
import bpy
from mathutils import Matrix, Vector
from photoreal_materials import CITY_PALETTES, make_pbr_mat

CITY_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("paris", re.compile(r"paris|פריז|פאריז|eiffel|אייפל", re.IGNORECASE)),
    ("rome", re.compile(r"rome|roma|רומא|רומה|colosseum|קולוסיאום", re.IGNORECASE)),
    ("tokyo", re.compile(r"tokyo|טוקיו|japan|יפן|shibuya|kyoto", re.IGNORECASE)),
    ("dubai", re.compile(r"dubai|דובאי|uae|burj|בורג", re.IGNORECASE)),
    ("london", re.compile(r"london|לונדון|thames|big ben", re.IGNORECASE)),
    ("santorini", re.compile(r"santorini|סנטוריני|mykonos|oia", re.IGNORECASE)),
    ("athens", re.compile(r"athens|אתונה|greece|יוון|acropolis|parthenon", re.IGNORECASE)),
    ("barcelona", re.compile(r"barcelona|ברצלונה|spain|ספרד|gaudi|sagrada", re.IGNORECASE)),
    ("telaviv", re.compile(r"tel aviv|תל אביב|eilat|אילת|israel|ישראל|azrieli", re.IGNORECASE)),
    ("newyork", re.compile(r"new york|nyc|ניו יורק|manhattan|מנהטן|empire", re.IGNORECASE)),
]


def detect_city_kind(city_name: str, landmark: str = "") -> str:
    text = f"{city_name} {landmark}"
    for kind, pattern in CITY_PATTERNS:
        if pattern.search(text):
            return kind
    return "generic"


def _add_strut(bm: bmesh.types.BMesh, p1: Vector, p2: Vector, radius: float, segs: int = 6) -> None:
    """Append a cylindrical structural beam between two 3D points into bmesh."""
    diff = p2 - p1
    length = diff.length
    if length < 1e-4:
        return
    rot = Vector((0.0, 0.0, 1.0)).rotation_difference(diff.normalized()).to_matrix().to_4x4()
    mat = Matrix.Translation((p1 + p2) * 0.5) @ rot
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=length, matrix=mat)


def _add_box(bm: bmesh.types.BMesh, pos: tuple[float, float, float], size: tuple[float, float, float], rot_z: float = 0.0) -> None:
    mat = Matrix.Translation(pos) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((*size, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def _finish_mesh(name: str, bm: bmesh.types.BMesh, origin: tuple[float, float, float], mat: bpy.types.Material) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = origin
    obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    return obj


def _eiffel_half_width(t: float) -> float:
    """Authentic exponential concave Eiffel Tower profile from base (t=0) to summit (t=1)."""
    return 0.42 + 6.9 * ((1.0 - t) ** 2.35)


def _build_eiffel(origin: tuple[float, float, float], gold: bpy.types.Material) -> None:
    iron = make_pbr_mat("EiffelIron", (0.28, 0.21, 0.16, 1.0), roughness=0.46, metallic=0.72, noise_scale=6.0, bump_strength=0.18)
    stone = make_pbr_mat("EiffelPlinth", (0.68, 0.63, 0.55, 1.0), roughness=0.80, noise_scale=4.0)
    bm = bmesh.new()
    bm_plinth = bmesh.new()

    height, steps = 39.0, 14
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    rings: list[list[Vector]] = []
    for i in range(steps + 1):
        t = i / steps
        hw, z = _eiffel_half_width(t), t * height
        rings.append([Vector((sx * hw, sy * hw, z)) for sx, sy in corners])

    for i in range(steps):
        t = i / steps
        r_leg = 0.52 * (1.0 - t * 0.62)
        r_brace = max(0.08, 0.18 * (1.0 - t * 0.55))
        for c in range(4):
            a0, a1 = rings[i][c], rings[i + 1][c]
            b0, b1 = rings[i][(c + 1) % 4], rings[i + 1][(c + 1) % 4]
            _add_strut(bm, a0, a1, r_leg, 6)
            _add_strut(bm, a0, b0, r_brace, 5)
            # X cross-bracing truss on every bay above base arch
            if i >= 2:
                _add_strut(bm, a0, b1, r_brace * 0.72, 4)
                _add_strut(bm, b0, a1, r_brace * 0.72, 4)
            # Inner secondary corner ribs for authentic lattice silhouette
            in_a0 = Vector((a0.x * 0.80, a0.y * 0.80, a0.z))
            in_a1 = Vector((a1.x * 0.80, a1.y * 0.80, a1.z))
            if i < 9:
                _add_strut(bm, in_a0, in_a1, r_leg * 0.55, 5)
                _add_strut(bm, a0, in_a0, r_brace * 0.65, 4)

    # 4 Grand semicircular base arches
    for c in range(4):
        p_a, p_b = rings[0][c], rings[0][(c + 1) % 4]
        prev = None
        for k in range(11):
            u = k / 10.0
            p = p_a.lerp(p_b, u)
            p.z = math.sin(u * math.pi) * 5.8
            if prev is not None:
                _add_strut(bm, prev, p, 0.24, 5)
            prev = p

    # Three observation decks with railings
    for deck_t, thick in [(0.19, 1.15), (0.39, 0.95), (0.83, 0.75)]:
        hw = _eiffel_half_width(deck_t) * 1.16
        z = deck_t * height
        _add_box(bm, (0.0, 0.0, z), (hw * 2.0, hw * 2.0, thick))
        _add_box(bm, (0.0, 0.0, z + thick * 0.65), (hw * 2.12, hw * 2.12, 0.22))

    # Antenna mast
    _add_strut(bm, Vector((0.0, 0.0, height - 0.5)), Vector((0.0, 0.0, height + 5.8)), 0.16, 8)
    for sx, sy in corners:
        hw0 = _eiffel_half_width(0.0)
        # Stepped beveled limestone pedestals instead of raw blocks
        _add_box(bm_plinth, (sx * hw0, sy * hw0, 0.45), (3.1, 3.1, 0.9))
        _add_box(bm_plinth, (sx * hw0, sy * hw0, 1.05), (2.4, 2.4, 0.45))

    _finish_mesh("EiffelTower", bm, origin, iron)
    _finish_mesh("EiffelPlinth", bm_plinth, origin, stone)
    # Champ de Mars reflecting pool directly in front of tower
    pool_mat = make_pbr_mat("EiffelPoolWater", (0.02, 0.10, 0.22, 1.0), roughness=0.04, metallic=0.15, coat=1.0, use_ao=False)
    bpy.ops.mesh.primitive_cube_add(size=1.0, scale=(5.8, 7.6, 0.16), location=(origin[0], origin[1] - 11.4, origin[2] + 0.20))
    bpy.context.active_object.data.materials.append(pool_mat)
    bpy.ops.mesh.primitive_cube_add(size=1.0, scale=(6.3, 8.1, 0.26), location=(origin[0], origin[1] - 11.4, origin[2] + 0.14))
    bpy.context.active_object.data.materials.append(stone)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.42, location=(origin[0], origin[1], origin[2] + height + 5.9))
    bpy.context.active_object.data.materials.append(gold)


def _build_colosseum(origin: tuple[float, float, float], gold: bpy.types.Material) -> None:
    travertine = make_pbr_mat("Travertine", (0.56, 0.43, 0.29, 1.0), roughness=0.82, noise_scale=3.8, noise_var=0.18, bump_strength=0.26)
    inner_mat = make_pbr_mat("ColosseumInner", (0.34, 0.25, 0.17, 1.0), roughness=0.90, noise_scale=5.0)
    bm = bmesh.new()
    bm_in = bmesh.new()

    rx, ry, segs = 13.5, 10.6, 36
    tiers = 4
    tier_h = 2.65
    for i in range(segs):
        ang = (2.0 * math.pi * i) / segs
        ang_next = (2.0 * math.pi * (i + 1)) / segs
        mid = (ang + ang_next) * 0.5
        # Authentic broken upper wall on one side of the Colosseum
        max_tier = 3 if 0.55 < ang < 2.1 else (4 if ang > 2.4 or ang < 0.35 else 2)
        for t in range(tiers):
            z0 = t * tier_h
            # Inner stepped seating ring (present all around)
            srx, sry = rx - 1.6 - (3 - t) * 0.9, ry - 1.3 - (3 - t) * 0.7
            sx, sy = math.cos(mid) * srx, math.sin(mid) * sry
            _add_box(bm_in, (sx, sy, z0 * 0.62 + 0.8), (2.2, 1.6, 1.25), rot_z=mid + math.pi * 0.5)
            if t >= max_tier:
                continue
            px, py = math.cos(ang) * rx, math.sin(ang) * ry
            nx, ny = math.cos(ang_next) * rx, math.sin(ang_next) * ry
            # Pier column between arches
            _add_box(bm, (px, py, z0 + tier_h * 0.5), (0.85, 1.25, tier_h), rot_z=ang)
            # Cornice ledge band above each arch bay
            _add_box(bm, ((px + nx) * 0.5, (py + ny) * 0.5, z0 + tier_h - 0.25), (2.55, 1.45, 0.58), rot_z=mid + math.pi * 0.5)
            # Low parapet sill
            _add_box(bm, ((px + nx) * 0.5, (py + ny) * 0.5, z0 + 0.25), (2.45, 1.32, 0.42), rot_z=mid + math.pi * 0.5)

    # Arena sand floor + warm glowing interior gallery uplight ring
    bmesh.ops.create_cone(bm_in, cap_ends=True, segments=32, radius1=8.6, radius2=8.6, depth=0.3, matrix=Matrix.Translation((0.0, 0.0, 0.2)) @ Matrix.Diagonal((1.0, 0.78, 1.0, 1.0)))
    _finish_mesh("ColosseumOuter", bm, origin, travertine)
    _finish_mesh("ColosseumInner", bm_in, origin, inner_mat)
    bpy.ops.object.light_add(type="POINT", location=(origin[0], origin[1], origin[2] + 4.2))
    cl = bpy.context.active_object
    cl.data.energy = 1900.0
    cl.data.color = (1.0, 0.68, 0.30)
    cl.data.shadow_soft_size = 5.5


def _build_parthenon(origin: tuple[float, float, float]) -> None:
    marble = make_pbr_mat("ParthenonMarble", (0.64, 0.56, 0.44, 1.0), roughness=0.68, noise_scale=4.5, noise_var=0.16, bump_strength=0.22)
    rock = make_pbr_mat("AcropolisRock", (0.28, 0.24, 0.19, 1.0), roughness=0.94, noise_scale=1.6, noise_var=0.24, bump_strength=0.38)
    bm = bmesh.new()
    bm_rock = bmesh.new()

    # Sculpted organic Acropolis limestone cliff with rocky displacement
    bmesh.ops.create_cone(bm_rock, cap_ends=True, cap_tris=False, segments=32, radius1=20.2, radius2=13.5, depth=4.6, matrix=Matrix.Translation((0.0, 0.0, 2.3)) @ Matrix.Diagonal((1.18, 0.84, 1.0, 1.0)))
    bmesh.ops.subdivide_edges(bm_rock, edges=bm_rock.edges[:], cuts=2, use_grid_fill=True)
    for v in bm_rock.verts:
        if 0.3 < v.co.z < 4.35:
            ang = math.atan2(v.co.y, v.co.x)
            crag = 0.85 * math.sin(ang * 7.0 + v.co.z * 1.4) + 0.55 * math.cos(ang * 13.0 - v.co.z * 2.1)
            scale_r = 1.0 + crag * 0.065
            v.co.x *= scale_r
            v.co.y *= scale_r
    z_base = 4.6
    # 3-stepped stylobate platform
    for step in range(3):
        s = 1.0 - step * 0.055
        _add_box(bm, (0.0, 0.0, z_base + step * 0.48 + 0.24), (17.2 * s, 9.6 * s, 0.48))
    z_col = z_base + 1.44
    # Peripteral Doric colonnade (8x12 columns)
    col_h = 6.8
    for ix in range(8):
        x = -7.0 + ix * 2.0
        for sy in (-3.6, 3.6):
            mat = Matrix.Translation((x, sy, z_col + col_h * 0.5))
            bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.46, radius2=0.36, depth=col_h, matrix=mat)
            _add_box(bm, (x, sy, z_col + col_h + 0.20), (0.98, 0.98, 0.32))
    for iy in (1, 2):
        y = -3.6 + iy * 2.4
        for sx in (-7.0, 7.0):
            mat = Matrix.Translation((sx, y, z_col + col_h * 0.5))
            bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.46, radius2=0.36, depth=col_h, matrix=mat)
            _add_box(bm, (sx, y, z_col + col_h + 0.20), (0.98, 0.98, 0.32))
    # Inner cella sanctuary walls
    _add_box(bm, (0.0, 0.0, z_col + col_h * 0.48), (10.2, 4.4, col_h * 0.96))
    # Architrave + frieze entablature
    z_ent = z_col + col_h + 0.85
    _add_box(bm, (0.0, 0.0, z_ent), (15.6, 8.6, 1.15))
    # Real triangular pediment roof along X axis
    z_roof = z_ent + 0.58
    verts = [
        bm.verts.new((-7.9, -4.4, z_roof)), bm.verts.new((-7.9, 4.4, z_roof)), bm.verts.new((-7.9, 0.0, z_roof + 2.35)),
        bm.verts.new((7.9, -4.4, z_roof)), bm.verts.new((7.9, 4.4, z_roof)), bm.verts.new((7.9, 0.0, z_roof + 2.35)),
    ]
    bm.faces.new([verts[0], verts[2], verts[1]])
    bm.faces.new([verts[3], verts[4], verts[5]])
    bm.faces.new([verts[0], verts[3], verts[5], verts[2]])
    bm.faces.new([verts[2], verts[5], verts[4], verts[1]])
    bm.faces.new([verts[0], verts[1], verts[4], verts[3]])

    _finish_mesh("AcropolisRock", bm_rock, origin, rock)
    _finish_mesh("Parthenon", bm, origin, marble)
    # Iconic golden Acropolis floodlights grazing the Doric colonnade
    for dx in (-6.5, 6.5):
        bpy.ops.object.light_add(type="POINT", location=(origin[0] + dx, origin[1] - 6.8, origin[2] + 6.4))
        al = bpy.context.active_object
        al.data.energy = 850.0
        al.data.color = (1.0, 0.78, 0.42)
        al.data.shadow_soft_size = 2.4


def build_city_landmark_blender(kind: str, origin: tuple[float, float, float]) -> None:
    """Build a detailed multi-part architectural hero landmark at city center."""
    ox, oy, oz = origin
    gold = make_pbr_mat(f"Gold_{kind}", (1.0, 0.78, 0.28, 1.0), roughness=0.22, metallic=0.92, emission=(1.0, 0.80, 0.34, 1.0), emission_strength=3.6, use_ao=False)
    if kind == "paris":
        _build_eiffel(origin, gold)
        return
    if kind == "rome":
        _build_colosseum(origin, gold)
        return
    if kind == "athens":
        _build_parthenon(origin)
        return

    pal = CITY_PALETTES.get(kind, CITY_PALETTES["newyork"])
    bm = bmesh.new()
    if kind == "dubai":
        mat = make_pbr_mat("BurjGlass", (0.58, 0.76, 0.92, 1.0), roughness=0.09, metallic=0.85, coat=0.9)
        for step in range(18):
            t = step / 17.0
            z0 = t * 38.0
            r = 5.4 * (1.0 - t * 0.84)
            for lobe in range(3):
                ang = lobe * (2.0 * math.pi / 3.0) + t * 0.45
                lx, ly = math.cos(ang) * r * 0.62, math.sin(ang) * r * 0.62
                bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r * 0.62, radius2=r * 0.56, depth=2.6, matrix=Matrix.Translation((lx, ly, z0 + 1.3)))
        _add_strut(bm, Vector((0.0, 0.0, 38.0)), Vector((0.0, 0.0, 47.0)), 0.22, 8)
        _finish_mesh("BurjKhalifa", bm, origin, mat)
        return

    if kind == "tokyo":
        red = make_pbr_mat("TokyoTowerRed", (0.86, 0.14, 0.12, 1.0), roughness=0.38, metallic=0.65)
        height = 36.0
        for i in range(12):
            t0, t1 = i / 12.0, (i + 1) / 12.0
            w0, w1 = 0.5 + 5.6 * ((1 - t0) ** 1.9), 0.5 + 5.6 * ((1 - t1) ** 1.9)
            for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
                _add_strut(bm, Vector((sx * w0, sy * w0, t0 * height)), Vector((sx * w1, sy * w1, t1 * height)), 0.34, 6)
        _add_box(bm, (0.0, 0.0, 12.5), (5.8, 5.8, 1.8))
        _add_strut(bm, Vector((0.0, 0.0, height)), Vector((0.0, 0.0, height + 5.5)), 0.18, 6)
        _finish_mesh("TokyoTower", bm, origin, red)
        return

    if kind == "santorini":
        white = make_pbr_mat("SantoriniWhite", (0.95, 0.95, 0.93, 1.0), roughness=0.78)
        blue = make_pbr_mat("SantoriniDome", (0.06, 0.28, 0.78, 1.0), roughness=0.35, coat=0.45)
        bm_d = bmesh.new()
        for dx, dy, r in [(-5.8, 0.0, 3.2), (0.0, 2.2, 4.2), (6.2, -1.0, 2.9)]:
            _add_box(bm, (dx, dy, r * 0.9), (r * 1.9, r * 1.8, r * 1.8))
            bmesh.ops.create_uvsphere(bm_d, u_segments=20, v_segments=12, radius=r * 0.9, matrix=Matrix.Translation((dx, dy, r * 1.8)))
        _finish_mesh("SantoriniWalls", bm, origin, white)
        _finish_mesh("SantoriniDomes", bm_d, origin, blue)
        return

    if kind == "telaviv":
        glass = make_pbr_mat("AzrieliGlass", (0.28, 0.52, 0.76, 1.0), roughness=0.10, metallic=0.82, coat=0.9)
        _add_box(bm, (0.0, 0.0, 2.0), (22.0, 12.0, 4.0))
        bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=3.2, radius2=3.2, depth=31.0, matrix=Matrix.Translation((-6.8, 0.0, 19.5)))
        bmesh.ops.create_cone(bm, cap_ends=True, segments=3, radius1=3.7, radius2=3.7, depth=26.0, matrix=Matrix.Translation((0.4, -2.5, 17.0)))
        _add_box(bm, (7.4, 1.2, 14.5), (5.2, 5.2, 21.0))
        _finish_mesh("AzrieliTowers", bm, origin, glass)
        return

    # London / Barcelona / New York / Generic stepped Art-Deco hero tower
    stone = make_pbr_mat(f"HeroMat_{kind}", pal["wall"], roughness=0.45, metallic=0.35 if kind in ("newyork", "generic") else 0.12)
    for w, d, z0, h in [(9.0, 7.6, 0.0, 12.0), (6.4, 5.8, 12.0, 11.0), (4.2, 3.8, 23.0, 8.5), (2.2, 2.0, 31.5, 4.0)]:
        _add_box(bm, (0.0, 0.0, z0 + h * 0.5), (w, d, h))
    _add_strut(bm, Vector((0.0, 0.0, 35.5)), Vector((0.0, 0.0, 43.0)), 0.20, 8)
    _finish_mesh(f"Landmark_{kind}", bm, origin, stone)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.42, location=(ox, oy, oz + 43.2))
    bpy.context.active_object.data.materials.append(gold)
