# E:\ChessToDie\tools\blender\generate_tavern_hero_props.py
# Python / Blender 5.3.0 bpy / Chess to Die (Ag4 - Milestone 3A++: Dark Gothic Hero Props & Character Polish)
"""
Procedural Dark Gothic PBR 3D Hero Prop & Character Upgrade Generator for Chess to Die:
  1. stone_fireplace.glb    - 3.2m x 4.4m Gothic ashlar stone fireplace, arched firebox, chimney, glowing logs/fire, mantle clock & candlesticks
  2. oak_barrel_cluster.glb - 3 curved oak barrels (2 upright + 1 horizontal on rack), iron hoops/rivets, brass spigots, bottle & tankard
  3. gothic_bookshelf.glb   - 1.75m x 2.85m Gothic oak bookcase with 48 varied leather-bound books, glowing potion flask & melting candle
  4. wainscot_panel.glb     - 2.0m x 1.15m x 0.10m Gothic oak wall wainscot panel with baseboard, 3 recessed panels & beveled chair rail
  5. bartender_npc.glb      - Upgraded Gothic bartender (y=0, facing -X): leather apron + buckles, pleated cape, Bloodborne hunter hat, glowing amber eyes, bottle & goblet
  6. boss_throne_table.glb  - Upgraded Boss centerpiece (y=0, Boss at -Z facing +Z): carved altar, all 32 opening chess pieces, 2x 3-branch candelabras, 3.0m velvet Gothic throne, hooded Boss with iron spike crown & glowing eyes

Coordinate convention:
  Geometry is authored natively in Godot coordinates (X right, Y up, Z front/back)
  and rotated +90 deg around X before Blender glTF export (export_yup=True),
  yielding exact 1:1 Godot meters and orientations.

Run with:
  & "E:\\blender\\blender.exe" --background --python E:\\ChessToDie\\tools\\blender\\generate_tavern_hero_props.py
"""

import math
import os
import bpy
import bmesh
from mathutils import Matrix, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "assets", "models", "tavern")


# ---------------------------------------------------------------------------
# Color & Principled BSDF PBR Material Helpers (Blender 5.3.0 compatible)
# ---------------------------------------------------------------------------
def hex_to_linear_rgba(hex_color: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    h = hex_color.lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0

    def to_lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (to_lin(r), to_lin(g), to_lin(b), alpha)


def create_pbr_material(
    name: str,
    base_hex: str,
    metallic: float = 0.05,
    roughness: float = 0.65,
    emission_hex: str | None = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out_node = nodes.new("ShaderNodeOutputMaterial")
    out_node.location = (300, 0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    bsdf.inputs["Base Color"].default_value = hex_to_linear_rgba(base_hex)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness

    if emission_hex and emission_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = hex_to_linear_rgba(emission_hex)
        elif "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = hex_to_linear_rgba(emission_hex)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength

    links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])
    return mat


class MaterialPalette:
    """Lazy per-scene material registry returning material slot indices."""

    SPECS = {
        # Woods
        "wood_dark":      ("#261710", 0.04, 0.64, None, 0.0),
        "wood_mid":       ("#422819", 0.04, 0.58, None, 0.0),
        "wood_oak":       ("#583722", 0.04, 0.56, None, 0.0),
        "wood_light":     ("#855C3A", 0.04, 0.54, None, 0.0),
        "wood_ebony":     ("#150E0C", 0.05, 0.46, None, 0.0),
        "wood_charred":   ("#14100F", 0.02, 0.90, None, 0.0),
        # Metals
        "bronze":         ("#A88040", 0.84, 0.30, None, 0.0),
        "brass":          ("#C49A48", 0.88, 0.26, None, 0.0),
        "iron":           ("#23252B", 0.86, 0.44, None, 0.0),
        "iron_dark":      ("#16171B", 0.90, 0.38, None, 0.0),
        # Stones
        "stone_dark":     ("#2B2A30", 0.06, 0.82, None, 0.0),
        "stone_mid":      ("#3A3840", 0.06, 0.78, None, 0.0),
        "stone_trim":     ("#4E4C56", 0.08, 0.72, None, 0.0),
        "stone_soot":     ("#151417", 0.02, 0.92, None, 0.0),
        "obsidian":       ("#18161E", 0.20, 0.38, None, 0.0),
        "ivory":          ("#D8CEBC", 0.02, 0.48, None, 0.0),
        # Leathers & Fabrics
        "leather":        ("#3B2014", 0.02, 0.60, None, 0.0),
        "leather_dark":   ("#28140C", 0.03, 0.56, None, 0.0),
        "cloth_dark":     ("#16131A", 0.02, 0.84, None, 0.0),
        "cloth_charcoal": ("#24202A", 0.02, 0.80, None, 0.0),
        "cloth_crimson":  ("#56121C", 0.02, 0.76, None, 0.0),
        "velvet_crimson": ("#68101E", 0.02, 0.86, None, 0.0),
        "cloth_shirt":    ("#DDD3C0", 0.00, 0.78, None, 0.0),
        "skin_shadow":    ("#271F23", 0.00, 0.74, None, 0.0),
        # Book Covers
        "book_red":       ("#5C161E", 0.02, 0.68, None, 0.0),
        "book_navy":      ("#162642", 0.02, 0.68, None, 0.0),
        "book_green":     ("#1B3B28", 0.02, 0.68, None, 0.0),
        "book_brown":     ("#472A18", 0.02, 0.66, None, 0.0),
        "book_tan":       ("#7A5936", 0.02, 0.70, None, 0.0),
        "book_plum":      ("#3C1B36", 0.02, 0.68, None, 0.0),
        "parchment":      ("#C8B48A", 0.00, 0.86, None, 0.0),
        # Glass & Wax
        "glass_red":      ("#5C0C18", 0.08, 0.10, None, 0.0),
        "glass_green":    ("#12482C", 0.08, 0.10, None, 0.0),
        "glass_clear":    ("#C8D4D8", 0.05, 0.08, None, 0.0),
        "wax":            ("#E8D9BC", 0.00, 0.64, None, 0.0),
        # Emissives
        "ember_red":      ("#B82408", 0.00, 0.55, "#FF2E08", 3.6),
        "flame_outer":    ("#FF6E14", 0.00, 0.25, "#FF5800", 5.2),
        "flame_core":     ("#FFF0A8", 0.00, 0.20, "#FFD45A", 7.2),
        "potion_glow":    ("#34E8C6", 0.04, 0.12, "#22D4B8", 4.4),
        "eye_amber":      ("#FFBC36", 0.00, 0.14, "#FFA618", 4.8),
        "eye_boss":       ("#FF3818", 0.00, 0.14, "#FF240C", 5.8),
    }

    def __init__(self, prefix: str) -> None:
        self.prefix = prefix
        self.index_map: dict[str, int] = {}
        self.materials: list[bpy.types.Material] = []

    def get(self, key: str) -> int:
        if key not in self.index_map:
            hex_c, met, rough, emit_c, emit_s = self.SPECS[key]
            mat = create_pbr_material(
                f"{self.prefix}_{key}",
                hex_c,
                metallic=met,
                roughness=rough,
                emission_hex=emit_c,
                emission_strength=emit_s,
            )
            self.index_map[key] = len(self.materials)
            self.materials.append(mat)
        return self.index_map[key]


# ---------------------------------------------------------------------------
# BMesh Geometry Primitives (authored in Godot coords: X right, Y up, Z front)
# ---------------------------------------------------------------------------
def _make_xform(
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> Matrix:
    return (
        Matrix.Translation(center)
        @ Matrix.Rotation(rot_euler[2], 4, "Z")
        @ Matrix.Rotation(rot_euler[1], 4, "Y")
        @ Matrix.Rotation(rot_euler[0], 4, "X")
        @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    )


def add_box(
    bm: bmesh.types.BMesh,
    size: tuple[float, float, float],
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
    mat_idx: int = 0,
    bevel: float = 0.0,
    bevel_segments: int = 1,
    smooth: bool = False,
) -> None:
    """Create a box (optionally beveled) in Godot space."""
    if bevel > 0.0:
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
        max_b = min(size[0], size[1], size[2]) * 0.42
        b_amt = min(bevel, max_b)
        bmesh.ops.bevel(
            tmp,
            geom=list(tmp.edges),
            offset=b_amt,
            offset_type="OFFSET",
            segments=bevel_segments,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
        xform = _make_xform(center, rot_euler)
        vert_map = {v: bm.verts.new(xform @ v.co) for v in tmp.verts}
        for f in tmp.faces:
            nf = bm.faces.new([vert_map[v] for v in f.verts])
            nf.material_index = mat_idx
            nf.smooth = smooth
        tmp.free()
    else:
        mat = _make_xform(center, rot_euler, size)
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
        verts = set(res["verts"])
        for f in bm.faces:
            if all(v in verts for v in f.verts):
                f.material_index = mat_idx
                f.smooth = smooth


def add_tapered_prism_y(
    bm: bmesh.types.BMesh,
    bottom_xz: tuple[float, float],
    top_xz: tuple[float, float],
    height: float,
    center_bottom: tuple[float, float, float],
    back_flush_z: float | None = None,
    mat_idx: int = 0,
    smooth: bool = False,
) -> None:
    """Create a 4-sided tapered prism rising along +Y. Optionally keep back face flush at z=back_flush_z."""
    cx, by, cz = center_bottom
    bw, bd = bottom_xz
    tw, td = top_xz

    if back_flush_z is not None:
        bz0, bz1 = back_flush_z - bd, back_flush_z
        tz0, tz1 = back_flush_z - td, back_flush_z
    else:
        bz0, bz1 = cz - bd * 0.5, cz + bd * 0.5
        tz0, tz1 = cz - td * 0.5, cz + td * 0.5

    b_pts = [
        bm.verts.new((cx - bw * 0.5, by, bz0)),
        bm.verts.new((cx + bw * 0.5, by, bz0)),
        bm.verts.new((cx + bw * 0.5, by, bz1)),
        bm.verts.new((cx - bw * 0.5, by, bz1)),
    ]
    t_pts = [
        bm.verts.new((cx - tw * 0.5, by + height, tz0)),
        bm.verts.new((cx + tw * 0.5, by + height, tz0)),
        bm.verts.new((cx + tw * 0.5, by + height, tz1)),
        bm.verts.new((cx - tw * 0.5, by + height, tz1)),
    ]

    faces = [
        (b_pts[0], b_pts[1], t_pts[1], t_pts[0]),
        (b_pts[1], b_pts[2], t_pts[2], t_pts[1]),
        (b_pts[2], b_pts[3], t_pts[3], t_pts[2]),
        (b_pts[3], b_pts[0], t_pts[0], t_pts[3]),
        (b_pts[3], b_pts[2], b_pts[1], b_pts[0]),
        (t_pts[0], t_pts[1], t_pts[2], t_pts[3]),
    ]
    for fverts in faces:
        f = bm.faces.new(fverts)
        f.material_index = mat_idx
        f.smooth = smooth


def add_lathe_y(
    bm: bmesh.types.BMesh,
    profile_ry: list[tuple[float, float]],
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
    segments: int = 18,
    mat_idx: int = 0,
    smooth: bool = True,
    cap_bottom: bool = True,
    cap_top: bool = True,
    scale_xz: tuple[float, float] = (1.0, 1.0),
    pleat_amp: float = 0.0,
    pleat_freq: int = 0,
) -> None:
    """Revolve a (radius, y) profile around the Y axis. Supports optional cloth pleats."""
    xform = _make_xform(center, rot_euler)
    rings: list[list[bmesh.types.BMVert]] = []
    n_prof = len(profile_ry)
    for pi, (r, y) in enumerate(profile_ry):
        t = pi / max(1, n_prof - 1)
        ring = []
        for s in range(segments):
            ang = 2.0 * math.pi * s / segments
            r_eff = r
            if pleat_amp > 0.0 and pleat_freq > 0 and r > 1e-4:
                r_eff += pleat_amp * (1.0 - 0.62 * t) * math.sin(ang * pleat_freq + t * 0.65)
            px = r_eff * math.cos(ang) * scale_xz[0]
            pz = r_eff * math.sin(ang) * scale_xz[1]
            ring.append(bm.verts.new(xform @ Vector((px, y, pz))))
        rings.append(ring)

    for pi in range(n_prof - 1):
        r0 = rings[pi]
        r1 = rings[pi + 1]
        for s in range(segments):
            sn = (s + 1) % segments
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_idx
            f.smooth = smooth

    if cap_bottom and profile_ry[0][0] > 1e-4:
        f = bm.faces.new(list(reversed(rings[0])))
        f.material_index = mat_idx
        f.smooth = False
    if cap_top and profile_ry[-1][0] > 1e-4:
        f = bm.faces.new(rings[-1])
        f.material_index = mat_idx
        f.smooth = False


def add_cylinder_y(
    bm: bmesh.types.BMesh,
    radius_bottom: float,
    radius_top: float,
    height: float,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
    segments: int = 14,
    mat_idx: int = 0,
    smooth: bool = True,
) -> None:
    half_h = height * 0.5
    add_lathe_y(
        bm,
        [(radius_bottom, -half_h), (radius_top, half_h)],
        center=center,
        rot_euler=rot_euler,
        segments=segments,
        mat_idx=mat_idx,
        smooth=smooth,
    )


def add_cylinder_between(
    bm: bmesh.types.BMesh,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    r0: float,
    r1: float,
    segments: int = 12,
    mat_idx: int = 0,
    smooth: bool = True,
) -> None:
    v0 = Vector(p0)
    v1 = Vector(p1)
    diff = v1 - v0
    length = diff.length
    if length < 1e-5:
        return
    mid = (v0 + v1) * 0.5
    up = Vector((0.0, 1.0, 0.0))
    quat = up.rotation_difference(diff.normalized())
    rot = quat.to_euler("XYZ")
    add_cylinder_y(
        bm,
        radius_bottom=r0,
        radius_top=r1,
        height=length,
        center=(mid.x, mid.y, mid.z),
        rot_euler=(rot.x, rot.y, rot.z),
        segments=segments,
        mat_idx=mat_idx,
        smooth=smooth,
    )


def add_sphere(
    bm: bmesh.types.BMesh,
    radius: float,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
    u_segments: int = 16,
    v_rings: int = 10,
    mat_idx: int = 0,
    smooth: bool = True,
) -> None:
    mat = Matrix.Translation(center) @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    res = bmesh.ops.create_uvsphere(
        bm, u_segments=u_segments, v_segments=v_rings, radius=radius, matrix=mat
    )
    verts = set(res["verts"])
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_idx
            f.smooth = smooth


def add_torus_y(
    bm: bmesh.types.BMesh,
    major_r: float,
    minor_r: float,
    major_seg: int = 24,
    minor_seg: int = 8,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
    mat_idx: int = 0,
    smooth: bool = True,
) -> None:
    xform = _make_xform(center, rot_euler)
    rings = []
    for i in range(major_seg):
        theta = 2.0 * math.pi * i / major_seg
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(minor_seg):
            phi = 2.0 * math.pi * j / minor_seg
            cp, sp = math.cos(phi), math.sin(phi)
            r = major_r + minor_r * cp
            p = xform @ Vector((r * ct, minor_r * sp, r * st))
            ring.append(bm.verts.new(p))
        rings.append(ring)

    for i in range(major_seg):
        inext = (i + 1) % major_seg
        for j in range(minor_seg):
            jnext = (j + 1) % minor_seg
            f = bm.faces.new((rings[i][j], rings[inext][j], rings[inext][jnext], rings[i][jnext]))
            f.material_index = mat_idx
            f.smooth = smooth


# ---------------------------------------------------------------------------
# Reusable Sub-Props (Candlesticks, Candelabras, Bottles, Tankards, Skulls, Chairs)
# ---------------------------------------------------------------------------
def add_flame(bm: bmesh.types.BMesh, pal: MaterialPalette, pos: tuple[float, float, float], scale: float = 1.0) -> None:
    bx, by, bz = pos
    m_fo = pal.get("flame_outer")
    m_fc = pal.get("flame_core")
    add_lathe_y(
        bm,
        [(0.004 * scale, 0.0), (0.016 * scale, 0.018 * scale), (0.012 * scale, 0.044 * scale), (0.002 * scale, 0.076 * scale)],
        center=(bx, by, bz), segments=10, mat_idx=m_fo, smooth=True,
    )
    add_lathe_y(
        bm,
        [(0.002 * scale, 0.006 * scale), (0.008 * scale, 0.022 * scale), (0.002 * scale, 0.046 * scale)],
        center=(bx, by, bz), segments=8, mat_idx=m_fc, smooth=True,
    )


def add_candlestick(
    bm: bmesh.types.BMesh,
    pal: MaterialPalette,
    base_pos: tuple[float, float, float],
    scale: float = 1.0,
) -> None:
    bx, by, bz = base_pos
    m_bronze = pal.get("bronze")
    m_wax = pal.get("wax")
    prof = [
        (0.068 * scale, 0.0), (0.064 * scale, 0.014 * scale), (0.042 * scale, 0.028 * scale),
        (0.018 * scale, 0.045 * scale), (0.014 * scale, 0.120 * scale), (0.026 * scale, 0.136 * scale),
        (0.015 * scale, 0.154 * scale), (0.052 * scale, 0.172 * scale), (0.048 * scale, 0.182 * scale),
        (0.022 * scale, 0.178 * scale),
    ]
    add_lathe_y(bm, prof, center=(bx, by, bz), segments=16, mat_idx=m_bronze, smooth=True)
    candle_h = 0.14 * scale
    add_lathe_y(
        bm,
        [(0.021 * scale, 0.176 * scale), (0.020 * scale, 0.176 * scale + candle_h * 0.85), (0.016 * scale, 0.176 * scale + candle_h)],
        center=(bx, by, bz), segments=14, mat_idx=m_wax, smooth=True,
    )
    add_flame(bm, pal, (bx, by + 0.176 * scale + candle_h, bz), scale=scale)


def add_candelabra_3branch(
    bm: bmesh.types.BMesh,
    pal: MaterialPalette,
    base_pos: tuple[float, float, float],
    scale: float = 1.0,
    yaw: float = 0.0,
) -> None:
    """Ornate 3-branch Gothic bronze candelabra with curved arms & 3 glowing candles."""
    tmp = bmesh.new()
    m_bronze = pal.get("bronze")
    m_wax = pal.get("wax")

    # Central pedestal & stem
    stem_prof = [
        (0.095, 0.0), (0.090, 0.020), (0.062, 0.042), (0.026, 0.072),
        (0.018, 0.190), (0.036, 0.220), (0.020, 0.250), (0.018, 0.340),
        (0.056, 0.365), (0.052, 0.378), (0.024, 0.374),
    ]
    add_lathe_y(tmp, stem_prof, center=(0.0, 0.0, 0.0), segments=18, mat_idx=m_bronze, smooth=True)

    # Central candle (tallest)
    add_cylinder_y(tmp, 0.020, 0.018, 0.16, center=(0.0, 0.452, 0.0), segments=14, mat_idx=m_wax)
    add_flame(tmp, pal, (0.0, 0.532, 0.0), scale=1.05)

    # Two curved scroll arms along +-X
    for sx in (-1.0, 1.0):
        pts = [
            (sx * 0.020, 0.240, 0.0),
            (sx * 0.090, 0.225, 0.0),
            (sx * 0.155, 0.255, 0.0),
            (sx * 0.185, 0.315, 0.0),
        ]
        for i in range(len(pts) - 1):
            add_cylinder_between(tmp, pts[i], pts[i + 1], 0.011, 0.009, segments=10, mat_idx=m_bronze)
        # Cup
        cup_prof = [(0.016, 0.312), (0.048, 0.332), (0.045, 0.342), (0.020, 0.338)]
        add_lathe_y(tmp, cup_prof, center=(sx * 0.185, 0.0, 0.0), segments=14, mat_idx=m_bronze, smooth=True)
        # Candle + flame
        add_cylinder_y(tmp, 0.018, 0.016, 0.135, center=(sx * 0.185, 0.405, 0.0), segments=12, mat_idx=m_wax)
        add_flame(tmp, pal, (sx * 0.185, 0.472, 0.0), scale=0.92)

    xform = _make_xform(base_pos, (0.0, yaw, 0.0), (scale, scale, scale))
    vmap = {v: bm.verts.new(xform @ v.co) for v in tmp.verts}
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        nf.material_index = f.material_index
        nf.smooth = f.smooth
    tmp.free()


def add_bottle(
    bm: bmesh.types.BMesh,
    pal: MaterialPalette,
    base_pos: tuple[float, float, float],
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
    glass_key: str = "glass_red",
    scale: float = 1.0,
) -> None:
    tmp = bmesh.new()
    m_glass = pal.get(glass_key)
    m_bronze = pal.get("bronze")
    m_wood = pal.get("wood_light")
    prof = [
        (0.041, 0.0), (0.043, 0.175), (0.036, 0.215),
        (0.017, 0.248), (0.015, 0.315), (0.019, 0.326), (0.014, 0.332),
    ]
    add_lathe_y(tmp, prof, segments=16, mat_idx=m_glass, smooth=True)
    add_cylinder_y(tmp, 0.0165, 0.0165, 0.022, center=(0.0, 0.310, 0.0), segments=12, mat_idx=m_bronze)
    add_cylinder_y(tmp, 0.012, 0.014, 0.022, center=(0.0, 0.340, 0.0), segments=10, mat_idx=m_wood)

    xform = _make_xform(base_pos, rot_euler, (scale, scale, scale))
    vmap = {v: bm.verts.new(xform @ v.co) for v in tmp.verts}
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        nf.material_index = f.material_index
        nf.smooth = f.smooth
    tmp.free()


def add_tankard(
    bm: bmesh.types.BMesh,
    pal: MaterialPalette,
    base_pos: tuple[float, float, float],
    yaw: float = 0.0,
) -> None:
    bx, by, bz = base_pos
    m_wood = pal.get("wood_oak")
    m_bronze = pal.get("bronze")
    prof = [(0.056, 0.0), (0.052, 0.08), (0.047, 0.160)]
    add_lathe_y(bm, prof, center=(bx, by, bz), segments=16, mat_idx=m_wood, smooth=True)
    add_torus_y(bm, 0.054, 0.0055, major_seg=16, minor_seg=6, center=(bx, by + 0.032, bz), mat_idx=m_bronze)
    add_torus_y(bm, 0.049, 0.0055, major_seg=16, minor_seg=6, center=(bx, by + 0.130, bz), mat_idx=m_bronze)
    hx = bx + math.cos(yaw) * 0.068
    hz = bz + math.sin(yaw) * 0.068
    add_box(bm, (0.028, 0.095, 0.016), center=(hx, by + 0.080, hz), rot_euler=(0.0, -yaw, 0.0), mat_idx=m_wood, bevel=0.004)


def add_skull(
    bm: bmesh.types.BMesh,
    pal: MaterialPalette,
    base_pos: tuple[float, float, float],
    yaw: float = 0.0,
    scale: float = 1.0,
) -> None:
    """Stylized Gothic ivory skull ornament (facing -Z when yaw=0)."""
    tmp = bmesh.new()
    m_ivory = pal.get("ivory")
    m_dark = pal.get("stone_soot")
    # Cranium
    add_sphere(tmp, 0.092, center=(0.0, 0.115, 0.010), scale=(0.90, 1.02, 1.08), u_segments=16, v_rings=12, mat_idx=m_ivory)
    # Cheekbones & jaw
    add_box(tmp, (0.115, 0.065, 0.095), center=(0.0, 0.052, -0.025), mat_idx=m_ivory, bevel=0.020, bevel_segments=2, smooth=True)
    # Eye sockets (facing -Z)
    for sx in (-0.034, 0.034):
        add_sphere(tmp, 0.024, center=(sx, 0.105, -0.072), scale=(1.0, 0.90, 0.65), u_segments=10, v_rings=8, mat_idx=m_dark)
    # Nasal cavity
    add_sphere(tmp, 0.014, center=(0.0, 0.075, -0.080), scale=(0.8, 1.2, 0.6), u_segments=8, v_rings=6, mat_idx=m_dark)

    xform = _make_xform(base_pos, (0.0, yaw, 0.0), (scale, scale, scale))
    vmap = {v: bm.verts.new(xform @ v.co) for v in tmp.verts}
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        nf.material_index = f.material_index
        nf.smooth = f.smooth
    tmp.free()


def add_turned_leg(
    bm: bmesh.types.BMesh,
    base_pos: tuple[float, float, float],
    height: float,
    radius: float,
    mat_idx: int,
    segments: int = 14,
) -> None:
    h = height
    r = radius
    prof = [
        (r * 0.85, 0.0), (r * 1.10, h * 0.05), (r * 0.72, h * 0.12),
        (r * 0.82, h * 0.25), (r * 1.16, h * 0.36), (r * 0.78, h * 0.44),
        (r * 0.95, h * 0.72), (r * 1.18, h * 0.80), (r * 0.88, h * 0.88), (r * 1.05, h),
    ]
    add_lathe_y(bm, prof, center=base_pos, segments=segments, mat_idx=mat_idx, smooth=True)


def add_gothic_chair(
    bm: bmesh.types.BMesh,
    pal: MaterialPalette,
    pos: tuple[float, float, float],
    yaw: float = 0.0,
    wood_key: str = "stone_dark",
    cushion_key: str = "velvet_crimson",
    trim_key: str = "bronze",
    height_scale: float = 1.08,
) -> None:
    tmp = bmesh.new()
    m_wood = pal.get(wood_key)
    m_cush = pal.get(cushion_key)
    m_trim = pal.get(trim_key)

    seat_w, seat_d, seat_y = 0.50, 0.48, 0.46
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            add_turned_leg(tmp, (sx * 0.21, 0.0, sz * 0.20), seat_y, 0.025, m_wood, segments=12)
    for sx in (-1.0, 1.0):
        add_cylinder_between(tmp, (sx * 0.21, 0.16, -0.20), (sx * 0.21, 0.16, 0.20), 0.015, 0.015, 10, m_wood)
    add_cylinder_between(tmp, (-0.21, 0.16, 0.0), (0.21, 0.16, 0.0), 0.016, 0.016, 10, m_wood)

    add_box(tmp, (seat_w, 0.058, seat_d), center=(0.0, seat_y, 0.0), mat_idx=m_wood, bevel=0.010)
    add_box(tmp, (seat_w - 0.06, 0.048, seat_d - 0.06), center=(0.0, seat_y + 0.038, 0.01), mat_idx=m_cush, bevel=0.018, bevel_segments=2, smooth=True)

    back_h = 0.76 * height_scale
    for sx in (-1.0, 1.0):
        add_cylinder_y(tmp, 0.025, 0.021, back_h, center=(sx * 0.21, seat_y + back_h * 0.5, -0.21), segments=12, mat_idx=m_wood)
        add_lathe_y(
            tmp,
            [(0.026, 0.0), (0.032, 0.032), (0.016, 0.068), (0.004, 0.115)],
            center=(sx * 0.21, seat_y + back_h, -0.21), segments=12, mat_idx=m_trim, smooth=True,
        )
    add_box(tmp, (0.42, 0.055, 0.034), center=(0.0, seat_y + 0.14, -0.21), mat_idx=m_wood, bevel=0.006)
    add_box(tmp, (0.44, 0.070, 0.038), center=(0.0, seat_y + back_h - 0.05, -0.21), mat_idx=m_wood, bevel=0.008)
    for x_off in (-0.11, 0.0, 0.11):
        add_box(tmp, (0.048 if x_off == 0.0 else 0.032, back_h - 0.22, 0.024), center=(x_off, seat_y + 0.14 + (back_h - 0.22) * 0.5, -0.21), mat_idx=m_wood, bevel=0.005)
    add_sphere(tmp, 0.024, center=(0.0, seat_y + back_h - 0.05, -0.19), scale=(1.0, 1.0, 0.5), mat_idx=m_trim)

    xform = _make_xform(pos, (0.0, yaw, 0.0))
    vmap = {v: bm.verts.new(xform @ v.co) for v in tmp.verts}
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        nf.material_index = f.material_index
        nf.smooth = f.smooth
    tmp.free()


# ---------------------------------------------------------------------------
# 1. stone_fireplace.glb
# ---------------------------------------------------------------------------
def build_stone_fireplace(bm: bmesh.types.BMesh, pal: MaterialPalette) -> None:
    """
    Gothic Ashlar Stone Fireplace:
      - Width: 3.20m (x: -1.60..+1.60), Height: 4.40m (y: 0.0..4.40)
      - Back flush at z = 0.0, protruding toward -Z up to -0.95m (hearth to -1.10m)
      - Arched stone firebox, iron grate/andirons, charred logs, glowing embers & multi-layer fire
      - Mantlepiece with 2 bronze candlesticks, Gothic mantle clock & ivory skull
      - Tapered stone chimney breast rising cleanly to ceiling y = 4.40m
    """
    m_stone = pal.get("stone_dark")
    m_mid = pal.get("stone_mid")
    m_trim = pal.get("stone_trim")
    m_soot = pal.get("stone_soot")
    m_iron = pal.get("iron")
    m_bronze = pal.get("bronze")
    m_char = pal.get("wood_charred")
    m_ember = pal.get("ember_red")
    m_fo = pal.get("flame_outer")
    m_fc = pal.get("flame_core")

    # 1. Stepped stone hearth base (y = 0.0..0.14)
    add_box(bm, (3.40, 0.09, 1.12), center=(0.0, 0.045, -0.56), mat_idx=m_stone, bevel=0.016)
    add_box(bm, (3.24, 0.05, 1.02), center=(0.0, 0.115, -0.51), mat_idx=m_trim, bevel=0.012)

    # 2. Inner firebox back & side walls (soot blackened)
    add_box(bm, (1.84, 1.54, 0.16), center=(0.0, 0.91, -0.08), mat_idx=m_soot)
    # Recessed herringbone/brick relief on firebox back wall
    for row in range(6):
        ry = 0.24 + row * 0.20
        for col in range(5):
            rx = -0.68 + col * 0.34 + (0.08 if row % 2 else 0.0)
            add_box(bm, (0.30, 0.16, 0.04), center=(rx, ry, -0.17), mat_idx=m_stone, bevel=0.008)

    # 3. Left & Right Ashlar Stone Jamb Piers (x = -1.60..-0.82 and +0.82..+1.60, y = 0.14..1.64, z = 0..-0.92)
    for side in (-1.0, 1.0):
        px = side * 1.21
        # Core structural pier
        add_box(bm, (0.78, 1.50, 0.90), center=(px, 0.89, -0.45), mat_idx=m_stone, bevel=0.014)
        # Engaged stone ashlar relief blocks (6 courses for rich silhouette)
        for c in range(6):
            cy = 0.265 + c * 0.25
            b_mat = m_mid if (c % 2 == 0) else m_stone
            bw = 0.82 if (c % 2 == 0) else 0.76
            add_box(bm, (bw, 0.22, 0.94), center=(px, cy, -0.47), mat_idx=b_mat, bevel=0.016)
        # Decorative carved stone corbel supporting mantle shelf
        add_box(bm, (0.28, 0.26, 0.22), center=(side * 1.25, 1.51, -0.96), mat_idx=m_trim, bevel=0.016)
        add_box(bm, (0.22, 0.18, 0.16), center=(side * 1.25, 1.32, -0.93), mat_idx=m_mid, bevel=0.014)

    # 4. Arched Gothic Firebox Opening (spanning x: -0.82..+0.82, spring y=1.08, crown y=1.52)
    # Stone spandrel fill above arch up to y=1.64
    add_box(bm, (1.68, 0.24, 0.90), center=(0.0, 1.52, -0.45), mat_idx=m_stone, bevel=0.012)
    # Radiating beveled stone voussoirs framing the front arch (-Z face around z = -0.86..-0.96)
    n_vous = 11
    arch_rx = 0.86
    arch_ry = 0.44
    spring_y = 1.04
    for i in range(n_vous):
        t = (i + 0.5) / n_vous
        ang = math.pi * (1.0 - t)  # left (pi) to right (0)
        vx = math.cos(ang) * arch_rx
        vy = spring_y + math.sin(ang) * arch_ry
        rot_z = ang - math.pi * 0.5
        is_key = (i == n_vous // 2)
        vw = 0.24 if is_key else 0.18
        vh = 0.28 if is_key else 0.20
        vd = 0.22 if is_key else 0.16
        add_box(
            bm,
            (vw, vh, vd),
            center=(vx, vy, -0.88),
            rot_euler=(0.0, 0.0, rot_z),
            mat_idx=m_trim if is_key else m_mid,
            bevel=0.014,
        )

    # 5. Thick Carved Stone Mantlepiece Shelf (y = 1.64..1.80, w = 3.36m, z = 0..-1.04)
    add_box(bm, (3.28, 0.07, 0.98), center=(0.0, 1.675, -0.49), mat_idx=m_mid, bevel=0.014)
    add_box(bm, (3.38, 0.10, 1.06), center=(0.0, 1.75, -0.53), mat_idx=m_trim, bevel=0.018, bevel_segments=2)
    # Bronze trim inlay along front of mantle
    add_box(bm, (3.34, 0.022, 0.03), center=(0.0, 1.75, -1.055), mat_idx=m_bronze, bevel=0.004)

    # 6. Tapered Gothic Stone Chimney Breast rising from y = 1.80 to y = 4.40 (touching ceiling!)
    add_tapered_prism_y(
        bm,
        bottom_xz=(2.68, 0.86),
        top_xz=(1.56, 0.56),
        height=2.50,
        center_bottom=(0.0, 1.80, 0.0),
        back_flush_z=0.0,
        mat_idx=m_stone,
    )
    # Stepped ashlar relief quoins & horizontal string courses up the chimney
    for ci, cy in enumerate((2.12, 2.58, 3.04, 3.50, 3.96)):
        t = (cy - 1.80) / 2.50
        w_at = 2.68 * (1.0 - t) + 1.56 * t
        d_at = 0.86 * (1.0 - t) + 0.56 * t
        # Corner quoin stones left & right
        for side in (-1.0, 1.0):
            add_box(bm, (0.28, 0.24, 0.26), center=(side * (w_at * 0.5 - 0.06), cy, -d_at + 0.08), mat_idx=m_trim if ci % 2 == 0 else m_mid, bevel=0.014)
    # Mid chimney cornice molding
    add_box(bm, (2.22, 0.10, 0.78), center=(0.0, 3.00, -0.39), mat_idx=m_trim, bevel=0.016)
    # Ceiling crown cornice reaching exact y = 4.40m
    add_box(bm, (1.72, 0.12, 0.64), center=(0.0, 4.34, -0.32), mat_idx=m_trim, bevel=0.016)

    # Ornate wrought-iron & bronze Gothic crest shield mounted on chimney breast (y = 2.48)
    shield_z = -0.78
    add_box(bm, (0.48, 0.56, 0.06), center=(0.0, 2.48, shield_z), rot_euler=(math.radians(-6.5), 0.0, 0.0), mat_idx=m_iron, bevel=0.014)
    add_box(bm, (0.34, 0.42, 0.05), center=(0.0, 2.48, shield_z - 0.025), rot_euler=(math.radians(-6.5), 0.0, 0.0), mat_idx=m_bronze, bevel=0.010)
    add_sphere(bm, 0.065, center=(0.0, 2.48, shield_z - 0.05), scale=(1.0, 1.2, 0.5), mat_idx=m_iron)

    # 7. Mantlepiece Decor (at y = 1.80)
    add_candlestick(bm, pal, (-1.28, 1.80, -0.78), scale=1.25)
    add_candlestick(bm, pal, (1.28, 1.80, -0.78), scale=1.25)
    # Gothic bronze-trimmed mantle clock at center-left
    add_box(bm, (0.32, 0.05, 0.18), center=(-0.18, 1.825, -0.84), mat_idx=m_stone, bevel=0.010)
    add_box(bm, (0.24, 0.28, 0.14), center=(-0.18, 1.98, -0.84), mat_idx=pal.get("wood_dark"), bevel=0.012)
    add_lathe_y(bm, [(0.11, 0.0), (0.06, 0.08), (0.01, 0.14)], center=(-0.18, 2.12, -0.84), segments=6, mat_idx=m_bronze, smooth=False)
    # Clock face
    add_cylinder_y(bm, 0.082, 0.082, 0.02, center=(-0.18, 1.99, -0.915), rot_euler=(math.radians(90.0), 0.0, 0.0), segments=18, mat_idx=pal.get("parchment"))
    add_torus_y(bm, 0.084, 0.010, major_seg=20, minor_seg=6, center=(-0.18, 1.99, -0.920), rot_euler=(math.radians(90.0), 0.0, 0.0), mat_idx=m_bronze)
    # Ivory skull ornament beside clock
    add_skull(bm, pal, (0.28, 1.80, -0.82), yaw=math.radians(-18.0), scale=1.05)

    # 8. Inside Firebox: Wrought-Iron Grate, Andirons, Charred Logs, Glowing Embers & Roaring Flames
    # Forged iron fire grate bars
    for gx in (-0.54, -0.36, -0.18, 0.0, 0.18, 0.36, 0.54):
        add_box(bm, (0.028, 0.028, 0.52), center=(gx, 0.24, -0.46), mat_idx=m_iron, bevel=0.004)
    add_box(bm, (1.16, 0.036, 0.036), center=(0.0, 0.24, -0.70), mat_idx=m_iron, bevel=0.006)
    add_box(bm, (1.16, 0.036, 0.036), center=(0.0, 0.24, -0.24), mat_idx=m_iron, bevel=0.006)
    # 2 Wrought-iron Gothic andirons (fire dogs)
    for sx in (-0.58, 0.58):
        add_cylinder_y(bm, 0.032, 0.022, 0.42, center=(sx, 0.35, -0.74), segments=12, mat_idx=m_iron)
        add_sphere(bm, 0.048, center=(sx, 0.58, -0.74), mat_idx=m_bronze)
        add_box(bm, (0.04, 0.12, 0.16), center=(sx, 0.20, -0.74), mat_idx=m_iron, bevel=0.008)

    # Glowing ember coal bed under logs
    ember_positions = [
        (-0.34, 0.27, -0.46, 0.11), (-0.14, 0.28, -0.42, 0.13), (0.06, 0.29, -0.48, 0.14),
        (0.26, 0.28, -0.44, 0.12), (-0.22, 0.27, -0.56, 0.10), (0.16, 0.27, -0.55, 0.11),
        (0.0, 0.27, -0.36, 0.12),
    ]
    for ex, ey, ez, er in ember_positions:
        add_sphere(bm, er, center=(ex, ey, ez), scale=(1.2, 0.48, 1.0), u_segments=10, v_rings=6, mat_idx=m_ember, smooth=False)

    # 5 Charred wooden logs stacked in pyramid
    logs = [
        ((-0.44, 0.31, -0.44), (0.44, 0.31, -0.48), 0.068, 0.062),
        ((-0.40, 0.33, -0.56), (0.38, 0.34, -0.52), 0.062, 0.058),
        ((-0.36, 0.32, -0.34), (0.34, 0.33, -0.38), 0.058, 0.055),
        ((-0.30, 0.36, -0.52), (0.24, 0.52, -0.40), 0.056, 0.050),
        ((0.32, 0.36, -0.54), (-0.22, 0.54, -0.42), 0.054, 0.048),
    ]
    for p0, p1, r0, r1 in logs:
        add_cylinder_between(bm, p0, p1, r0, r1, segments=10, mat_idx=m_char)

    # Multi-layered roaring fire flames (Emission orange-red outer + yellow-white core)
    flame_clusters = [
        (0.0, 0.34, -0.46, 0.22, 0.72, 0.0),
        (-0.22, 0.33, -0.48, 0.16, 0.56, 0.14),
        (0.24, 0.33, -0.45, 0.17, 0.58, -0.12),
        (-0.10, 0.35, -0.40, 0.14, 0.50, -0.08),
        (0.12, 0.35, -0.52, 0.15, 0.52, 0.10),
    ]
    for fx, fy, fz, fr, fh, tilt in flame_clusters:
        outer_p = [
            (fr * 0.65, 0.0), (fr * 1.05, fh * 0.20), (fr * 0.82, fh * 0.48),
            (fr * 0.42, fh * 0.78), (0.008, fh),
        ]
        add_lathe_y(
            bm, outer_p, center=(fx, fy, fz), rot_euler=(0.0, 0.0, tilt),
            segments=12, mat_idx=m_fo, smooth=True, pleat_amp=fr * 0.22, pleat_freq=5,
        )
        core_p = [
            (fr * 0.38, 0.02), (fr * 0.62, fh * 0.18), (fr * 0.40, fh * 0.45), (0.005, fh * 0.66),
        ]
        add_lathe_y(
            bm, core_p, center=(fx, fy, fz), rot_euler=(0.0, 0.0, tilt * 0.6),
            segments=10, mat_idx=m_fc, smooth=True,
        )


# ---------------------------------------------------------------------------
# 2. oak_barrel_cluster.glb
# ---------------------------------------------------------------------------
def _add_single_oak_barrel(
    bm: bmesh.types.BMesh,
    pal: MaterialPalette,
    center_base: tuple[float, float, float],
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
    height: float = 0.92,
    belly_r: float = 0.32,
    end_r: float = 0.255,
    add_spigot: bool = True,
    spigot_on_top_head: bool = False,
) -> None:
    """Detailed curved oak barrel with recessed lids, 4 riveted iron hoops & brass spigot."""
    tmp = bmesh.new()
    m_oak = pal.get("wood_oak")
    m_dark = pal.get("wood_dark")
    m_iron = pal.get("iron")
    m_brass = pal.get("brass")

    # Curved barrel stave body (smooth 24-seg lathe with slight stave fluting)
    n_steps = 10
    prof = []
    for i in range(n_steps + 1):
        t = i / n_steps
        y = t * height
        bulge = math.sin(t * math.pi)
        r = end_r + (belly_r - end_r) * (bulge ** 0.78)
        prof.append((r, y))
    add_lathe_y(tmp, prof, segments=24, mat_idx=m_oak, smooth=True, cap_bottom=True, cap_top=True, pleat_amp=0.004, pleat_freq=18)

    # Recessed top & bottom oak rims (chime lip)
    add_torus_y(tmp, end_r - 0.012, 0.015, major_seg=24, minor_seg=6, center=(0.0, height - 0.006, 0.0), mat_idx=m_dark)
    add_torus_y(tmp, end_r - 0.012, 0.015, major_seg=24, minor_seg=6, center=(0.0, 0.006, 0.0), mat_idx=m_dark)

    # 4 Forged iron hoops with bronze/iron rivets
    for ht in (0.10, 0.33, 0.67, 0.90):
        hy = ht * height
        bulge = math.sin(ht * math.pi)
        hr = end_r + (belly_r - end_r) * (bulge ** 0.78) + 0.006
        add_cylinder_y(tmp, hr, hr, 0.042, center=(0.0, hy, 0.0), segments=24, mat_idx=m_iron, smooth=True)
        # 8 Rivets around each hoop
        for ri in range(8):
            ang = 2.0 * math.pi * ri / 8.0
            add_sphere(tmp, 0.009, center=(math.cos(ang) * (hr + 0.004), hy, math.sin(ang) * (hr + 0.004)), u_segments=8, v_rings=6, mat_idx=m_brass)

    # Wooden bung plug on side
    add_cylinder_y(tmp, 0.022, 0.020, 0.028, center=(belly_r + 0.004, height * 0.50, 0.0), rot_euler=(0.0, 0.0, math.radians(90.0)), segments=10, mat_idx=m_dark)

    # Brass tap / spigot
    if add_spigot:
        if spigot_on_top_head:
            # Protruding along +Y from barrel head (ideal when barrel is horizontal)
            add_cylinder_y(tmp, 0.022, 0.016, 0.11, center=(0.0, height + 0.045, -0.09), segments=12, mat_idx=m_brass)
            add_cylinder_y(tmp, 0.012, 0.010, 0.055, center=(0.0, height + 0.085, -0.115), rot_euler=(math.radians(90.0), 0.0, 0.0), segments=10, mat_idx=m_brass)
            # T-valve handle
            add_box(tmp, (0.075, 0.014, 0.014), center=(0.0, height + 0.075, -0.05), mat_idx=m_brass, bevel=0.003)
        else:
            # Protruding from front side (-Z) near lower third
            sz = -(end_r + (belly_r - end_r) * (math.sin(0.24 * math.pi) ** 0.78))
            add_cylinder_y(tmp, 0.020, 0.015, 0.10, center=(0.0, height * 0.24, sz - 0.04), rot_euler=(math.radians(90.0), 0.0, 0.0), segments=12, mat_idx=m_brass)
            add_cylinder_y(tmp, 0.011, 0.009, 0.045, center=(0.0, height * 0.24 - 0.025, sz - 0.08), segments=10, mat_idx=m_brass)
            add_box(tmp, (0.068, 0.014, 0.014), center=(0.0, height * 0.24 + 0.032, sz - 0.055), mat_idx=m_brass, bevel=0.003)

    xform = _make_xform(center_base, rot_euler)
    vmap = {v: bm.verts.new(xform @ v.co) for v in tmp.verts}
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        nf.material_index = f.material_index
        nf.smooth = f.smooth
    tmp.free()


def build_oak_barrel_cluster(bm: bmesh.types.BMesh, pal: MaterialPalette) -> None:
    """
    Cluster of 3 Curved Oak Aging Barrels:
      - Footprint ~1.32m x 1.18m, Total Height ~1.54m, base at y = 0
      - 2 upright barrels + 1 horizontal barrel resting on a heavy timber rack
      - Wine bottle + wooden tankard placed atop the front upright barrel
    """
    m_wood = pal.get("wood_dark")
    m_iron = pal.get("iron")

    # Upright Barrel 1 (front-left)
    _add_single_oak_barrel(
        bm, pal, center_base=(-0.34, 0.0, -0.18), rot_euler=(0.0, math.radians(14.0), 0.0),
        height=0.92, belly_r=0.315, end_r=0.25, add_spigot=True, spigot_on_top_head=False,
    )
    # Upright Barrel 2 (right-back)
    _add_single_oak_barrel(
        bm, pal, center_base=(0.35, 0.0, 0.10), rot_euler=(0.0, math.radians(-28.0), 0.0),
        height=0.92, belly_r=0.315, end_r=0.25, add_spigot=False,
    )

    # Heavy Timber Cradle Rack spanning across the 2 upright barrels (y = 0.92..1.04)
    add_box(bm, (0.86, 0.065, 0.14), center=(0.04, 0.952, -0.04), rot_euler=(0.0, math.radians(-18.0), 0.0), mat_idx=m_wood, bevel=0.010)
    for sx in (-0.22, 0.28):
        # Curved saddle chocks holding the horizontal barrel
        add_box(bm, (0.14, 0.14, 0.56), center=(sx, 0.99, -0.02), mat_idx=m_wood, bevel=0.012)
        add_box(bm, (0.16, 0.03, 0.58), center=(sx, 0.925, -0.02), mat_idx=m_iron, bevel=0.005)

    # Horizontal Barrel 3 resting atop the cradle (center y = 1.24, top reaches y = 1.54m!)
    # Rotate -90 deg around X so barrel +Y points toward -Z (spigot head faces front -Z!)
    _add_single_oak_barrel(
        bm, pal, center_base=(0.04, 1.24, 0.42), rot_euler=(math.radians(-90.0), math.radians(8.0), 0.0),
        height=0.88, belly_r=0.30, end_r=0.24, add_spigot=True, spigot_on_top_head=True,
    )

    # Wine bottle & wooden tankard resting cleanly on the front-left upright barrel lid (y = 0.92)
    add_bottle(bm, pal, (-0.44, 0.92, -0.26), glass_key="glass_green", scale=0.96)
    add_tankard(bm, pal, (-0.24, 0.92, -0.30), yaw=math.radians(55.0))


# ---------------------------------------------------------------------------
# 3. gothic_bookshelf.glb
# ---------------------------------------------------------------------------
def build_gothic_bookshelf(bm: bmesh.types.BMesh, pal: MaterialPalette) -> None:
    """
    Tall Dark Oak Gothic Bookshelf:
      - Width: 1.75m (x: -0.875..+0.875), Height: 2.85m (y: 0.0..2.85), Depth: 0.48m
      - Back flush at z = 0.0, front facing -Z (z: 0.0..-0.48)
      - 5 shelves packed with ~48 varied leather-bound books (natural tilts, gold spine bands)
      - Glowing arcane potion orb + melting wax candle on shelves
      - Crowned with Gothic pointed-arch cornice & bronze finials
    """
    m_wood = pal.get("wood_dark")
    m_mid = pal.get("wood_mid")
    m_oak = pal.get("wood_oak")
    m_bronze = pal.get("bronze")
    m_parch = pal.get("parchment")
    m_wax = pal.get("wax")
    m_potion = pal.get("potion_glow")
    m_glass = pal.get("glass_clear")

    W = 1.75
    D = 0.48

    # Base plinth (y = 0.0..0.16)
    add_box(bm, (W + 0.04, 0.16, D + 0.04), center=(0.0, 0.08, -(D + 0.04) * 0.5), mat_idx=m_wood, bevel=0.014)
    # Recessed back panel (z = 0.0..-0.04)
    add_box(bm, (W - 0.08, 2.58, 0.04), center=(0.0, 1.38, -0.02), mat_idx=m_wood)
    # Left & right thick side panels + engaged Gothic pilasters
    for sx in (-1.0, 1.0):
        px = sx * (W * 0.5 - 0.045)
        add_box(bm, (0.09, 2.54, D), center=(px, 1.43, -D * 0.5), mat_idx=m_mid, bevel=0.012)
        # Front fluted pilaster & bronze cap
        add_box(bm, (0.11, 2.48, 0.08), center=(sx * (W * 0.5 - 0.045), 1.42, -D + 0.02), mat_idx=m_oak, bevel=0.010)
        add_box(bm, (0.13, 0.06, 0.10), center=(sx * (W * 0.5 - 0.045), 2.58, -D + 0.02), mat_idx=m_bronze, bevel=0.006)
        # Corner crown finials reaching y = 2.84m
        add_lathe_y(bm, [(0.042, 0.0), (0.048, 0.04), (0.022, 0.10), (0.005, 0.16)], center=(sx * (W * 0.5 - 0.04), 2.68, -D + 0.06), segments=10, mat_idx=m_bronze)

    # 5 Shelves + top cap shelf
    shelf_ys = (0.18, 0.66, 1.14, 1.62, 2.10)
    for sy in shelf_ys:
        add_box(bm, (W - 0.14, 0.042, D - 0.06), center=(0.0, sy, -(D - 0.02) * 0.5), mat_idx=m_mid, bevel=0.008)
        # Decorative carved edge trim
        add_box(bm, (W - 0.16, 0.018, 0.022), center=(0.0, sy - 0.012, -D + 0.04), mat_idx=m_bronze, bevel=0.003)

    # Gothic Crown Cornice & Pointed Pediment (y = 2.58..2.85)
    add_box(bm, (W + 0.08, 0.10, D + 0.06), center=(0.0, 2.63, -(D + 0.06) * 0.5), mat_idx=m_mid, bevel=0.016)
    add_box(bm, (W + 0.02, 0.04, D + 0.02), center=(0.0, 2.57, -(D + 0.02) * 0.5), mat_idx=m_bronze, bevel=0.006)
    # Central Gothic pointed pediment crest reaching y = 2.85m
    add_box(bm, (0.68, 0.10, 0.12), center=(0.0, 2.71, -D + 0.06), mat_idx=m_oak, bevel=0.012)
    add_lathe_y(bm, [(0.16, 2.72), (0.08, 2.80), (0.012, 2.85)], center=(0.0, 0.0, -D + 0.06), segments=6, mat_idx=m_bronze, smooth=False)

    # Populate 48 Leather-Bound Books across the 5 shelves!
    book_colors = ("book_red", "book_navy", "book_green", "book_brown", "book_tan", "book_plum")
    book_mats = [pal.get(c) for c in book_colors]

    def add_book(bx: float, by: float, bz: float, bw: float, bh: float, bd: float, tilt_z: float, bmat: int, has_bands: bool = True) -> None:
        # Outer leather cover
        add_box(bm, (bw, bh, bd), center=(bx, by + bh * 0.5, bz), rot_euler=(0.0, 0.0, tilt_z), mat_idx=bmat, bevel=0.004)
        # Parchment page block slightly recessed on +Z/top
        add_box(bm, (bw * 0.72, bh * 0.92, bd * 0.88), center=(bx, by + bh * 0.5, bz + 0.012), rot_euler=(0.0, 0.0, tilt_z), mat_idx=m_parch)
        # Gold spine bands facing -Z
        if has_bands:
            for frac in (0.24, 0.76):
                add_box(
                    bm, (bw + 0.004, 0.012, 0.012),
                    center=(bx - math.sin(tilt_z) * (bh * (frac - 0.5)), by + bh * frac, bz - bd * 0.5),
                    rot_euler=(0.0, 0.0, tilt_z), mat_idx=m_bronze,
                )

    seed = 17
    for si, sy in enumerate(shelf_ys):
        base_y = sy + 0.021
        cur_x = -0.74
        # Reserve a prop slot on shelves 1 (potion orb) and 3 (melting candle)
        gap_min, gap_max = (99.0, 99.0)
        if si == 1:
            gap_min, gap_max = (0.18, 0.56)
        elif si == 3:
            gap_min, gap_max = (-0.54, -0.14)

        while cur_x < 0.72:
            seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
            r1 = (seed % 1000) / 1000.0
            seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
            r2 = (seed % 1000) / 1000.0

            bw = 0.042 + r1 * 0.030
            bh = 0.24 + r2 * 0.13
            bd = 0.24 + ((seed >> 4) % 100) / 1000.0
            bmat = book_mats[(seed >> 8) % len(book_mats)]

            # Skip prop gap
            if cur_x + bw > gap_min and cur_x < gap_max:
                cur_x = gap_max + 0.02
                continue
            if cur_x + bw > 0.74:
                break

            # Occasional natural leaning book near gaps or edges
            tilt = 0.0
            if (gap_min - cur_x < 0.12 and gap_min - cur_x > 0.0) or (0.74 - cur_x < 0.11):
                tilt = math.radians(-14.0 if r1 > 0.5 else 13.0)
                cur_x += 0.032

            bz = -0.22 - (bd * 0.5 - 0.12) * 0.45
            add_book(cur_x + bw * 0.5, base_y, bz, bw, bh, bd, tilt, bmat, has_bands=((seed % 3) != 0))
            cur_x += bw + 0.008 + (0.022 if abs(tilt) > 0.01 else 0.0)

    # Shelf 1 Prop: Glowing Arcane Potion Flask / Crystal Orb on Bronze Stand (x = 0.37, y = 0.681)
    px, py, pz = 0.37, shelf_ys[1] + 0.021, -0.26
    add_lathe_y(bm, [(0.075, 0.0), (0.068, 0.022), (0.032, 0.048), (0.056, 0.068)], center=(px, py, pz), segments=16, mat_idx=m_bronze)
    add_sphere(bm, 0.088, center=(px, py + 0.145, pz), u_segments=18, v_rings=12, mat_idx=m_potion)
    add_torus_y(bm, 0.098, 0.008, major_seg=20, minor_seg=6, center=(px, py + 0.145, pz), rot_euler=(math.radians(30.0), 0.0, math.radians(22.0)), mat_idx=m_bronze)
    add_cylinder_y(bm, 0.024, 0.028, 0.045, center=(px, py + 0.245, pz), segments=12, mat_idx=m_glass)

    # Shelf 3 Prop: Cluster of 2 Melting Wax Candles on Bronze Dish (x = -0.34, y = 1.641)
    cx, cy, cz = -0.34, shelf_ys[3] + 0.021, -0.28
    add_lathe_y(bm, [(0.11, 0.0), (0.12, 0.016), (0.10, 0.022)], center=(cx, cy, cz), segments=18, mat_idx=m_bronze)
    # Tall candle + melted wax drips
    add_cylinder_y(bm, 0.032, 0.028, 0.19, center=(cx - 0.025, cy + 0.115, cz), segments=14, mat_idx=m_wax)
    add_sphere(bm, 0.018, center=(cx - 0.048, cy + 0.16, cz - 0.01), scale=(0.6, 1.8, 0.6), mat_idx=m_wax)
    add_flame(bm, pal, (cx - 0.025, cy + 0.21, cz), scale=1.0)
    # Short candle beside it
    add_cylinder_y(bm, 0.026, 0.024, 0.11, center=(cx + 0.045, cy + 0.075, cz + 0.02), segments=12, mat_idx=m_wax)
    add_flame(bm, pal, (cx + 0.045, cy + 0.13, cz + 0.02), scale=0.80)


# ---------------------------------------------------------------------------
# 4. wainscot_panel.glb
# ---------------------------------------------------------------------------
def build_wainscot_panel(bm: bmesh.types.BMesh, pal: MaterialPalette) -> None:
    """
    Modular Gothic Oak Wall Wainscot Panel:
      - Length: 2.00m along X (-1.00..+1.00), Height: 1.15m (y: 0.0..1.15), Thickness: 0.10m (z: 0.0..+0.10)
      - Back flush at z = 0.0, front decorative relief facing +Z
      - Thick stepped baseboard, 3 recessed carved Gothic panels with bronze diamond studs, beveled chair-rail top
    """
    m_dark = pal.get("wood_dark")
    m_mid = pal.get("wood_mid")
    m_oak = pal.get("wood_oak")
    m_bronze = pal.get("bronze")

    # 1. Main backing board (x: -1.0..+1.0, y: 0.16..1.07, z: 0.0..0.040)
    add_box(bm, (2.00, 0.91, 0.040), center=(0.0, 0.615, 0.020), mat_idx=m_dark)

    # 2. Stepped Baseboard Plinth (y = 0.0..0.18, protruding to z = 0.092)
    add_box(bm, (2.00, 0.14, 0.092), center=(0.0, 0.070, 0.046), mat_idx=m_mid, bevel=0.010)
    add_box(bm, (2.00, 0.045, 0.074), center=(0.0, 0.160, 0.037), mat_idx=m_oak, bevel=0.010)

    # 3. Horizontal Rails (lower & upper framing rails)
    add_box(bm, (2.00, 0.075, 0.068), center=(0.0, 0.215, 0.034), mat_idx=m_mid, bevel=0.008)
    add_box(bm, (2.00, 0.075, 0.068), center=(0.0, 1.025, 0.034), mat_idx=m_mid, bevel=0.008)

    # 4. 4 Vertical Stiles framing 3 Recessed Gothic Panels
    for sx in (-0.96, -0.32, 0.32, 0.96):
        w = 0.08 if abs(sx) > 0.9 else 0.095
        add_box(bm, (w, 0.84, 0.072), center=(sx, 0.62, 0.036), mat_idx=m_mid, bevel=0.010)

    # 5. 3 Recessed Carved Gothic Panels (centered at x = -0.64, 0.0, +0.64)
    for px in (-0.64, 0.0, 0.64):
        # Outer stepped inner molding frame
        add_box(bm, (0.50, 0.68, 0.024), center=(px, 0.62, 0.052), mat_idx=m_oak, bevel=0.010)
        # Inner raised beveled center tablet
        add_box(bm, (0.38, 0.56, 0.022), center=(px, 0.62, 0.062), mat_idx=m_dark, bevel=0.012, bevel_segments=2)
        # Subtle Gothic lancet vertical rib & bronze diamond medallion
        add_box(bm, (0.026, 0.50, 0.016), center=(px, 0.62, 0.074), mat_idx=m_oak, bevel=0.004)
        add_box(bm, (0.068, 0.068, 0.018), center=(px, 0.62, 0.078), rot_euler=(0.0, 0.0, math.radians(45.0)), mat_idx=m_bronze, bevel=0.004)

    # 6. Beveled Chair-Rail Top Molding (y = 1.06..1.15, protruding to exact z = 0.100)
    add_box(bm, (2.00, 0.036, 0.084), center=(0.0, 1.078, 0.042), mat_idx=m_oak, bevel=0.008)
    add_box(bm, (2.00, 0.056, 0.100), center=(0.0, 1.122, 0.050), mat_idx=m_mid, bevel=0.016, bevel_segments=2)


# ---------------------------------------------------------------------------
# 5. bartender_npc.glb (Upgraded Dark Gothic Hunter-Bartender)
# ---------------------------------------------------------------------------
def build_bartender_npc(bm: bmesh.types.BMesh, pal: MaterialPalette) -> None:
    """
    Upgraded Mysterious Dark Gothic Bartender (y = 0, facing -X, height ~1.84m):
      - Tailored crimson waistcoat with 5 bronze buttons & brass pocket-watch chain
      - Dark brown leather bartender apron with waist/neck straps & antique bronze buckles
      - Softly pleated shoulder mantle/cloak + high upturned coat collar
      - Ivory cravat scarf with bronze pin
      - Articulated arms: right hand holding slender ruby wine bottle, left hand wiping a stemmed crystal goblet with white bar cloth
      - Sculpted shadowed face + glowing amber eyes under a sharp Bloodborne/Van Helsing Gothic hunter hat with feather plume
    """
    m_cloak = pal.get("cloth_dark")
    m_char = pal.get("cloth_charcoal")
    m_vest = pal.get("cloth_crimson")
    m_shirt = pal.get("cloth_shirt")
    m_leather = pal.get("leather")
    m_ldark = pal.get("leather_dark")
    m_bronze = pal.get("bronze")
    m_brass = pal.get("brass")
    m_skin = pal.get("skin_shadow")
    m_eye = pal.get("eye_amber")
    m_glass = pal.get("glass_clear")

    # 1. Leather Boots & Lower Trousers (y = 0.0..0.46)
    for sz in (-0.11, 0.11):
        add_lathe_y(bm, [(0.068, 0.0), (0.062, 0.11), (0.058, 0.36)], center=(0.0, 0.0, sz), segments=16, mat_idx=m_ldark)
        add_sphere(bm, 0.062, center=(-0.056, 0.042, sz), scale=(1.28, 0.65, 0.86), u_segments=14, v_rings=8, mat_idx=m_ldark)
        add_torus_y(bm, 0.060, 0.008, major_seg=14, minor_seg=6, center=(0.0, 0.32, sz), mat_idx=m_bronze)

    # 2. Flowing Pleated Gothic Longcoat Skirt (y = 0.14..0.95)
    coat_skirt = [
        (0.32, 0.14), (0.29, 0.35), (0.245, 0.58), (0.205, 0.82), (0.185, 0.95),
    ]
    add_lathe_y(
        bm, coat_skirt, center=(0.025, 0.0, 0.0), segments=32, mat_idx=m_cloak,
        smooth=True, scale_xz=(0.88, 1.08), pleat_amp=0.028, pleat_freq=10,
    )

    # 3. Sculpted Torso with Crimson Waistcoat (y = 0.92..1.45)
    torso_prof = [
        (0.175, 0.92), (0.186, 1.07), (0.222, 1.25), (0.238, 1.39), (0.145, 1.45),
    ]
    add_lathe_y(bm, torso_prof, center=(0.0, 0.0, 0.0), segments=28, mat_idx=m_vest, smooth=True, scale_xz=(0.76, 1.06))
    # 5 Bronze waistcoat buttons down front (-X)
    for by in (1.03, 1.11, 1.19, 1.27, 1.35):
        add_sphere(bm, 0.011, center=(-0.165, by, 0.0), u_segments=10, v_rings=6, mat_idx=m_brass)
    # Brass pocket-watch chain draping across vest front
    for i in range(6):
        t = i / 5.0
        cz = 0.01 + t * 0.13
        cy = 1.13 - math.sin(t * math.pi) * 0.045
        cx = -0.162 + (t * t) * 0.032
        add_sphere(bm, 0.008, center=(cx, cy, cz), u_segments=8, v_rings=6, mat_idx=m_brass)

    # 4. Dark Brown Leather Bartender Apron with Bronze Buckles (front -X, y = 0.36..1.30)
    # Lower apron bib draping over front of coat
    add_box(bm, (0.028, 0.62, 0.36), center=(-0.195, 0.65, 0.0), rot_euler=(0.0, 0.0, math.radians(-5.5)), mat_idx=m_leather, bevel=0.010, bevel_segments=2, smooth=True)
    # Upper apron chest bib
    add_box(bm, (0.024, 0.32, 0.25), center=(-0.178, 1.12, 0.0), rot_euler=(0.0, 0.0, math.radians(4.0)), mat_idx=m_leather, bevel=0.008, smooth=True)
    # Apron leather waist belt + heavy bronze buckle
    add_torus_y(bm, major_r=0.184, minor_r=0.024, major_seg=26, minor_seg=8, center=(0.0, 0.96, 0.0), mat_idx=m_ldark)
    add_box(bm, (0.034, 0.062, 0.078), center=(-0.188, 0.96, 0.0), mat_idx=m_bronze, bevel=0.007)
    add_box(bm, (0.024, 0.034, 0.044), center=(-0.196, 0.96, 0.0), mat_idx=m_ldark, bevel=0.004)
    # Shoulder apron straps + 2 brass chest buckles
    for sz in (-0.095, 0.095):
        add_cylinder_between(bm, (-0.172, 1.26, sz), (-0.08, 1.42, sz * 1.15), 0.014, 0.014, 10, m_ldark)
        add_box(bm, (0.022, 0.034, 0.032), center=(-0.182, 1.25, sz), mat_idx=m_brass, bevel=0.004)

    # 5. Softly Pleated Gothic Shoulder Mantle / Capelet (y = 1.00..1.45)
    cape_prof = [
        (0.35, 1.02), (0.31, 1.20), (0.28, 1.36), (0.19, 1.45),
    ]
    add_lathe_y(
        bm, cape_prof, center=(0.055, 0.0, 0.0), segments=32, mat_idx=m_char,
        smooth=True, scale_xz=(0.74, 1.16), pleat_amp=0.026, pleat_freq=11,
    )
    # Shoulder mantle bronze clasp chain across chest
    add_sphere(bm, 0.022, center=(-0.13, 1.39, -0.11), mat_idx=m_bronze)
    add_sphere(bm, 0.022, center=(-0.13, 1.39, 0.11), mat_idx=m_bronze)

    # 6. Ivory-White Cravat Scarf & High Upturned Gothic Coat Collar (y = 1.38..1.56)
    add_lathe_y(bm, [(0.115, 1.40), (0.098, 1.46), (0.108, 1.52)], center=(0.0, 0.0, 0.0), segments=20, mat_idx=m_shirt, smooth=True)
    # Draped cravat fold at throat + ruby/bronze cravat pin
    add_box(bm, (0.042, 0.12, 0.072), center=(-0.125, 1.40, 0.0), mat_idx=m_shirt, bevel=0.016, bevel_segments=2, smooth=True)
    add_sphere(bm, 0.014, center=(-0.150, 1.42, 0.0), mat_idx=m_brass)
    # High upturned dark Gothic collar framing lower face
    add_lathe_y(bm, [(0.130, 1.42), (0.152, 1.555)], center=(0.025, 0.0, 0.0), segments=22, mat_idx=m_cloak, smooth=True, cap_top=False)

    # 7. Articulated Arms: Right holds Slender Wine Bottle, Left wipes Crystal Goblet
    # Right arm (z < 0)
    add_sphere(bm, 0.096, center=(0.0, 1.37, -0.24), scale=(0.96, 0.96, 1.05), mat_idx=m_cloak)
    add_cylinder_between(bm, (0.0, 1.37, -0.24), (-0.06, 1.13, -0.28), 0.068, 0.056, 16, m_cloak)
    add_sphere(bm, 0.056, center=(-0.06, 1.13, -0.28), mat_idx=m_cloak)
    add_cylinder_between(bm, (-0.06, 1.13, -0.28), (-0.28, 1.17, -0.20), 0.055, 0.044, 16, m_cloak)
    add_torus_y(bm, 0.048, 0.012, major_seg=14, minor_seg=6, center=(-0.27, 1.17, -0.20), rot_euler=(0.0, 0.0, math.radians(90.0)), mat_idx=m_shirt)
    add_sphere(bm, 0.042, center=(-0.31, 1.17, -0.19), scale=(1.1, 0.85, 0.9), mat_idx=m_ldark)
    # Slender ruby wine bottle held in right hand (slightly tilted)
    add_bottle(bm, pal, (-0.33, 1.05, -0.19), rot_euler=(0.0, 0.0, math.radians(8.0)), glass_key="glass_red", scale=0.98)

    # Left arm (z > 0) holding & wiping a stemmed crystal wine glass with white bar cloth
    add_sphere(bm, 0.096, center=(0.0, 1.37, 0.24), scale=(0.96, 0.96, 1.05), mat_idx=m_cloak)
    add_cylinder_between(bm, (0.0, 1.37, 0.24), (-0.05, 1.14, 0.28), 0.068, 0.056, 16, m_cloak)
    add_sphere(bm, 0.056, center=(-0.05, 1.14, 0.28), mat_idx=m_cloak)
    add_cylinder_between(bm, (-0.05, 1.14, 0.28), (-0.28, 1.19, 0.18), 0.055, 0.044, 16, m_cloak)
    add_torus_y(bm, 0.048, 0.012, major_seg=14, minor_seg=6, center=(-0.27, 1.19, 0.18), rot_euler=(0.0, 0.0, math.radians(90.0)), mat_idx=m_shirt)
    add_sphere(bm, 0.042, center=(-0.31, 1.19, 0.17), scale=(1.1, 0.85, 0.9), mat_idx=m_ldark)
    # Folded white bar towel draped over left wrist/hand
    add_box(bm, (0.055, 0.11, 0.085), center=(-0.31, 1.16, 0.21), rot_euler=(math.radians(14.0), 0.0, 0.0), mat_idx=m_shirt, bevel=0.016, smooth=True)
    # Stemmed crystal wine goblet held upright
    goblet_prof = [(0.038, 0.0), (0.010, 0.016), (0.008, 0.075), (0.046, 0.125), (0.042, 0.175)]
    add_lathe_y(bm, goblet_prof, center=(-0.33, 1.19, 0.15), segments=18, mat_idx=m_glass, smooth=True)

    # 8. Sculpted Shadowed Head & Deep Glowing Amber Eyes (y = 1.48..1.71)
    add_sphere(bm, 0.112, center=(-0.01, 1.59, 0.0), scale=(1.04, 1.14, 0.94), u_segments=20, v_rings=14, mat_idx=m_skin)
    # Subtle sculpted brow/jaw shadow
    add_box(bm, (0.055, 0.055, 0.082), center=(-0.088, 1.525, 0.0), mat_idx=m_skin, bevel=0.022, smooth=True)
    # Glowing amber eyes staring straight toward -X
    for sz in (-0.036, 0.036):
        add_sphere(bm, 0.014, center=(-0.114, 1.605, sz), scale=(0.65, 0.68, 1.25), u_segments=12, v_rings=8, mat_idx=m_eye)

    # 9. Sharp Gothic Hunter Hat (Bloodborne / Van Helsing vibe, y = 1.65..1.84)
    hat_tilt = math.radians(10.0)  # tilts front (-X) brim sharply down over upper face
    # Sculpted curved hunter brim (wider & slightly pinched/swept)
    hat_brim = [
        (0.11, 0.0), (0.21, -0.010), (0.31, -0.026), (0.34, -0.014),
        (0.335, -0.004), (0.22, 0.002), (0.11, 0.014),
    ]
    add_lathe_y(
        bm, hat_brim, center=(-0.015, 1.675, 0.0), rot_euler=(0.0, 0.0, hat_tilt),
        segments=32, mat_idx=m_cloak, smooth=True, scale_xz=(1.12, 0.94), pleat_amp=0.010, pleat_freq=3,
    )
    # Sharp tapered Gothic hunter crown
    hat_crown = [
        (0.126, 0.0), (0.118, 0.065), (0.104, 0.130), (0.078, 0.168), (0.002, 0.178),
    ]
    add_lathe_y(
        bm, hat_crown, center=(-0.015, 1.675, 0.0), rot_euler=(0.0, 0.0, hat_tilt),
        segments=28, mat_idx=m_cloak, smooth=True, scale_xz=(1.06, 0.94),
    )
    # Leather hatband + brass hunter buckle + dark crimson feather plume
    add_torus_y(bm, major_r=0.124, minor_r=0.015, major_seg=26, minor_seg=8, center=(-0.015, 1.692, 0.0), rot_euler=(0.0, 0.0, hat_tilt), mat_idx=m_leather)
    add_box(bm, (0.024, 0.040, 0.048), center=(-0.138, 1.676, 0.0), rot_euler=(0.0, 0.0, hat_tilt), mat_idx=m_brass, bevel=0.005)
    # Feather plume tucked on +Z side of hat
    add_lathe_y(
        bm, [(0.004, 0.0), (0.020, 0.08), (0.026, 0.18), (0.012, 0.27), (0.002, 0.31)],
        center=(0.04, 1.70, 0.12), rot_euler=(math.radians(24.0), 0.0, math.radians(-38.0)),
        segments=8, mat_idx=m_vest, smooth=True, scale_xz=(0.35, 1.0),
    )


# ---------------------------------------------------------------------------
# 6. boss_throne_table.glb (Upgraded Boss Altar + 32 Pieces + 3.0m Throne + Crowned Boss)
# ---------------------------------------------------------------------------
def _add_chess_piece(
    bm: bmesh.types.BMesh,
    piece_type: str,
    pos: tuple[float, float, float],
    mat_idx: int,
    trim_idx: int,
    tile: float,
) -> None:
    """Minimalist high-craft lathed chess piece for each of the 6 standard types."""
    px, py, pz = pos
    s = tile * 0.33
    if piece_type == "P":
        h = 0.056
        prof = [(s * 0.85, 0.0), (s * 0.78, h * 0.16), (s * 0.42, h * 0.36), (s * 0.32, h * 0.68), (s * 0.50, h * 0.82), (s * 0.18, h)]
        add_lathe_y(bm, prof, center=(px, py, pz), segments=10, mat_idx=mat_idx, smooth=True)
    elif piece_type == "R":
        h = 0.072
        prof = [(s * 0.92, 0.0), (s * 0.84, h * 0.16), (s * 0.56, h * 0.32), (s * 0.50, h * 0.74), (s * 0.76, h * 0.82), (s * 0.76, h), (s * 0.48, h)]
        add_lathe_y(bm, prof, center=(px, py, pz), segments=10, mat_idx=mat_idx, smooth=True)
    elif piece_type == "N":
        h = 0.078
        prof = [(s * 0.92, 0.0), (s * 0.82, h * 0.18), (s * 0.46, h * 0.42), (s * 0.44, h * 0.62)]
        add_lathe_y(bm, prof, center=(px, py, pz), segments=10, mat_idx=mat_idx, smooth=True)
        # Angled horse-head crest
        add_box(bm, (s * 0.68, h * 0.48, s * 0.95), center=(px, py + h * 0.72, pz), rot_euler=(math.radians(22.0), 0.0, 0.0), mat_idx=mat_idx, bevel=0.005, smooth=True)
    elif piece_type == "B":
        h = 0.086
        prof = [(s * 0.92, 0.0), (s * 0.84, h * 0.16), (s * 0.44, h * 0.34), (s * 0.36, h * 0.64), (s * 0.62, h * 0.78), (s * 0.42, h * 0.92), (s * 0.12, h)]
        add_lathe_y(bm, prof, center=(px, py, pz), segments=10, mat_idx=mat_idx, smooth=True)
    elif piece_type == "Q":
        h = 0.098
        prof = [(s * 0.96, 0.0), (s * 0.88, h * 0.15), (s * 0.46, h * 0.32), (s * 0.38, h * 0.68), (s * 0.72, h * 0.84), (s * 0.46, h * 0.92), (s * 0.18, h)]
        add_lathe_y(bm, prof, center=(px, py, pz), segments=12, mat_idx=mat_idx, smooth=True)
        add_torus_y(bm, s * 0.52, 0.004, major_seg=12, minor_seg=5, center=(px, py + h * 0.82, pz), mat_idx=trim_idx)
    elif piece_type == "K":
        h = 0.112
        prof = [(s * 1.00, 0.0), (s * 0.90, h * 0.14), (s * 0.48, h * 0.30), (s * 0.40, h * 0.66), (s * 0.70, h * 0.80), (s * 0.56, h * 0.88), (s * 0.24, h * 0.92)]
        add_lathe_y(bm, prof, center=(px, py, pz), segments=12, mat_idx=mat_idx, smooth=True)
        # Crown cross finial
        add_box(bm, (0.006, 0.022, 0.006), center=(px, py + h * 0.98, pz), mat_idx=trim_idx)
        add_box(bm, (0.016, 0.006, 0.006), center=(px, py + h * 0.99, pz), mat_idx=trim_idx)


def build_boss_throne_table(bm: bmesh.types.BMesh, pal: MaterialPalette) -> None:
    """
    Upgraded Dark Gothic Boss Room Centerpiece (y = 0, Boss seated at -Z facing +Z):
      - Carved Obsidian Altar Chess Table (2.40m x 1.50m, y = 0..0.86m) with relief edges
      - Raised 8x8 stone/obsidian chessboard + ALL 32 chess pieces in exact opening setup!
      - 2 Ornate 3-branch Antique Bronze Candelabras flanking the board
      - Towering 3.0m Spiked Gothic Throne at z = -1.45m with crimson velvet cushions & iron spikes
      - Seated Hooded Boss Entity in richly pleated cloak + forged black-iron spiked crown + glowing crimson eyes
      - Player's Gothic stone/velvet chair at z = +1.35m facing -Z
    """
    m_obs = pal.get("obsidian")
    m_stone = pal.get("stone_dark")
    m_trim = pal.get("stone_trim")
    m_bronze = pal.get("bronze")
    m_iron = pal.get("iron_dark")
    m_ivory = pal.get("ivory")
    m_cloak = pal.get("cloth_dark")
    m_velvet = pal.get("velvet_crimson")
    m_eye = pal.get("eye_boss")

    # === 1. CARVED OBSIDIAN ALTAR CHESS TABLE (2.40m x 1.50m, y = 0..0.86m) ===
    add_box(bm, (2.24, 0.12, 1.34), center=(0.0, 0.06, 0.0), mat_idx=m_stone, bevel=0.018)
    add_box(bm, (2.06, 0.08, 1.18), center=(0.0, 0.16, 0.0), mat_idx=m_trim, bevel=0.014)
    # 2 Heavy carved stone pedestal piers with Gothic relief pilasters
    for sx in (-0.74, 0.74):
        add_box(bm, (0.50, 0.56, 1.04), center=(sx, 0.48, 0.0), mat_idx=m_obs, bevel=0.016)
        add_box(bm, (0.56, 0.08, 1.10), center=(sx, 0.72, 0.0), mat_idx=m_trim, bevel=0.012)
        for sz in (-0.53, 0.53):
            add_box(bm, (0.18, 0.42, 0.032), center=(sx, 0.46, sz), mat_idx=m_bronze, bevel=0.006)
            for ox in (-0.16, 0.16):
                add_cylinder_y(bm, 0.028, 0.028, 0.48, center=(sx + ox, 0.46, sz), segments=10, mat_idx=m_trim)
    add_box(bm, (1.12, 0.36, 0.52), center=(0.0, 0.44, 0.0), mat_idx=m_stone, bevel=0.014)

    # Massive beveled obsidian tabletop + carved edge relief frieze
    add_box(bm, (2.40, 0.10, 1.50), center=(0.0, 0.81, 0.0), mat_idx=m_obs, bevel=0.022, bevel_segments=2)
    add_box(bm, (2.43, 0.024, 1.53), center=(0.0, 0.77, 0.0), mat_idx=m_bronze, bevel=0.005)
    # Relief medallions along front (+Z) & back (-Z) table edge
    for sz in (-0.755, 0.755):
        for rx in (-0.90, -0.45, 0.0, 0.45, 0.90):
            add_box(bm, (0.075, 0.055, 0.022), center=(rx, 0.81, sz), mat_idx=m_trim, bevel=0.006)
            add_sphere(bm, 0.016, center=(rx, 0.81, sz + (0.012 if sz > 0 else -0.012)), u_segments=8, v_rings=6, mat_idx=m_bronze)

    # Raised 8x8 Chessboard (board_size = 0.96m) + ALL 32 Opening Chess Pieces
    board_size = 0.96
    border = 0.048
    add_box(bm, (board_size + border * 2, 0.024, board_size + border * 2), center=(0.0, 0.872, 0.0), mat_idx=m_bronze, bevel=0.006)
    tile = board_size / 8.0
    start_x = -board_size * 0.5 + tile * 0.5
    start_z = -board_size * 0.5 + tile * 0.5
    for r in range(8):
        for c in range(8):
            tx = start_x + c * tile
            tz = start_z + r * tile
            is_light = (r + c) % 2 == 0
            add_box(bm, (tile * 0.96, 0.012, tile * 0.96), center=(tx, 0.886, tz), mat_idx=m_trim if is_light else m_obs, bevel=0.002)

    # Place all 32 pieces in exact chess opening positions:
    # Row 0 (z < 0, Boss side = Black): R N B Q K B N R; Row 1: 8 Pawns
    # Row 7 (z > 0, Player side = White): R N B Q K B N R; Row 6: 8 Pawns
    piece_y = 0.892
    back_rank = ("R", "N", "B", "Q", "K", "B", "N", "R")
    for c, ptype in enumerate(back_rank):
        tx = start_x + c * tile
        # Boss (Black) back rank & pawns
        _add_chess_piece(bm, ptype, (tx, piece_y, start_z + 0 * tile), m_obs, m_bronze, tile)
        _add_chess_piece(bm, "P",   (tx, piece_y, start_z + 1 * tile), m_obs, m_bronze, tile)
        # Player (White) pawns & back rank
        _add_chess_piece(bm, "P",   (tx, piece_y, start_z + 6 * tile), m_ivory, m_bronze, tile)
        _add_chess_piece(bm, ptype, (tx, piece_y, start_z + 7 * tile), m_ivory, m_bronze, tile)

    # 2 Ornate 3-Branch Antique Bronze Candelabras flanking the board
    add_candelabra_3branch(bm, pal, (-0.94, 0.86, -0.22), scale=1.08, yaw=math.radians(18.0))
    add_candelabra_3branch(bm, pal, (0.94, 0.86, -0.22), scale=1.08, yaw=math.radians(-18.0))

    # === 2. TOWERING 3.0m GOTHIC SPIKED THRONE at z = -1.45m (facing +Z) ===
    tz = -1.45
    # Stepped throne dais
    add_box(bm, (1.36, 0.14, 1.14), center=(0.0, 0.07, tz + 0.04), mat_idx=m_stone, bevel=0.018)
    # Throne seat pedestal & plush crimson velvet cushion
    add_box(bm, (0.96, 0.44, 0.84), center=(0.0, 0.36, tz), mat_idx=m_obs, bevel=0.016)
    add_box(bm, (0.82, 0.09, 0.72), center=(0.0, 0.605, tz + 0.04), mat_idx=m_velvet, bevel=0.026, bevel_segments=2, smooth=True)
    # Heavy carved armrests with bronze lion/claw spheres
    for sx in (-1.0, 1.0):
        add_box(bm, (0.16, 0.38, 0.84), center=(sx * 0.45, 0.74, tz + 0.04), mat_idx=m_stone, bevel=0.014)
        add_box(bm, (0.21, 0.075, 0.90), center=(sx * 0.45, 0.945, tz + 0.06), mat_idx=m_trim, bevel=0.014)
        add_sphere(bm, 0.068, center=(sx * 0.45, 0.955, tz + 0.49), mat_idx=m_bronze)

    # Towering Gothic throne backrest (z = tz - 0.36, rising to exact y = 3.00m!)
    bz = tz - 0.36
    add_box(bm, (1.02, 1.98, 0.16), center=(0.0, 1.56, bz), mat_idx=m_obs, bevel=0.018)
    # Deep crimson velvet backrest upholstery pad + bronze studs
    add_box(bm, (0.74, 1.54, 0.06), center=(0.0, 1.44, bz + 0.085), mat_idx=m_velvet, bevel=0.022, bevel_segments=2, smooth=True)
    for sy in (0.95, 1.35, 1.75, 2.08):
        for sx in (-0.30, 0.30):
            add_sphere(bm, 0.014, center=(sx, sy, bz + 0.115), u_segments=8, v_rings=6, mat_idx=m_bronze)

    # Twin side stone columns & outer Gothic spires + wrought-iron spikes
    for sx in (-1.0, 1.0):
        add_box(bm, (0.18, 2.18, 0.22), center=(sx * 0.50, 1.64, bz), mat_idx=m_stone, bevel=0.014)
        # Outer stone spire
        add_lathe_y(bm, [(0.088, 0.0), (0.046, 0.34), (0.008, 0.64)], center=(sx * 0.50, 2.18, bz), segments=6, mat_idx=m_trim, smooth=False)
        # Inner flanking iron spikes
        add_lathe_y(bm, [(0.058, 0.0), (0.028, 0.30), (0.005, 0.58)], center=(sx * 0.26, 2.34, bz), segments=6, mat_idx=m_iron, smooth=False)
        # Outward forged iron crown spikes along throne shoulders
        add_cylinder_between(bm, (sx * 0.50, 2.25, bz), (sx * 0.72, 2.58, bz + 0.04), 0.026, 0.005, 6, m_iron)

    # Central towering Gothic spire reaching exact y = 3.00m!
    add_lathe_y(bm, [(0.15, 0.0), (0.085, 0.36), (0.010, 0.74)], center=(0.0, 2.26, bz), segments=6, mat_idx=m_trim, smooth=False)
    # Ornate bronze occult halo ring behind Boss's head
    add_torus_y(bm, major_r=0.36, minor_r=0.024, major_seg=32, minor_seg=8, center=(0.0, 1.74, bz + 0.12), rot_euler=(math.radians(90.0), 0.0, 0.0), mat_idx=m_bronze)

    # === 3. SEATED HOODED BOSS ENTITY with FORGED IRON SPIKED CROWN (facing +Z) ===
    ez = tz + 0.02
    # Multi-layered pleated lower robe pooling over throne dais
    robe_lower = [
        (0.41, 0.14), (0.36, 0.36), (0.31, 0.56), (0.29, 0.72),
    ]
    add_lathe_y(
        bm, robe_lower, center=(0.0, 0.0, ez + 0.20), segments=32, mat_idx=m_cloak,
        smooth=True, scale_xz=(1.06, 0.84), pleat_amp=0.034, pleat_freq=10,
    )
    # Upper draped cloak torso
    boss_torso = [
        (0.29, 0.64), (0.28, 0.92), (0.33, 1.24), (0.36, 1.44), (0.21, 1.54),
    ]
    add_lathe_y(
        bm, boss_torso, center=(0.0, 0.0, ez - 0.06), segments=32, mat_idx=m_cloak,
        smooth=True, scale_xz=(1.10, 0.82), pleat_amp=0.026, pleat_freq=9,
    )
    # Layered Gothic shoulder mantle drapes
    mantle_prof = [(0.42, 1.18), (0.38, 1.34), (0.34, 1.46), (0.22, 1.53)]
    add_lathe_y(
        bm, mantle_prof, center=(0.0, 0.0, ez - 0.06), segments=28, mat_idx=m_cloak,
        smooth=True, scale_xz=(1.12, 0.78), pleat_amp=0.028, pleat_freq=10,
    )
    # Deep crimson velvet stole & bronze occult medallion clasp
    add_box(bm, (0.15, 0.76, 0.065), center=(0.0, 1.08, ez + 0.20), mat_idx=m_velvet, bevel=0.020, smooth=True)
    add_sphere(bm, 0.052, center=(0.0, 1.39, ez + 0.225), scale=(1.0, 1.0, 0.45), mat_idx=m_bronze)

    # Shrouded shoulders, draped sleeves & gauntleted hands gripping throne armrests
    for sx in (-1.0, 1.0):
        add_sphere(bm, 0.14, center=(sx * 0.35, 1.41, ez - 0.04), scale=(1.05, 0.90, 1.0), mat_idx=m_cloak)
        add_cylinder_between(bm, (sx * 0.35, 1.41, ez - 0.04), (sx * 0.44, 1.04, ez + 0.04), 0.098, 0.082, 16, m_cloak)
        add_cylinder_between(bm, (sx * 0.44, 1.04, ez + 0.04), (sx * 0.45, 1.00, ez + 0.39), 0.084, 0.066, 16, m_cloak)
        # Bronze cuff band + gauntleted hand
        add_torus_y(bm, 0.068, 0.012, major_seg=14, minor_seg=6, center=(sx * 0.45, 1.00, ez + 0.38), rot_euler=(math.radians(90.0), 0.0, 0.0), mat_idx=m_bronze)
        add_sphere(bm, 0.058, center=(sx * 0.45, 1.00, ez + 0.44), scale=(0.95, 0.78, 1.18), mat_idx=m_obs)

    # Deep pointed Gothic hood arching over void face (y = 1.48..1.94)
    hood_prof = [
        (0.22, 1.48), (0.24, 1.62), (0.21, 1.76), (0.125, 1.87), (0.02, 1.95),
    ]
    add_lathe_y(
        bm, hood_prof, center=(0.0, 0.0, ez - 0.04), rot_euler=(math.radians(10.0), 0.0, 0.0),
        segments=28, mat_idx=m_cloak, smooth=True, scale_xz=(0.94, 1.14), pleat_amp=0.018, pleat_freq=7,
    )
    # Shadow void inside hood
    add_sphere(bm, 0.128, center=(0.0, 1.67, ez + 0.02), scale=(0.88, 1.05, 0.95), mat_idx=m_obs)

    # Forged Black-Iron Spiked Crown resting atop the Boss's hood!
    crown_y = 1.80
    crown_z = ez + 0.02
    add_torus_y(bm, major_r=0.175, minor_r=0.018, major_seg=24, minor_seg=8, center=(0.0, crown_y, crown_z), rot_euler=(math.radians(8.0), 0.0, 0.0), mat_idx=m_iron)
    # 7 Sharp forged iron crown spikes radiating upward
    for i in range(7):
        ang = math.radians(-115.0 + i * (230.0 / 6.0))  # fan around front/sides toward +Z
        sx = math.sin(ang) * 0.175
        sz = math.cos(ang) * 0.175
        spike_h = 0.22 if i == 3 else (0.17 if i in (2, 4) else 0.13)
        add_cylinder_between(
            bm,
            (sx, crown_y, crown_z + sz),
            (sx * 1.18, crown_y + spike_h, crown_z + sz * 1.18),
            0.018, 0.003, segments=6, mat_idx=m_iron, smooth=False,
        )

    # 2 Piercing Glowing Crimson-Gold Boss Eyes staring straight toward +Z!
    for sx in (-0.043, 0.043):
        add_sphere(bm, 0.018, center=(sx, 1.69, ez + 0.140), scale=(1.28, 0.64, 0.60), u_segments=12, v_rings=8, mat_idx=m_eye)

    # === 4. PLAYER'S GOTHIC CHAIR at z = +1.35m (facing -Z) ===
    add_gothic_chair(
        bm, pal, pos=(0.0, 0.0, 1.35), yaw=math.pi,
        wood_key="stone_dark", cushion_key="velvet_crimson", trim_key="bronze", height_scale=1.10,
    )


# ---------------------------------------------------------------------------
# Export Pipeline (Godot coords -> Blender coords -> glTF Y-up GLB)
# ---------------------------------------------------------------------------
HERO_PROP_SPECS = [
    ("stone_fireplace.glb",    "StoneFireplace",    build_stone_fireplace),
    ("oak_barrel_cluster.glb", "OakBarrelCluster",  build_oak_barrel_cluster),
    ("gothic_bookshelf.glb",   "GothicBookshelf",   build_gothic_bookshelf),
    ("wainscot_panel.glb",     "WainscotPanel",     build_wainscot_panel),
    ("bartender_npc.glb",      "BartenderNPC",      build_bartender_npc),
    ("boss_throne_table.glb",  "BossThroneTable",   build_boss_throne_table),
]


def generate_hero_props() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    godot_to_blender = Matrix.Rotation(math.radians(90.0), 4, "X")

    for idx, (filename, obj_name, builder_fn) in enumerate(HERO_PROP_SPECS, start=1):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene

        pal = MaterialPalette(obj_name)
        bm = bmesh.new()
        builder_fn(bm, pal)

        # Convert from Godot (X right, Y up, Z front) to Blender (X right, Y back, Z up)
        bmesh.ops.transform(bm, matrix=godot_to_blender, verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

        mesh = bpy.data.meshes.new(obj_name + "_Mesh")
        bm.to_mesh(mesh)
        bm.free()

        for mat in pal.materials:
            mesh.materials.append(mat)

        obj = bpy.data.objects.new(obj_name, mesh)
        scene.collection.objects.link(obj)
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)

        out_path = os.path.join(OUTPUT_DIR, filename)
        bpy.ops.export_scene.gltf(
            filepath=out_path,
            export_format="GLB",
            use_selection=True,
            export_yup=True,
            export_materials="EXPORT",
            export_normals=True,
        )
        size_kb = os.path.getsize(out_path) / 1024.0
        print(f"[Ag4] ({idx:02d}/06) Exported: {out_path} ({size_kb:.1f} KB, mats={len(pal.materials)}, polys={len(mesh.polygons)})")

    print(f"[Ag4] All 6 Dark Gothic Hero Props & Upgraded Characters generated in {OUTPUT_DIR}")


if __name__ == "__main__":
    generate_hero_props()
