# E:\ChessToDie\tools\blender\generate_tavern_props.py
# Python / Blender 5.3.0 bpy / Chess to Die (Ag4 - Milestone 3A+: 10 Dark Gothic PBR Tavern, Corridor & Boss Room Props)
"""
Procedural Dark Gothic PBR 3D prop generator for Chess to Die:
  1. bar_counter.glb        - U-shaped dark oak bar counter + back liquor shelves, bottles, mugs, candlesticks
  2. bar_stool.glb          - Turned 4-leg Gothic bar stool + iron footrest + studded leather cushion
  3. practice_table.glb     - Carved practice chess table + 3D 8x8 board + mini pieces + candle + 2 Gothic chairs
  4. lantern_chandelier.glb - Wrought-iron wheel chandelier + 6 glowing candles + 4 chains to ceiling hook
  5. wall_torch.glb         - Wrought-iron Gothic wall sconce + wooden torch + multi-layer glowing flame
  6. gothic_arch.glb        - Ribbed pointed Gothic stone arch (clear span x: -1.8..+1.8, peak y = 4.25m)
  7. painting_frame.glb     - 2-tier carved dark oak frame + 4 antique bronze corners + parchment canvas
  8. qliphoth_stand.glb     - Carved wood/bronze altar stand holding Qliphoth card tilted 14 deg toward -X
  9. bartender_npc.glb      - Gothic bartender in vest, high collar, draped cloak, wide-brim hat, glowing amber eyes
 10. boss_throne_table.glb  - Obsidian altar chess table + 2.8m spiked Gothic throne + hooded Boss + player chair

Coordinate convention:
  Geometry is authored natively in Godot coordinates (X right, Y up, Z front/back)
  and rotated +90 deg around X before Blender glTF export (export_yup=True),
  yielding exact 1:1 Godot meters and orientations.

Run with:
  & "E:\\blender\\blender.exe" --background --python E:\\ChessToDie\\tools\\blender\\generate_tavern_props.py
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
        "wood_dark":     ("#2B1A12", 0.04, 0.64, None, 0.0),
        "wood_mid":      ("#462B1B", 0.04, 0.58, None, 0.0),
        "wood_light":    ("#7E5738", 0.04, 0.55, None, 0.0),
        "wood_ebony":    ("#17100D", 0.05, 0.48, None, 0.0),
        "bronze":        ("#A07A3C", 0.82, 0.32, None, 0.0),
        "iron":          ("#26282E", 0.85, 0.45, None, 0.0),
        "leather":       ("#3B2014", 0.02, 0.62, None, 0.0),
        "stone_dark":    ("#2C2B31", 0.08, 0.80, None, 0.0),
        "stone_trim":    ("#4A4852", 0.08, 0.74, None, 0.0),
        "obsidian":      ("#19171F", 0.18, 0.44, None, 0.0),
        "glass_red":     ("#540B16", 0.08, 0.12, None, 0.0),
        "glass_green":   ("#104028", 0.08, 0.12, None, 0.0),
        "glass_amber":   ("#783F0C", 0.08, 0.12, None, 0.0),
        "wax":           ("#E6D7B9", 0.00, 0.66, None, 0.0),
        "flame_outer":   ("#FF7A1A", 0.00, 0.25, "#FF6800", 4.5),
        "flame_core":    ("#FFF2B2", 0.00, 0.20, "#FFD866", 6.5),
        "parchment":     ("#C4AE84", 0.00, 0.85, None, 0.0),
        "cloth_dark":    ("#18141C", 0.02, 0.82, None, 0.0),
        "cloth_crimson": ("#4E141D", 0.02, 0.78, None, 0.0),
        "cloth_shirt":   ("#D1C6B4", 0.00, 0.80, None, 0.0),
        "skin_shadow":   ("#282024", 0.00, 0.76, None, 0.0),
        "eye_amber":     ("#FFB833", 0.00, 0.15, "#FFA41A", 4.2),
        "eye_boss":      ("#FF3B1F", 0.00, 0.15, "#FF2A10", 5.2),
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
        vert_map = {}
        for v in tmp.verts:
            vert_map[v.index] = bm.verts.new(xform @ v.co)
        for f in tmp.faces:
            nf = bm.faces.new([vert_map[v.index] for v in f.verts])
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


def add_lathe_y(
    bm: bmesh.types.BMesh,
    profile_ry: list[tuple[float, float]],
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
    segments: int = 16,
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
                r_eff += pleat_amp * (1.0 - 0.65 * t) * math.sin(ang * pleat_freq + t * 0.6)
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
    """Create a tapered cylinder along the segment p0 -> p1."""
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
    """Torus lying in the XZ plane (axis along Y)."""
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


def add_chain(
    bm: bmesh.types.BMesh,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    links: int = 10,
    link_r: float = 0.024,
    mat_idx: int = 0,
) -> None:
    v0 = Vector(p0)
    v1 = Vector(p1)
    diff = v1 - v0
    up = Vector((0.0, 1.0, 0.0))
    quat = up.rotation_difference(diff.normalized())
    for i in range(links):
        t = (i + 0.5) / links
        pos = v0.lerp(v1, t)
        twist = Matrix.Rotation(math.radians(90.0 if i % 2 == 0 else 0.0), 4, "Y")
        local_rot = (quat.to_matrix().to_4x4() @ twist @ Matrix.Rotation(math.radians(90.0), 4, "X")).to_euler("XYZ")
        add_torus_y(
            bm,
            major_r=link_r,
            minor_r=link_r * 0.28,
            major_seg=10,
            minor_seg=5,
            center=(pos.x, pos.y, pos.z),
            rot_euler=(local_rot.x, local_rot.y, local_rot.z),
            mat_idx=mat_idx,
            smooth=True,
        )


# ---------------------------------------------------------------------------
# Reusable Gothic Sub-Prop Builders
# ---------------------------------------------------------------------------
def add_candlestick(
    bm: bmesh.types.BMesh,
    pal: MaterialPalette,
    base_pos: tuple[float, float, float],
    scale: float = 1.0,
) -> None:
    """Ornate bronze candlestick + wax candle + 2-layer glowing flame."""
    bx, by, bz = base_pos
    m_bronze = pal.get("bronze")
    m_wax = pal.get("wax")
    m_fo = pal.get("flame_outer")
    m_fc = pal.get("flame_core")

    holder_profile = [
        (0.068 * scale, 0.0),
        (0.064 * scale, 0.014 * scale),
        (0.042 * scale, 0.028 * scale),
        (0.018 * scale, 0.045 * scale),
        (0.014 * scale, 0.115 * scale),
        (0.026 * scale, 0.132 * scale),
        (0.015 * scale, 0.150 * scale),
        (0.052 * scale, 0.168 * scale),
        (0.048 * scale, 0.178 * scale),
        (0.022 * scale, 0.174 * scale),
    ]
    add_lathe_y(bm, holder_profile, center=(bx, by, bz), segments=16, mat_idx=m_bronze, smooth=True)

    # Wax candle
    candle_h = 0.14 * scale
    candle_profile = [
        (0.021 * scale, 0.172 * scale),
        (0.020 * scale, 0.172 * scale + candle_h * 0.85),
        (0.017 * scale, 0.172 * scale + candle_h),
    ]
    add_lathe_y(bm, candle_profile, center=(bx, by, bz), segments=14, mat_idx=m_wax, smooth=True)

    # Glowing flame (teardrop outer + inner core)
    fy = by + 0.172 * scale + candle_h
    flame_o = [
        (0.004 * scale, 0.0),
        (0.015 * scale, 0.016 * scale),
        (0.012 * scale, 0.040 * scale),
        (0.002 * scale, 0.072 * scale),
    ]
    add_lathe_y(bm, flame_o, center=(bx, fy, bz), segments=10, mat_idx=m_fo, smooth=True)
    flame_c = [
        (0.002 * scale, 0.006 * scale),
        (0.008 * scale, 0.020 * scale),
        (0.002 * scale, 0.044 * scale),
    ]
    add_lathe_y(bm, flame_c, center=(bx, fy, bz), segments=8, mat_idx=m_fc, smooth=True)


def add_bottle(
    bm: bmesh.types.BMesh,
    pal: MaterialPalette,
    base_pos: tuple[float, float, float],
    style: int = 0,
    glass_key: str = "glass_red",
    scale: float = 1.0,
) -> None:
    """Lathed glass bottle with varied silhouette + cork/gold collar."""
    bx, by, bz = base_pos
    m_glass = pal.get(glass_key)
    m_bronze = pal.get("bronze")
    m_wood = pal.get("wood_light")

    if style % 3 == 0:
        # Classic tall wine bottle
        prof = [
            (0.042, 0.0), (0.043, 0.18), (0.038, 0.22),
            (0.018, 0.25), (0.016, 0.31), (0.019, 0.32), (0.015, 0.325),
        ]
        cork_y = 0.325
    elif style % 3 == 1:
        # Wide tavern rum / whiskey decanter
        prof = [
            (0.056, 0.0), (0.058, 0.13), (0.048, 0.17),
            (0.020, 0.20), (0.018, 0.25), (0.023, 0.26), (0.017, 0.265),
        ]
        cork_y = 0.265
    else:
        # Bulbous potion / dark ale flask
        prof = [
            (0.040, 0.0), (0.055, 0.07), (0.052, 0.14), (0.026, 0.19),
            (0.016, 0.23), (0.019, 0.25), (0.014, 0.255),
        ]
        cork_y = 0.255

    scaled = [(r * scale, y * scale) for (r, y) in prof]
    add_lathe_y(bm, scaled, center=(bx, by, bz), segments=14, mat_idx=m_glass, smooth=True)
    # Gold collar & cork
    add_cylinder_y(bm, 0.017 * scale, 0.017 * scale, 0.022 * scale, center=(bx, by + (cork_y - 0.015) * scale, bz), segments=12, mat_idx=m_bronze)
    add_cylinder_y(bm, 0.012 * scale, 0.014 * scale, 0.022 * scale, center=(bx, by + (cork_y + 0.008) * scale, bz), segments=10, mat_idx=m_wood)


def add_tankard(
    bm: bmesh.types.BMesh,
    pal: MaterialPalette,
    base_pos: tuple[float, float, float],
    yaw: float = 0.0,
) -> None:
    """Wooden tavern tankard with bronze bands and handle."""
    bx, by, bz = base_pos
    m_wood = pal.get("wood_mid")
    m_bronze = pal.get("bronze")
    prof = [(0.054, 0.0), (0.050, 0.08), (0.046, 0.155)]
    add_lathe_y(bm, prof, center=(bx, by, bz), segments=14, mat_idx=m_wood, smooth=True)
    add_torus_y(bm, 0.052, 0.005, major_seg=14, minor_seg=6, center=(bx, by + 0.03, bz), mat_idx=m_bronze)
    add_torus_y(bm, 0.048, 0.005, major_seg=14, minor_seg=6, center=(bx, by + 0.125, bz), mat_idx=m_bronze)
    # Handle
    hx = bx + math.cos(yaw) * 0.065
    hz = bz + math.sin(yaw) * 0.065
    add_box(bm, (0.028, 0.095, 0.016), center=(hx, by + 0.078, hz), rot_euler=(0.0, -yaw, 0.0), mat_idx=m_wood, bevel=0.004)


def add_turned_leg(
    bm: bmesh.types.BMesh,
    base_pos: tuple[float, float, float],
    height: float,
    radius: float,
    mat_idx: int,
    segments: int = 14,
) -> None:
    """Lathed Gothic furniture leg from y=0 to y=height."""
    h = height
    r = radius
    prof = [
        (r * 0.85, 0.0),
        (r * 1.10, h * 0.05),
        (r * 0.72, h * 0.11),
        (r * 0.82, h * 0.25),
        (r * 1.15, h * 0.36),
        (r * 0.78, h * 0.44),
        (r * 0.95, h * 0.72),
        (r * 1.18, h * 0.80),
        (r * 0.88, h * 0.88),
        (r * 1.05, h),
    ]
    add_lathe_y(bm, prof, center=base_pos, segments=segments, mat_idx=mat_idx, smooth=True)


def add_chessboard_3d(
    bm: bmesh.types.BMesh,
    pal: MaterialPalette,
    center_xz: tuple[float, float],
    base_y: float,
    board_size: float = 0.72,
    light_mat: str = "wood_light",
    dark_mat: str = "wood_ebony",
    frame_mat: str = "bronze",
    add_pieces: bool = True,
) -> None:
    """Raised 3D 8x8 chessboard with bronze border and optional mini lathed chess pieces."""
    cx, cz = center_xz
    m_frame = pal.get(frame_mat)
    m_light = pal.get(light_mat)
    m_dark = pal.get(dark_mat)

    border = 0.045
    total = board_size + border * 2.0
    add_box(bm, (total, 0.022, total), center=(cx, base_y + 0.011, cz), mat_idx=m_frame, bevel=0.006)

    tile = board_size / 8.0
    start_x = cx - board_size * 0.5 + tile * 0.5
    start_z = cz - board_size * 0.5 + tile * 0.5
    for r in range(8):
        for c in range(8):
            tx = start_x + c * tile
            tz = start_z + r * tile
            is_light = (r + c) % 2 == 0
            add_box(
                bm,
                (tile * 0.96, 0.012, tile * 0.96),
                center=(tx, base_y + 0.024, tz),
                mat_idx=m_light if is_light else m_dark,
                bevel=0.002,
            )

    if add_pieces:
        piece_y = base_y + 0.030
        # 12 decorative mini chess pieces across both ends
        placements = [
            (0, 1, True, 1.35), (0, 3, True, 1.55), (0, 4, True, 1.75),
            (0, 6, True, 1.30), (1, 2, True, 1.00), (1, 5, True, 1.00),
            (7, 1, False, 1.35), (7, 3, False, 1.55), (7, 4, False, 1.75),
            (7, 6, False, 1.30), (6, 2, False, 1.00), (6, 5, False, 1.00),
        ]
        for row, col, is_w, h_mul in placements:
            px = start_x + col * tile
            pz = start_z + row * tile
            p_mat = m_light if is_w else m_dark
            s = tile * 0.34
            h = 0.055 * h_mul
            prof = [
                (s * 0.95, 0.0), (s * 0.85, h * 0.16), (s * 0.45, h * 0.35),
                (s * 0.36, h * 0.68), (s * 0.62, h * 0.78), (s * 0.52, h * 0.92), (s * 0.22, h),
            ]
            add_lathe_y(bm, prof, center=(px, piece_y, pz), segments=10, mat_idx=p_mat, smooth=True)


def add_gothic_chair(
    bm: bmesh.types.BMesh,
    pal: MaterialPalette,
    pos: tuple[float, float, float],
    yaw: float = 0.0,
    wood_key: str = "wood_dark",
    cushion_key: str = "leather",
    trim_key: str = "bronze",
    height_scale: float = 1.0,
) -> None:
    """High-backed Gothic dining/chess chair facing +Z when yaw=0."""
    tmp = bmesh.new()
    m_wood = pal.get(wood_key)
    m_cush = pal.get(cushion_key)
    m_trim = pal.get(trim_key)

    seat_w = 0.48
    seat_d = 0.46
    seat_y = 0.46

    # 4 turned legs
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            add_turned_leg(tmp, (sx * 0.20, 0.0, sz * 0.19), seat_y, 0.024, m_wood, segments=12)

    # Lower H-stretchers
    for sx in (-1.0, 1.0):
        add_cylinder_between(tmp, (sx * 0.20, 0.16, -0.19), (sx * 0.20, 0.16, 0.19), 0.015, 0.015, 10, m_wood)
    add_cylinder_between(tmp, (-0.20, 0.16, 0.0), (0.20, 0.16, 0.0), 0.016, 0.016, 10, m_wood)

    # Seat frame & leather cushion
    add_box(tmp, (seat_w, 0.055, seat_d), center=(0.0, seat_y, 0.0), mat_idx=m_wood, bevel=0.010)
    add_box(tmp, (seat_w - 0.06, 0.045, seat_d - 0.06), center=(0.0, seat_y + 0.036, 0.01), mat_idx=m_cush, bevel=0.018, bevel_segments=2, smooth=True)

    # Tall Gothic backrest (at z = -0.20)
    back_h = 0.72 * height_scale
    for sx in (-1.0, 1.0):
        # Back upright posts
        add_cylinder_y(tmp, 0.024, 0.021, back_h, center=(sx * 0.20, seat_y + back_h * 0.5, -0.20), segments=12, mat_idx=m_wood)
        # Pointed Gothic finial
        add_lathe_y(
            tmp,
            [(0.025, 0.0), (0.030, 0.03), (0.016, 0.065), (0.004, 0.11)],
            center=(sx * 0.20, seat_y + back_h, -0.20),
            segments=12,
            mat_idx=m_trim,
            smooth=True,
        )

    # Backrest rails & central carved Gothic panel
    add_box(tmp, (0.40, 0.05, 0.032), center=(0.0, seat_y + 0.14, -0.20), mat_idx=m_wood, bevel=0.006)
    add_box(tmp, (0.42, 0.065, 0.036), center=(0.0, seat_y + back_h - 0.05, -0.20), mat_idx=m_wood, bevel=0.008)
    # 3 vertical Gothic lancet slats
    for x_off in (-0.11, 0.0, 0.11):
        add_box(tmp, (0.045 if x_off == 0.0 else 0.032, back_h - 0.22, 0.022), center=(x_off, seat_y + 0.14 + (back_h - 0.22) * 0.5, -0.20), mat_idx=m_wood, bevel=0.005)
    # Central bronze crest stud
    add_sphere(tmp, 0.024, center=(0.0, seat_y + back_h - 0.05, -0.18), scale=(1.0, 1.0, 0.5), mat_idx=m_trim)

    # Copy tmp into bm with transform
    xform = _make_xform(pos, (0.0, yaw, 0.0))
    vmap = {v.index: bm.verts.new(xform @ v.co) for v in tmp.verts}
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v.index] for v in f.verts])
        nf.material_index = f.material_index
        nf.smooth = f.smooth
    tmp.free()


# ---------------------------------------------------------------------------
# 1. bar_counter.glb
# ---------------------------------------------------------------------------
def build_bar_counter(bm: bmesh.types.BMesh, pal: MaterialPalette) -> None:
    m_wood = pal.get("wood_dark")
    m_mid = pal.get("wood_mid")
    m_light = pal.get("wood_light")
    m_bronze = pal.get("bronze")
    m_iron = pal.get("iron")

    # --- U-Shaped Front Bar Counter (front faces -X at x = -1.10, z in [-2.6, +2.6], height = 1.12) ---
    # Front wall main body: x in [-1.10, -0.52], z in [-2.55, +2.55], y in [0.0, 1.04]
    add_box(bm, (0.58, 1.04, 5.10), center=(-0.81, 0.52, 0.0), mat_idx=m_wood, bevel=0.012)
    # Plinth base molding along front
    add_box(bm, (0.64, 0.12, 5.20), center=(-0.82, 0.06, 0.0), mat_idx=m_mid, bevel=0.010)
    # Thick beveled oak countertop (y = 1.04..1.12, overhangs to x = -1.18)
    add_box(bm, (0.72, 0.08, 5.28), center=(-0.82, 1.08, 0.0), mat_idx=m_mid, bevel=0.018, bevel_segments=2)
    add_box(bm, (0.66, 0.03, 5.22), center=(-0.82, 1.03, 0.0), mat_idx=m_bronze, bevel=0.005)

    # Two side wings extending toward +X (x from -0.60 to +0.85) at z = -2.30 and z = +2.30
    for sz in (-1.0, 1.0):
        wz = sz * 2.28
        add_box(bm, (1.45, 1.04, 0.54), center=(0.12, 0.52, wz), mat_idx=m_wood, bevel=0.012)
        add_box(bm, (1.50, 0.12, 0.60), center=(0.12, 0.06, wz), mat_idx=m_mid, bevel=0.010)
        add_box(bm, (1.52, 0.08, 0.66), center=(0.12, 1.08, wz), mat_idx=m_mid, bevel=0.018, bevel_segments=2)
        # Wing outer carved panels
        for wx in (-0.28, 0.36):
            add_box(bm, (0.50, 0.68, 0.04), center=(wx, 0.56, wz + sz * 0.27), mat_idx=m_mid, bevel=0.010)
            add_box(bm, (0.38, 0.54, 0.03), center=(wx, 0.56, wz + sz * 0.29), mat_idx=m_wood, bevel=0.006)

    # 6 Carved recessed Gothic panels & fluted pilasters along front (-X face at x = -1.10)
    for i in range(6):
        pz = -2.05 + i * 0.82
        add_box(bm, (0.045, 0.72, 0.68), center=(-1.11, 0.56, pz), mat_idx=m_mid, bevel=0.010)
        add_box(bm, (0.035, 0.56, 0.52), center=(-1.13, 0.56, pz), mat_idx=m_wood, bevel=0.008)
        # Bronze center diamond medallion on each panel
        add_box(bm, (0.025, 0.11, 0.11), center=(-1.145, 0.56, pz), rot_euler=(math.radians(45.0), 0.0, 0.0), mat_idx=m_bronze, bevel=0.004)
    for i in range(7):
        col_z = -2.46 + i * 0.82
        add_box(bm, (0.08, 0.90, 0.09), center=(-1.12, 0.56, col_z), mat_idx=m_mid, bevel=0.008)
        add_box(bm, (0.10, 0.06, 0.11), center=(-1.12, 0.98, col_z), mat_idx=m_bronze, bevel=0.006)
        add_box(bm, (0.10, 0.06, 0.11), center=(-1.12, 0.15, col_z), mat_idx=m_bronze, bevel=0.006)

    # Brass footrest rail along front (-X)
    add_cylinder_between(bm, (-1.28, 0.20, -2.50), (-1.28, 0.20, 2.50), 0.022, 0.022, segments=14, mat_idx=m_bronze)
    for bz in (-2.25, -1.35, -0.45, 0.45, 1.35, 2.25):
        add_cylinder_between(bm, (-1.10, 0.20, bz), (-1.28, 0.20, bz), 0.015, 0.015, segments=10, mat_idx=m_bronze)
        add_cylinder_between(bm, (-1.28, 0.0, bz), (-1.28, 0.20, bz), 0.016, 0.016, segments=10, mat_idx=m_bronze)
        add_cylinder_y(bm, 0.042, 0.032, 0.02, center=(-1.28, 0.01, bz), segments=12, mat_idx=m_bronze)

    # --- Back Liquor Shelving Unit on +X side (x in [+0.78, +1.14], z in [-2.45, +2.45], height = 3.00m) ---
    # Lower cabinet base
    add_box(bm, (0.42, 0.96, 4.86), center=(0.94, 0.48, 0.0), mat_idx=m_wood, bevel=0.012)
    add_box(bm, (0.48, 0.06, 4.94), center=(0.92, 0.98, 0.0), mat_idx=m_mid, bevel=0.012)
    # Back wainscot panel up to y = 2.86
    add_box(bm, (0.08, 2.86, 4.86), center=(1.10, 1.43, 0.0), mat_idx=m_wood, bevel=0.008)
    # 4 Tall Gothic pilasters on back bar
    for pz in (-2.38, -0.80, 0.80, 2.38):
        add_box(bm, (0.28, 2.88, 0.14), center=(0.96, 1.44, pz), mat_idx=m_mid, bevel=0.010)
        add_box(bm, (0.32, 0.08, 0.18), center=(0.96, 2.80, pz), mat_idx=m_bronze, bevel=0.008)
    # Crown cornice reaching y = 3.00m
    add_box(bm, (0.44, 0.14, 5.02), center=(0.94, 2.93, 0.0), mat_idx=m_mid, bevel=0.018)
    add_box(bm, (0.36, 0.04, 4.96), center=(0.94, 2.84, 0.0), mat_idx=m_bronze, bevel=0.006)

    # 3 Liquor Shelves (y = 1.34, 1.88, 2.42)
    shelf_ys = (1.34, 1.88, 2.42)
    for sy in shelf_ys:
        add_box(bm, (0.32, 0.045, 4.74), center=(0.94, sy, 0.0), mat_idx=m_mid, bevel=0.008)
        # Thin bronze bottle guard rail along front edge of shelf
        add_cylinder_between(bm, (0.79, sy + 0.055, -2.34), (0.79, sy + 0.055, 2.34), 0.008, 0.008, segments=8, mat_idx=m_bronze)

    # 21 Glass Bottles across the 3 shelves (varied colors & styles)
    glass_cycle = ("glass_red", "glass_green", "glass_amber")
    bottle_idx = 0
    for si, sy in enumerate(shelf_ys):
        zs = (-2.10, -1.78, -1.42, -1.08, -0.45, -0.10, 0.28, 0.56, 1.15, 1.52, 1.92)
        for bi, bz in enumerate(zs):
            if (si + bi) % 3 == 2:
                continue  # leave realistic gaps for mugs & variety
            bx = 0.92 + ((bi % 2) * 0.05 - 0.025)
            add_bottle(
                bm, pal, (bx, sy + 0.022, bz),
                style=bottle_idx,
                glass_key=glass_cycle[bottle_idx % 3],
                scale=0.92 + (bottle_idx % 3) * 0.09,
            )
            bottle_idx += 1

    # Wooden tankards/mugs on lower back counter & front counter
    for mz in (-1.85, -1.62, 1.48, 1.72, 1.95):
        add_tankard(bm, pal, (0.86, 1.01, mz), yaw=math.radians(150.0 + mz * 25.0))
    add_tankard(bm, pal, (-0.72, 1.12, -1.35), yaw=math.radians(40.0))
    add_tankard(bm, pal, (-0.76, 1.12, 1.10), yaw=math.radians(-30.0))

    # 2 Ornate Candlesticks on the front bar counter
    add_candlestick(bm, pal, (-0.86, 1.12, -2.05), scale=1.08)
    add_candlestick(bm, pal, (-0.86, 1.12, 2.05), scale=1.08)


# ---------------------------------------------------------------------------
# 2. bar_stool.glb
# ---------------------------------------------------------------------------
def build_bar_stool(bm: bmesh.types.BMesh, pal: MaterialPalette) -> None:
    m_wood = pal.get("wood_dark")
    m_mid = pal.get("wood_mid")
    m_iron = pal.get("iron")
    m_leather = pal.get("leather")
    m_bronze = pal.get("bronze")

    # 4 splayed turned wooden legs (y = 0.0 to 0.67)
    for i in range(4):
        ang = math.radians(45.0 + i * 90.0)
        bx = math.cos(ang) * 0.255
        bz = math.sin(ang) * 0.255
        tx = math.cos(ang) * 0.155
        tz = math.sin(ang) * 0.155
        # Multi-segment lathed splayed leg
        v0 = Vector((bx, 0.0, bz))
        v1 = Vector((tx, 0.67, tz))
        diff = v1 - v0
        up = Vector((0.0, 1.0, 0.0))
        rot = up.rotation_difference(diff.normalized()).to_euler("XYZ")
        L = diff.length
        prof = [
            (0.017, 0.0), (0.022, L * 0.06), (0.015, L * 0.14),
            (0.020, L * 0.34), (0.027, L * 0.42), (0.018, L * 0.50),
            (0.022, L * 0.78), (0.027, L * 0.88), (0.022, L),
        ]
        add_lathe_y(bm, prof, center=(bx, 0.0, bz), rot_euler=(rot.x, rot.y, rot.z), segments=14, mat_idx=m_wood, smooth=True)
        # Bronze foot ferrule
        add_cylinder_y(bm, 0.020, 0.019, 0.032, center=(bx, 0.016, bz), segments=12, mat_idx=m_bronze)

    # Wrought-iron footrest ring at y = 0.24 + rivets
    ring_r = 0.222
    add_torus_y(bm, major_r=ring_r, minor_r=0.013, major_seg=28, minor_seg=8, center=(0.0, 0.24, 0.0), mat_idx=m_iron, smooth=True)
    for i in range(4):
        ang = math.radians(45.0 + i * 90.0)
        rx = math.cos(ang) * ring_r
        rz = math.sin(ang) * ring_r
        add_box(bm, (0.042, 0.032, 0.042), center=(rx, 0.24, rz), rot_euler=(0.0, -ang, 0.0), mat_idx=m_iron, bevel=0.004)
        add_sphere(bm, 0.010, center=(rx * 1.08, 0.24, rz * 1.08), mat_idx=m_bronze)

    # Under-seat cross braces
    add_cylinder_between(bm, (-0.16, 0.62, -0.16), (0.16, 0.62, 0.16), 0.014, 0.014, 10, m_iron)
    add_cylinder_between(bm, (-0.16, 0.62, 0.16), (0.16, 0.62, -0.16), 0.014, 0.014, 10, m_iron)

    # Turned wooden seat base (y = 0.65..0.70, radius 0.24m)
    seat_base = [
        (0.19, 0.650), (0.235, 0.665), (0.245, 0.682), (0.240, 0.700),
    ]
    add_lathe_y(bm, seat_base, center=(0.0, 0.0, 0.0), segments=28, mat_idx=m_mid, smooth=True)

    # Thick domed dark leather cushion (y = 0.70..0.76, radius 0.238m)
    cushion_prof = [
        (0.236, 0.698), (0.240, 0.715), (0.232, 0.735),
        (0.200, 0.750), (0.120, 0.758), (0.002, 0.760),
    ]
    add_lathe_y(bm, cushion_prof, center=(0.0, 0.0, 0.0), segments=28, mat_idx=m_leather, smooth=True)

    # 16 Bronze upholstery studs around the leather rim
    for i in range(16):
        ang = 2.0 * math.pi * i / 16
        sx = math.cos(ang) * 0.241
        sz = math.sin(ang) * 0.241
        add_sphere(bm, 0.008, center=(sx, 0.708, sz), u_segments=8, v_rings=6, mat_idx=m_bronze)


# ---------------------------------------------------------------------------
# 3. practice_table.glb
# ---------------------------------------------------------------------------
def build_practice_table(bm: bmesh.types.BMesh, pal: MaterialPalette) -> None:
    m_wood = pal.get("wood_dark")
    m_mid = pal.get("wood_mid")
    m_bronze = pal.get("bronze")

    # Tabletop: 1.45m (X) x 1.15m (Z), top at y = 0.80m
    add_box(bm, (1.45, 0.065, 1.15), center=(0.0, 0.768, 0.0), mat_idx=m_mid, bevel=0.018, bevel_segments=2)
    # Recessed carved apron beneath tabletop
    add_box(bm, (1.28, 0.11, 0.98), center=(0.0, 0.685, 0.0), mat_idx=m_wood, bevel=0.008)
    # Decorative bronze corner mounts on apron
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            add_box(bm, (0.09, 0.12, 0.09), center=(sx * 0.62, 0.685, sz * 0.47), mat_idx=m_bronze, bevel=0.005)
            # 4 Turned Gothic table legs
            add_turned_leg(bm, (sx * 0.59, 0.0, sz * 0.44), 0.72, 0.044, m_wood, segments=16)

    # Lower H-stretcher connecting legs (y = 0.20)
    for sx in (-1.0, 1.0):
        add_box(bm, (0.055, 0.055, 0.88), center=(sx * 0.59, 0.20, 0.0), mat_idx=m_wood, bevel=0.008)
    add_box(bm, (1.18, 0.06, 0.075), center=(0.0, 0.20, 0.0), mat_idx=m_mid, bevel=0.010)
    # Central turned finial on stretcher
    add_lathe_y(bm, [(0.042, 0.0), (0.048, 0.04), (0.024, 0.08), (0.006, 0.13)], center=(0.0, 0.23, 0.0), segments=12, mat_idx=m_bronze)

    # Raised 3D 8x8 Chessboard + mini chess pieces on tabletop (y = 0.80)
    add_chessboard_3d(bm, pal, center_xz=(0.0, 0.0), base_y=0.80, board_size=0.72, add_pieces=True)

    # Small bronze candlestick on table corner
    add_candlestick(bm, pal, (0.56, 0.80, 0.40), scale=0.85)

    # 2 High-backed Gothic chairs facing each other at z = -0.85 (+Z) and z = +0.85 (-Z)
    add_gothic_chair(bm, pal, pos=(0.0, 0.0, -0.85), yaw=0.0)
    add_gothic_chair(bm, pal, pos=(0.0, 0.0, 0.85), yaw=math.pi)


# ---------------------------------------------------------------------------
# 4. lantern_chandelier.glb
# ---------------------------------------------------------------------------
def build_lantern_chandelier(bm: bmesh.types.BMesh, pal: MaterialPalette) -> None:
    m_iron = pal.get("iron")
    m_bronze = pal.get("bronze")
    m_wax = pal.get("wax")
    m_fo = pal.get("flame_outer")
    m_fc = pal.get("flame_core")

    wheel_r = 0.68
    # Main wrought-iron wheel band (y = 0)
    add_torus_y(bm, major_r=wheel_r, minor_r=0.026, major_seg=36, minor_seg=8, center=(0.0, 0.0, 0.0), mat_idx=m_iron)
    add_torus_y(bm, major_r=wheel_r, minor_r=0.014, major_seg=36, minor_seg=6, center=(0.0, 0.055, 0.0), mat_idx=m_iron)
    add_torus_y(bm, major_r=wheel_r, minor_r=0.014, major_seg=36, minor_seg=6, center=(0.0, -0.055, 0.0), mat_idx=m_iron)

    # Central iron hub + Gothic lower finial
    hub_prof = [
        (0.005, -0.26), (0.032, -0.18), (0.068, -0.09), (0.095, 0.0),
        (0.065, 0.08), (0.036, 0.14), (0.022, 0.19),
    ]
    add_lathe_y(bm, hub_prof, center=(0.0, 0.0, 0.0), segments=16, mat_idx=m_iron, smooth=True)
    add_torus_y(bm, major_r=0.098, minor_r=0.014, major_seg=18, minor_seg=6, center=(0.0, 0.0, 0.0), mat_idx=m_bronze)

    # 6 Radial spokes + 6 candle sconces around the wheel
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0
        ca, sa = math.cos(ang), math.sin(ang)
        # Radial iron spoke
        add_cylinder_between(bm, (ca * 0.08, 0.0, sa * 0.08), (ca * wheel_r, 0.0, sa * wheel_r), 0.014, 0.012, 8, m_iron)
        # Vertical iron strut on wheel rim
        add_box(bm, (0.032, 0.13, 0.032), center=(ca * wheel_r, 0.0, sa * wheel_r), rot_euler=(0.0, -ang, 0.0), mat_idx=m_iron, bevel=0.005)
        # Bronze rivet on outer rim
        add_sphere(bm, 0.014, center=(ca * (wheel_r + 0.025), 0.0, sa * (wheel_r + 0.025)), u_segments=8, v_rings=6, mat_idx=m_bronze)

        # Candle cup perched slightly outside rim
        cx, cz = ca * (wheel_r + 0.02), sa * (wheel_r + 0.02)
        cup_prof = [(0.022, 0.045), (0.058, 0.072), (0.062, 0.085), (0.028, 0.080)]
        add_lathe_y(bm, cup_prof, center=(cx, 0.0, cz), segments=14, mat_idx=m_bronze, smooth=True)
        # Wax candle
        add_cylinder_y(bm, 0.026, 0.023, 0.16, center=(cx, 0.16, cz), segments=12, mat_idx=m_wax)
        # 2-layer glowing flame
        add_lathe_y(bm, [(0.005, 0.0), (0.020, 0.022), (0.015, 0.055), (0.003, 0.095)], center=(cx, 0.24, cz), segments=10, mat_idx=m_fo)
        add_lathe_y(bm, [(0.003, 0.008), (0.011, 0.026), (0.002, 0.058)], center=(cx, 0.24, cz), segments=8, mat_idx=m_fc)

    # 4 Suspension chains from rim (y = 0.05) converging to ceiling hook at y = +0.85m
    hook_y = 0.85
    for i in range(4):
        ang = math.radians(45.0 + i * 90.0)
        p0 = (math.cos(ang) * wheel_r, 0.055, math.sin(ang) * wheel_r)
        p1 = (math.cos(ang) * 0.045, hook_y - 0.10, math.sin(ang) * 0.045)
        add_chain(bm, p0, p1, links=11, link_r=0.026, mat_idx=m_iron)

    # Central suspension rod & ceiling canopy hook at y = +0.85m
    add_cylinder_between(bm, (0.0, 0.18, 0.0), (0.0, hook_y - 0.06, 0.0), 0.014, 0.014, 10, m_iron)
    add_lathe_y(bm, [(0.055, hook_y - 0.12), (0.085, hook_y - 0.04), (0.11, hook_y)], center=(0.0, 0.0, 0.0), segments=16, mat_idx=m_iron)
    add_torus_y(bm, major_r=0.045, minor_r=0.012, major_seg=14, minor_seg=6, center=(0.0, hook_y - 0.12, 0.0), rot_euler=(math.radians(90.0), 0.0, 0.0), mat_idx=m_bronze)


# ---------------------------------------------------------------------------
# 5. wall_torch.glb
# ---------------------------------------------------------------------------
def build_wall_torch(bm: bmesh.types.BMesh, pal: MaterialPalette) -> None:
    m_iron = pal.get("iron")
    m_bronze = pal.get("bronze")
    m_wood = pal.get("wood_dark")
    m_fo = pal.get("flame_outer")
    m_fc = pal.get("flame_core")

    # Gothic shield backplate flush to wall at z = 0 (protruding to +Z)
    add_box(bm, (0.16, 0.34, 0.030), center=(0.0, 0.0, 0.015), mat_idx=m_iron, bevel=0.008)
    add_box(bm, (0.11, 0.42, 0.022), center=(0.0, 0.0, 0.012), mat_idx=m_iron, bevel=0.006)
    # 4 Bronze wall mounting studs
    for sx in (-0.055, 0.055):
        for sy in (-0.13, 0.13):
            add_sphere(bm, 0.012, center=(sx, sy, 0.032), u_segments=8, v_rings=6, mat_idx=m_bronze)

    # Forged iron bracket arm extending from z = 0.02 to z = +0.38
    add_cylinder_between(bm, (0.0, 0.02, 0.02), (0.0, 0.08, 0.36), 0.018, 0.016, 10, m_iron)
    # Lower decorative curved brace
    add_cylinder_between(bm, (0.0, -0.14, 0.02), (0.0, -0.02, 0.24), 0.013, 0.013, 10, m_iron)
    add_cylinder_between(bm, (0.0, -0.02, 0.24), (0.0, 0.06, 0.34), 0.013, 0.013, 10, m_iron)

    # Iron torch basket/cage at z = 0.38
    tz = 0.38
    add_torus_y(bm, major_r=0.072, minor_r=0.012, major_seg=18, minor_seg=6, center=(0.0, 0.16, tz), mat_idx=m_iron)
    add_torus_y(bm, major_r=0.048, minor_r=0.010, major_seg=16, minor_seg=6, center=(0.0, 0.03, tz), mat_idx=m_iron)
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0
        ca, sa = math.cos(ang), math.sin(ang)
        add_cylinder_between(bm, (ca * 0.048, 0.03, tz + sa * 0.048), (ca * 0.072, 0.18, tz + sa * 0.072), 0.008, 0.007, 6, m_iron)

    # Tapered wooden torch shaft (y = -0.22..+0.20)
    torch_prof = [
        (0.012, -0.22), (0.026, -0.17), (0.022, -0.08),
        (0.034, 0.06), (0.054, 0.16), (0.048, 0.20),
    ]
    add_lathe_y(bm, torch_prof, center=(0.0, 0.0, tz), segments=14, mat_idx=m_wood, smooth=True)
    # Bronze ferrule ring on torch handle
    add_torus_y(bm, major_r=0.026, minor_r=0.006, major_seg=14, minor_seg=6, center=(0.0, -0.15, tz), mat_idx=m_bronze)

    # Multi-layered blazing flame (y = +0.19..+0.46, total model height ~0.68m)
    outer_flame = [
        (0.036, 0.19), (0.068, 0.24), (0.056, 0.31), (0.030, 0.39), (0.004, 0.46),
    ]
    add_lathe_y(bm, outer_flame, center=(0.0, 0.0, tz), segments=12, mat_idx=m_fo, smooth=True, pleat_amp=0.012, pleat_freq=5)
    core_flame = [
        (0.020, 0.20), (0.038, 0.25), (0.026, 0.32), (0.003, 0.38),
    ]
    add_lathe_y(bm, core_flame, center=(0.0, 0.0, tz), segments=10, mat_idx=m_fc, smooth=True)
    # 3 smaller flame tongues
    for ang_deg, h_t in ((0.0, 0.39), (125.0, 0.37), (245.0, 0.40)):
        a = math.radians(ang_deg)
        add_lathe_y(
            bm,
            [(0.014, 0.22), (0.022, 0.28), (0.003, h_t)],
            center=(math.cos(a) * 0.026, 0.0, tz + math.sin(a) * 0.026),
            rot_euler=(math.sin(a) * 0.18, 0.0, -math.cos(a) * 0.18),
            segments=8,
            mat_idx=m_fo,
            smooth=True,
        )


# ---------------------------------------------------------------------------
# 6. gothic_arch.glb
# ---------------------------------------------------------------------------
def build_gothic_arch(bm: bmesh.types.BMesh, pal: MaterialPalette) -> None:
    """
    Pointed Gothic stone arch with clear span x: -1.80..+1.80,
    pillar centers at x = +-1.95m, arch peak at y = 4.25m, thickness along Z = 0.55m.
    """
    m_stone = pal.get("stone_dark")
    m_trim = pal.get("stone_trim")
    m_bronze = pal.get("bronze")

    depth_z = 0.55
    spring_y = 2.65
    peak_y = 4.25

    # 2 Pillars centered at x = +-1.95 (width 0.30 -> inner face at +-1.80, outer at +-2.10)
    for side in (-1.0, 1.0):
        px = side * 1.95
        # Stepped Gothic plinth (keep inner edge >= 1.80 so corridor is 100% clear)
        add_box(bm, (0.34, 0.22, depth_z + 0.06), center=(side * 1.97, 0.11, 0.0), mat_idx=m_trim, bevel=0.015)
        add_box(bm, (0.32, 0.14, depth_z + 0.03), center=(side * 1.96, 0.29, 0.0), mat_idx=m_stone, bevel=0.012)
        # Main stone shaft (y = 0.36..2.52)
        add_box(bm, (0.30, 2.16, depth_z), center=(px, 1.44, 0.0), mat_idx=m_stone, bevel=0.015)
        # Engaged Gothic colonnette ribs on front & back faces (+Z / -Z)
        for sz in (-1.0, 1.0):
            add_cylinder_y(bm, 0.052, 0.052, 2.16, center=(px, 1.44, sz * (depth_z * 0.5)), segments=12, mat_idx=m_trim)
        # Carved capital at springline (y = 2.52..2.70)
        add_box(bm, (0.32, 0.10, depth_z + 0.04), center=(side * 1.96, 2.57, 0.0), mat_idx=m_trim, bevel=0.012)
        add_box(bm, (0.34, 0.08, depth_z + 0.06), center=(side * 1.97, 2.66, 0.0), mat_idx=m_stone, bevel=0.010)
        add_box(bm, (0.31, 0.03, depth_z + 0.05), center=(side * 1.96, 2.51, 0.0), mat_idx=m_bronze, bevel=0.004)

    # Pointed Gothic Arch (two curved multi-segment voussoir arcs from x = +-1.95, y = 2.68 to peak x = 0, y = 4.10)
    # Using smooth quadratic Bezier / pointed circular arc for crisp Gothic silhouette
    steps = 12
    for side in (-1.0, 1.0):
        # Compute spine points along the pointed arch
        pts = []
        for i in range(steps + 1):
            t = i / steps
            # Pointed Gothic curve: steeply rising then curving smoothly to apex
            ang = t * (math.pi * 0.5)
            # Inner curve starts at x = side*1.80, y = 2.68 -> apex (0, 3.92)
            # Spine center starts at x = side*1.95, y = 2.68 -> apex (0, 4.08)
            x = side * 1.95 * (math.cos(ang) ** 0.88)
            y = spring_y + (peak_y - 0.17 - spring_y) * (math.sin(ang) ** 0.78)
            pts.append(Vector((x, y, 0.0)))

        for i in range(steps):
            p0 = pts[i]
            p1 = pts[i + 1]
            mid = (p0 + p1) * 0.5
            seg_v = p1 - p0
            seg_len = seg_v.length + 0.04
            angle_z = math.atan2(seg_v.y, seg_v.x)
            # Main arch voussoir block
            add_box(
                bm,
                (seg_len, 0.30, depth_z),
                center=(mid.x, mid.y, 0.0),
                rot_euler=(0.0, 0.0, angle_z),
                mat_idx=m_stone,
                bevel=0.014,
            )
            # Protruding Gothic stone ribs on front & back faces
            for sz in (-1.0, 1.0):
                add_box(
                    bm,
                    (seg_len, 0.10, 0.08),
                    center=(mid.x, mid.y, sz * (depth_z * 0.5 + 0.01)),
                    rot_euler=(0.0, 0.0, angle_z),
                    mat_idx=m_trim,
                    bevel=0.012,
                )

    # Carved Gothic keystone & pointed finial reaching exact y = 4.25m
    add_box(bm, (0.28, 0.36, depth_z + 0.08), center=(0.0, 4.02, 0.0), mat_idx=m_trim, bevel=0.016)
    add_lathe_y(bm, [(0.11, 4.14), (0.06, 4.20), (0.015, 4.25)], center=(0.0, 0.0, 0.0), segments=8, mat_idx=m_bronze, smooth=False)


# ---------------------------------------------------------------------------
# 7. painting_frame.glb
# ---------------------------------------------------------------------------
def build_painting_frame(bm: bmesh.types.BMesh, pal: MaterialPalette) -> None:
    """
    Back flush at x = 0, protruding to +X (0.14m), centered at (0, 0, 0).
    Width along Z = 1.50m (z: -0.75..+0.75), Height along Y = 1.36m (y: -0.68..+0.68).
    """
    m_wood = pal.get("wood_dark")
    m_mid = pal.get("wood_mid")
    m_bronze = pal.get("bronze")
    m_parch = pal.get("parchment")

    W = 1.50
    H = 1.36
    outer_t = 0.13
    inner_t = 0.055

    # Recessed parchment backing canvas (x = 0.01..0.045)
    add_box(bm, (0.035, H - 0.18, W - 0.18), center=(0.025, 0.0, 0.0), mat_idx=m_parch)
    # Solid dark wood back panel (x = 0.0..0.012)
    add_box(bm, (0.012, H - 0.02, W - 0.02), center=(0.006, 0.0, 0.0), mat_idx=m_wood)

    # Outer deep carved molding rails (x = 0.0..0.11)
    # Top & bottom rails
    for sy in (-1.0, 1.0):
        add_box(bm, (0.11, outer_t, W), center=(0.055, sy * (H * 0.5 - outer_t * 0.5), 0.0), mat_idx=m_wood, bevel=0.018, bevel_segments=2)
        # Second-tier stepped inner cove molding (x = 0.03..0.135)
        add_box(bm, (0.09, inner_t, W - outer_t * 1.4), center=(0.088, sy * (H * 0.5 - outer_t - inner_t * 0.35), 0.0), mat_idx=m_mid, bevel=0.012)
        # Inner bronze fillet trim
        add_box(bm, (0.035, 0.022, W - outer_t * 2.1), center=(0.068, sy * (H * 0.5 - outer_t - inner_t * 0.85), 0.0), mat_idx=m_bronze, bevel=0.004)

    # Left & right vertical rails
    for sz in (-1.0, 1.0):
        add_box(bm, (0.11, H - outer_t * 2.0 + 0.02, outer_t), center=(0.055, 0.0, sz * (W * 0.5 - outer_t * 0.5)), mat_idx=m_wood, bevel=0.018, bevel_segments=2)
        add_box(bm, (0.09, H - outer_t * 1.4 - inner_t, inner_t), center=(0.088, 0.0, sz * (W * 0.5 - outer_t - inner_t * 0.35)), mat_idx=m_mid, bevel=0.012)
        add_box(bm, (0.035, H - outer_t * 2.1, 0.022), center=(0.068, 0.0, sz * (W * 0.5 - outer_t - inner_t * 0.85)), mat_idx=m_bronze, bevel=0.004)

    # 4 Ornate antique bronze corner plates + raised studs (protruding to x = 0.14m)
    for sy in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            cy = sy * (H * 0.5 - 0.08)
            cz = sz * (W * 0.5 - 0.08)
            add_box(bm, (0.045, 0.16, 0.16), center=(0.112, cy, cz), mat_idx=m_bronze, bevel=0.010)
            # Corner filigree wings along frame edges
            add_box(bm, (0.030, 0.07, 0.14), center=(0.115, cy, cz - sz * 0.11), mat_idx=m_bronze, bevel=0.006)
            add_box(bm, (0.030, 0.14, 0.07), center=(0.115, cy - sy * 0.11, cz), mat_idx=m_bronze, bevel=0.006)
            # Raised bronze boss stud reaching x = 0.14m
            add_sphere(bm, 0.026, center=(0.122, cy, cz), scale=(0.70, 1.0, 1.0), u_segments=12, v_rings=8, mat_idx=m_bronze)


# ---------------------------------------------------------------------------
# 8. qliphoth_stand.glb
# ---------------------------------------------------------------------------
def build_qliphoth_stand(bm: bmesh.types.BMesh, pal: MaterialPalette) -> None:
    """
    Ornate wood & bronze altar stand for the Qliphoth Tree Card on the bar counter.
    y = 0 base, card resting face tilted 14 deg toward -X, backrest height ~0.42m.
    """
    m_wood = pal.get("wood_dark")
    m_mid = pal.get("wood_mid")
    m_stone = pal.get("stone_dark")
    m_bronze = pal.get("bronze")

    # Stepped carved plinth base (y = 0.0..0.16)
    add_box(bm, (0.28, 0.05, 0.40), center=(0.0, 0.025, 0.0), mat_idx=m_stone, bevel=0.010)
    add_box(bm, (0.24, 0.055, 0.35), center=(0.0, 0.075, 0.0), mat_idx=m_wood, bevel=0.010)
    add_box(bm, (0.20, 0.055, 0.30), center=(0.0, 0.128, 0.0), mat_idx=m_mid, bevel=0.009)
    # Bronze decorative trim band around base
    add_box(bm, (0.215, 0.016, 0.315), center=(0.0, 0.102, 0.0), mat_idx=m_bronze, bevel=0.003)

    # Angled easel backrest tilted 14 deg back (so front faces -X tilted up 14 deg)
    # Rotating around Z by -14 deg tilts +Y toward +X, so the -X face tilts upward by 14 deg!
    tilt = math.radians(-14.0)
    # Backrest frame center around (0.04, 0.27, 0.0)
    add_box(bm, (0.028, 0.26, 0.24), center=(0.045, 0.27, 0.0), rot_euler=(0.0, 0.0, tilt), mat_idx=m_wood, bevel=0.006)
    # Decorative bronze side rails along easel
    for sz in (-0.115, 0.115):
        add_box(bm, (0.036, 0.27, 0.022), center=(0.045, 0.27, sz), rot_euler=(0.0, 0.0, tilt), mat_idx=m_bronze, bevel=0.005)
    # Rear support strut behind easel
    add_cylinder_between(bm, (0.09, 0.14, 0.0), (0.075, 0.34, 0.0), 0.014, 0.010, 10, m_bronze)

    # Ornate Gothic bronze crest finial at top of backrest (reaching y = 0.42m)
    add_lathe_y(
        bm,
        [(0.028, 0.0), (0.034, 0.025), (0.016, 0.055), (0.004, 0.090)],
        center=(0.082, 0.355, 0.0),
        rot_euler=(0.0, 0.0, tilt),
        segments=12,
        mat_idx=m_bronze,
        smooth=True,
    )

    # 2 Antique bronze front cradle hooks at -X edge (holding bottom of the card)
    for sz in (-0.085, 0.085):
        add_box(bm, (0.09, 0.020, 0.026), center=(-0.035, 0.162, sz), mat_idx=m_bronze, bevel=0.005)
        # Upturned lip of hook
        add_box(bm, (0.022, 0.048, 0.026), center=(-0.075, 0.182, sz), rot_euler=(0.0, 0.0, math.radians(-12.0)), mat_idx=m_bronze, bevel=0.005)
        add_sphere(bm, 0.013, center=(-0.080, 0.206, sz), u_segments=10, v_rings=6, mat_idx=m_bronze)


# ---------------------------------------------------------------------------
# 9. bartender_npc.glb
# ---------------------------------------------------------------------------
def build_bartender_npc(bm: bmesh.types.BMesh, pal: MaterialPalette) -> None:
    """
    Mysterious Dark Gothic Bartender (y = 0, facing -X, height ~1.82m).
    Organic lathed/pleated silhouette: boots, draped pleated coat, crimson vest,
    high white collar, shoulder mantle, articulated arms holding wine bottle & tray,
    shadowed face with glowing amber eyes under a wide-brim Gothic hat.
    """
    m_cloak = pal.get("cloth_dark")
    m_vest = pal.get("cloth_crimson")
    m_shirt = pal.get("cloth_shirt")
    m_leather = pal.get("leather")
    m_bronze = pal.get("bronze")
    m_skin = pal.get("skin_shadow")
    m_eye = pal.get("eye_amber")

    # Boots & lower trousers (y = 0.0..0.45)
    for sz in (-0.11, 0.11):
        add_lathe_y(bm, [(0.068, 0.0), (0.062, 0.10), (0.056, 0.34)], center=(0.0, 0.0, sz), segments=14, mat_idx=m_leather)
        # Boot toe pointing -X
        add_sphere(bm, 0.062, center=(-0.055, 0.042, sz), scale=(1.25, 0.65, 0.85), u_segments=12, v_rings=8, mat_idx=m_leather)

    # Flowing pleated Gothic longcoat skirt (y = 0.16..0.94)
    coat_skirt = [
        (0.31, 0.16), (0.28, 0.36), (0.24, 0.60), (0.20, 0.82), (0.185, 0.94),
    ]
    add_lathe_y(
        bm, coat_skirt, center=(0.02, 0.0, 0.0), segments=28, mat_idx=m_cloak,
        smooth=True, scale_xz=(0.88, 1.08), pleat_amp=0.026, pleat_freq=9,
    )

    # Sculpted torso with crimson waistcoat/vest (y = 0.92..1.44)
    torso_prof = [
        (0.175, 0.92), (0.185, 1.06), (0.220, 1.24), (0.235, 1.38), (0.145, 1.44),
    ]
    add_lathe_y(bm, torso_prof, center=(0.0, 0.0, 0.0), segments=22, mat_idx=m_vest, smooth=True, scale_xz=(0.76, 1.06))
    # Leather waist belt + bronze buckle
    add_torus_y(bm, major_r=0.178, minor_r=0.024, major_seg=22, minor_seg=8, center=(0.0, 0.96, 0.0), mat_idx=m_leather)
    add_box(bm, (0.030, 0.055, 0.070), center=(-0.155, 0.96, 0.0), mat_idx=m_bronze, bevel=0.006)
    # 4 Bronze vest buttons down front (-X)
    for by in (1.06, 1.15, 1.24, 1.33):
        add_sphere(bm, 0.011, center=(-0.162, by, 0.0), u_segments=8, v_rings=6, mat_idx=m_bronze)

    # Open dark Gothic outer coat lapels & back cloak wrapping torso
    cloak_cape = [
        (0.32, 0.98), (0.29, 1.18), (0.27, 1.34), (0.19, 1.44),
    ]
    add_lathe_y(
        bm, cloak_cape, center=(0.06, 0.0, 0.0), segments=24, mat_idx=m_cloak,
        smooth=True, scale_xz=(0.72, 1.12), pleat_amp=0.022, pleat_freq=8,
    )

    # High-collared white shirt & cravat (y = 1.40..1.52)
    collar_prof = [(0.115, 1.40), (0.095, 1.45), (0.105, 1.52)]
    add_lathe_y(bm, collar_prof, center=(0.0, 0.0, 0.0), segments=18, mat_idx=m_shirt, smooth=True)
    # High dark upturned coat collar around back of neck
    add_lathe_y(bm, [(0.125, 1.42), (0.145, 1.54)], center=(0.025, 0.0, 0.0), segments=18, mat_idx=m_cloak, smooth=True, cap_top=False)

    # Sculpted shoulders & articulated arms (facing -X; right side is z < 0, left side is z > 0)
    # Right arm: bent forward holding a ruby wine bottle
    add_sphere(bm, 0.095, center=(0.0, 1.36, -0.24), scale=(0.95, 0.95, 1.05), mat_idx=m_cloak)
    add_cylinder_between(bm, (0.0, 1.36, -0.24), (-0.06, 1.12, -0.28), 0.068, 0.056, 14, m_cloak)
    add_sphere(bm, 0.056, center=(-0.06, 1.12, -0.28), mat_idx=m_cloak)
    add_cylinder_between(bm, (-0.06, 1.12, -0.28), (-0.28, 1.16, -0.22), 0.055, 0.044, 14, m_cloak)
    # Cuff & gloved hand
    add_torus_y(bm, 0.048, 0.012, major_seg=14, minor_seg=6, center=(-0.27, 1.16, -0.22), rot_euler=(0.0, 0.0, math.radians(90.0)), mat_idx=m_shirt)
    add_sphere(bm, 0.042, center=(-0.31, 1.16, -0.21), scale=(1.1, 0.85, 0.9), mat_idx=m_leather)
    # Wine bottle held in right hand
    add_bottle(bm, pal, (-0.33, 1.05, -0.21), style=0, glass_key="glass_red", scale=0.95)

    # Left arm: bent forward holding a bronze serving tray with a goblet
    add_sphere(bm, 0.095, center=(0.0, 1.36, 0.24), scale=(0.95, 0.95, 1.05), mat_idx=m_cloak)
    add_cylinder_between(bm, (0.0, 1.36, 0.24), (-0.05, 1.13, 0.28), 0.068, 0.056, 14, m_cloak)
    add_sphere(bm, 0.056, center=(-0.05, 1.13, 0.28), mat_idx=m_cloak)
    add_cylinder_between(bm, (-0.05, 1.13, 0.28), (-0.27, 1.18, 0.21), 0.055, 0.044, 14, m_cloak)
    add_torus_y(bm, 0.048, 0.012, major_seg=14, minor_seg=6, center=(-0.26, 1.18, 0.21), rot_euler=(0.0, 0.0, math.radians(90.0)), mat_idx=m_shirt)
    add_sphere(bm, 0.042, center=(-0.30, 1.18, 0.20), scale=(1.1, 0.85, 0.9), mat_idx=m_leather)
    # Bronze serving tray + stemmed wine goblet
    add_lathe_y(bm, [(0.15, 0.0), (0.16, 0.014), (0.145, 0.018)], center=(-0.34, 1.21, 0.20), segments=20, mat_idx=m_bronze)
    goblet_prof = [(0.036, 0.0), (0.010, 0.018), (0.008, 0.065), (0.042, 0.115), (0.038, 0.155)]
    add_lathe_y(bm, goblet_prof, center=(-0.34, 1.225, 0.20), segments=14, mat_idx=m_bronze)

    # Head in deep shadow (y = 1.48..1.70)
    add_sphere(bm, 0.112, center=(-0.01, 1.58, 0.0), scale=(1.04, 1.12, 0.94), u_segments=18, v_rings=12, mat_idx=m_skin)
    # Subtle glowing amber eyes facing -X
    for sz in (-0.036, 0.036):
        add_sphere(bm, 0.013, center=(-0.112, 1.595, sz), scale=(0.65, 0.72, 1.15), u_segments=10, v_rings=8, mat_idx=m_eye)

    # Wide-brim Gothic hat (y = 1.64..1.82) tilted slightly down over the brow (-X)
    hat_tilt = math.radians(8.0)  # tilts -X brim downward to shadow upper face
    hat_brim = [
        (0.11, 0.0), (0.22, -0.012), (0.31, -0.028), (0.315, -0.020), (0.22, -0.002), (0.11, 0.012),
    ]
    add_lathe_y(bm, hat_brim, center=(-0.01, 1.665, 0.0), rot_euler=(0.0, 0.0, hat_tilt), segments=28, mat_idx=m_cloak, smooth=True)
    hat_crown = [
        (0.125, 0.0), (0.115, 0.06), (0.105, 0.12), (0.082, 0.155), (0.002, 0.162),
    ]
    add_lathe_y(bm, hat_crown, center=(-0.01, 1.665, 0.0), rot_euler=(0.0, 0.0, hat_tilt), segments=24, mat_idx=m_cloak, smooth=True)
    # Bronze hatband & buckle
    add_torus_y(bm, major_r=0.120, minor_r=0.014, major_seg=24, minor_seg=8, center=(-0.01, 1.682, 0.0), rot_euler=(0.0, 0.0, hat_tilt), mat_idx=m_bronze)
    add_box(bm, (0.022, 0.036, 0.044), center=(-0.130, 1.670, 0.0), rot_euler=(0.0, 0.0, hat_tilt), mat_idx=m_bronze, bevel=0.004)


# ---------------------------------------------------------------------------
# 10. boss_throne_table.glb
# ---------------------------------------------------------------------------
def build_boss_throne_table(bm: bmesh.types.BMesh, pal: MaterialPalette) -> None:
    """
    Modular Dark Gothic Boss Room Centerpiece (neutral obsidian stone + aged bronze):
      - Altar chess table: 2.4m (X) x 1.5m (Z), height 0.86m + raised 8x8 stone chessboard + 2 candlesticks
      - Gothic Spiked Throne at z = -1.45m (backrest height 2.80m) facing +Z
      - Seated Hooded Boss Entity on the throne with glowing red-gold eyes facing +Z
      - Player's Gothic stone/wood chair at z = +1.35m facing -Z
    """
    m_obs = pal.get("obsidian")
    m_stone = pal.get("stone_dark")
    m_trim = pal.get("stone_trim")
    m_bronze = pal.get("bronze")
    m_cloak = pal.get("cloth_dark")
    m_crim = pal.get("cloth_crimson")
    m_eye = pal.get("eye_boss")

    # === 1. OBSIDIAN ALTAR CHESS TABLE (2.40m x 1.50m, y = 0..0.86m) ===
    # Stepped altar plinth base
    add_box(bm, (2.20, 0.12, 1.32), center=(0.0, 0.06, 0.0), mat_idx=m_stone, bevel=0.018)
    add_box(bm, (2.02, 0.08, 1.16), center=(0.0, 0.16, 0.0), mat_idx=m_trim, bevel=0.014)
    # 2 Heavy carved stone pedestal piers supporting the altar slab
    for sx in (-0.72, 0.72):
        add_box(bm, (0.48, 0.56, 1.02), center=(sx, 0.48, 0.0), mat_idx=m_obs, bevel=0.016)
        add_box(bm, (0.54, 0.08, 1.08), center=(sx, 0.72, 0.0), mat_idx=m_trim, bevel=0.012)
        # Bronze occult trim strip on pier faces
        for sz in (-0.52, 0.52):
            add_box(bm, (0.16, 0.42, 0.03), center=(sx, 0.46, sz), mat_idx=m_bronze, bevel=0.005)
    # Central stone beam connecting piers
    add_box(bm, (1.10, 0.36, 0.52), center=(0.0, 0.44, 0.0), mat_idx=m_stone, bevel=0.014)

    # Massive beveled obsidian tabletop (2.40m x 1.50m, y = 0.76..0.86m)
    add_box(bm, (2.40, 0.10, 1.50), center=(0.0, 0.81, 0.0), mat_idx=m_obs, bevel=0.022, bevel_segments=2)
    # Bronze edge inlay around altar slab
    add_box(bm, (2.42, 0.022, 1.52), center=(0.0, 0.77, 0.0), mat_idx=m_bronze, bevel=0.004)

    # Raised 8x8 Stone Chessboard centered on the altar
    add_chessboard_3d(
        bm, pal, center_xz=(0.0, 0.0), base_y=0.86, board_size=0.96,
        light_mat="stone_trim", dark_mat="obsidian", frame_mat="bronze", add_pieces=True,
    )
    # 2 Heavy Altar Candlesticks flanking the board
    add_candlestick(bm, pal, (-0.92, 0.86, -0.35), scale=1.30)
    add_candlestick(bm, pal, (0.92, 0.86, -0.35), scale=1.30)

    # === 2. GOTHIC SPIKED THRONE at z = -1.45m (height 2.80m, facing +Z) ===
    tz = -1.45
    # Stepped throne dais
    add_box(bm, (1.28, 0.14, 1.08), center=(0.0, 0.07, tz + 0.04), mat_idx=m_stone, bevel=0.018)
    # Throne seat pedestal & cushion
    add_box(bm, (0.94, 0.44, 0.82), center=(0.0, 0.36, tz), mat_idx=m_obs, bevel=0.016)
    add_box(bm, (0.80, 0.08, 0.70), center=(0.0, 0.60, tz + 0.04), mat_idx=m_crim, bevel=0.022, bevel_segments=2, smooth=True)
    # Heavy carved armrests
    for sx in (-1.0, 1.0):
        add_box(bm, (0.16, 0.38, 0.82), center=(sx * 0.44, 0.74, tz + 0.04), mat_idx=m_stone, bevel=0.014)
        add_box(bm, (0.20, 0.07, 0.88), center=(sx * 0.44, 0.94, tz + 0.06), mat_idx=m_trim, bevel=0.014)
        add_sphere(bm, 0.065, center=(sx * 0.44, 0.95, tz + 0.48), mat_idx=m_bronze)

    # Towering Gothic throne backrest (z = tz - 0.36, rising to y = 2.80m)
    bz = tz - 0.36
    add_box(bm, (0.96, 1.80, 0.16), center=(0.0, 1.46, bz), mat_idx=m_obs, bevel=0.018)
    # Twin side columns of throne backrest
    for sx in (-1.0, 1.0):
        add_box(bm, (0.18, 2.04, 0.22), center=(sx * 0.48, 1.56, bz), mat_idx=m_stone, bevel=0.014)
        # Sharp outer stone spires
        add_lathe_y(bm, [(0.085, 0.0), (0.045, 0.30), (0.008, 0.56)], center=(sx * 0.48, 2.02, bz), segments=6, mat_idx=m_trim, smooth=False)
        # Inner flanking spikes
        add_lathe_y(bm, [(0.075, 0.0), (0.038, 0.28), (0.008, 0.52)], center=(sx * 0.24, 2.18, bz), segments=6, mat_idx=m_stone, smooth=False)

    # Central towering Gothic spire reaching y = 2.80m
    add_lathe_y(bm, [(0.14, 0.0), (0.08, 0.34), (0.010, 0.68)], center=(0.0, 2.12, bz), segments=6, mat_idx=m_trim, smooth=False)
    # Bronze occult halo ring behind Boss's head
    add_torus_y(bm, major_r=0.34, minor_r=0.024, major_seg=28, minor_seg=8, center=(0.0, 1.72, bz + 0.11), rot_euler=(math.radians(90.0), 0.0, 0.0), mat_idx=m_bronze)

    # === 3. SEATED HOODED BOSS ENTITY on Throne (facing +Z) ===
    ez = tz + 0.02
    # Draped lower robe & seated knees pooling over the throne front
    robe_lower = [
        (0.38, 0.14), (0.34, 0.36), (0.30, 0.56), (0.28, 0.72),
    ]
    add_lathe_y(
        bm, robe_lower, center=(0.0, 0.0, ez + 0.20), segments=24, mat_idx=m_cloak,
        smooth=True, scale_xz=(1.05, 0.82), pleat_amp=0.030, pleat_freq=8,
    )
    # Seated upper torso draped in heavy cloak with crimson inner stole
    boss_torso = [
        (0.28, 0.64), (0.27, 0.92), (0.32, 1.24), (0.35, 1.44), (0.20, 1.54),
    ]
    add_lathe_y(
        bm, boss_torso, center=(0.0, 0.0, ez - 0.06), segments=24, mat_idx=m_cloak,
        smooth=True, scale_xz=(1.08, 0.80), pleat_amp=0.022, pleat_freq=7,
    )
    # Crimson stole / occult mantle strip down front of chest
    add_box(bm, (0.14, 0.72, 0.06), center=(0.0, 1.08, ez + 0.20), mat_idx=m_crim, bevel=0.018, smooth=True)
    # Bronze occult clasp at chest
    add_sphere(bm, 0.048, center=(0.0, 1.38, ez + 0.22), scale=(1.0, 1.0, 0.45), mat_idx=m_bronze)

    # Shrouded shoulders & arms resting on throne armrests
    for sx in (-1.0, 1.0):
        add_sphere(bm, 0.135, center=(sx * 0.34, 1.40, ez - 0.04), scale=(1.05, 0.90, 1.0), mat_idx=m_cloak)
        add_cylinder_between(bm, (sx * 0.34, 1.40, ez - 0.04), (sx * 0.42, 1.04, ez + 0.04), 0.095, 0.080, 14, m_cloak)
        add_cylinder_between(bm, (sx * 0.42, 1.04, ez + 0.04), (sx * 0.44, 1.00, ez + 0.38), 0.082, 0.064, 14, m_cloak)
        # Gauntleted bronze/obsidian hand gripping armrest end
        add_sphere(bm, 0.056, center=(sx * 0.44, 1.00, ez + 0.43), scale=(0.95, 0.78, 1.15), mat_idx=m_obs)

    # Deep pointed Gothic hood arching over shadowed void face (y = 1.48..1.92)
    hood_prof = [
        (0.21, 1.48), (0.23, 1.62), (0.20, 1.76), (0.12, 1.86), (0.02, 1.94),
    ]
    add_lathe_y(
        bm, hood_prof, center=(0.0, 0.0, ez - 0.04), rot_euler=(math.radians(10.0), 0.0, 0.0),
        segments=22, mat_idx=m_cloak, smooth=True, scale_xz=(0.92, 1.12), pleat_amp=0.016, pleat_freq=6,
    )
    # Deep shadow void inside hood
    add_sphere(bm, 0.125, center=(0.0, 1.66, ez + 0.02), scale=(0.88, 1.05, 0.95), mat_idx=m_obs)
    # 2 Piercing glowing red-gold eyes staring straight toward +Z!
    for sx in (-0.042, 0.042):
        add_sphere(bm, 0.017, center=(sx, 1.68, ez + 0.135), scale=(1.25, 0.65, 0.60), u_segments=10, v_rings=8, mat_idx=m_eye)

    # === 4. PLAYER'S GOTHIC CHAIR at z = +1.35m (facing -Z) ===
    add_gothic_chair(
        bm, pal, pos=(0.0, 0.0, 1.35), yaw=math.pi,
        wood_key="stone_dark", cushion_key="leather", trim_key="bronze", height_scale=1.08,
    )


# ---------------------------------------------------------------------------
# Export Pipeline (Godot coords -> Blender coords -> glTF Y-up GLB)
# ---------------------------------------------------------------------------
PROP_SPECS = [
    ("bar_counter.glb",        "BarCounter",        build_bar_counter),
    ("bar_stool.glb",          "BarStool",          build_bar_stool),
    ("practice_table.glb",     "PracticeTable",     build_practice_table),
    ("lantern_chandelier.glb", "LanternChandelier", build_lantern_chandelier),
    ("wall_torch.glb",         "WallTorch",         build_wall_torch),
    ("gothic_arch.glb",        "GothicArch",        build_gothic_arch),
    ("painting_frame.glb",     "PaintingFrame",     build_painting_frame),
    ("qliphoth_stand.glb",     "QliphothStand",     build_qliphoth_stand),
    ("bartender_npc.glb",      "BartenderNPC",      build_bartender_npc),
    ("boss_throne_table.glb",  "BossThroneTable",   build_boss_throne_table),
]


def generate_all_props() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    godot_to_blender = Matrix.Rotation(math.radians(90.0), 4, "X")

    for idx, (filename, obj_name, builder_fn) in enumerate(PROP_SPECS, start=1):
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
        print(f"[Ag4] ({idx:02d}/10) Exported: {out_path} ({size_kb:.1f} KB, mats={len(pal.materials)}, polys={len(mesh.polygons)})")

    print(f"[Ag4] All 10 Dark Gothic PBR props generated in {OUTPUT_DIR}")


if __name__ == "__main__":
    generate_all_props()
