# E:\ChessToDie\tools\blender\generate_qliphoth_doors.py
# Python / Blender bpy / Chess to Die (Ag4 - Milestone 2B: 10 Qliphoth 3D Doors .glb)
"""
Procedural Low-Poly Dark Fantasy Gothic/Tarot 3D generator for all 10 Qliphoth Boss Doors:
  - E:\ChessToDie\assets\models\door_01.glb .. door_10.glb

Specifications (tasks/blender_spec.md):
  - Lightweight < 500 KB per .glb
  - Bottom center at origin (0, 0, 0)
  - Height: 4.0m (Blender Z in [0.0, 4.0] -> glTF/Godot Y in [0.0, 4.0])
  - Width: 2.4m (Blender X in [-1.2, +1.2] -> glTF/Godot X in [-1.2, +1.2])
  - Front facing +Z in glTF/Godot (built facing -Y in Blender with export_yup=True)
  - PBR Principled BSDF materials + subtle Emission for occult sigils & runes

Run with:
  & "E:\\blender\\blender.exe" --background --python E:\\ChessToDie\\tools\\blender\\generate_qliphoth_doors.py
"""

import math
import os
import bpy
import bmesh
from mathutils import Matrix, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "assets", "models")

TARGET_WIDTH = 2.4
TARGET_HEIGHT = 4.0


# ---------------------------------------------------------------------------
# Color & Material Helpers (PBR + Emission for Godot Forward+)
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
    metallic: float = 0.2,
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


# ---------------------------------------------------------------------------
# Low-Poly BMesh Geometry Primitives
# ---------------------------------------------------------------------------
def add_box(
    bm: bmesh.types.BMesh,
    size: tuple[float, float, float],
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
    mat_idx: int = 0,
    smooth: bool = False,
) -> None:
    mat = (
        Matrix.Translation(center)
        @ Matrix.Rotation(rot_euler[2], 4, "Z")
        @ Matrix.Rotation(rot_euler[1], 4, "Y")
        @ Matrix.Rotation(rot_euler[0], 4, "X")
        @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    )
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = set(res["verts"])
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_idx
            f.smooth = smooth


def add_cone(
    bm: bmesh.types.BMesh,
    radius1: float,
    radius2: float,
    depth: float,
    segments: int = 8,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
    mat_idx: int = 0,
    smooth: bool = False,
) -> None:
    mat = (
        Matrix.Translation(center)
        @ Matrix.Rotation(rot_euler[2], 4, "Z")
        @ Matrix.Rotation(rot_euler[1], 4, "Y")
        @ Matrix.Rotation(rot_euler[0], 4, "X")
    )
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius1,
        radius2=radius2,
        depth=depth,
        matrix=mat,
    )
    verts = set(res["verts"])
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_idx
            f.smooth = smooth


def add_sphere(
    bm: bmesh.types.BMesh,
    radius: float,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
    u_segments: int = 12,
    v_rings: int = 8,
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


def add_torus(
    bm: bmesh.types.BMesh,
    major_r: float,
    minor_r: float,
    major_seg: int = 20,
    minor_seg: int = 6,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
    mat_idx: int = 0,
    smooth: bool = False,
) -> None:
    mat = (
        Matrix.Translation(center)
        @ Matrix.Rotation(rot_euler[2], 4, "Z")
        @ Matrix.Rotation(rot_euler[1], 4, "Y")
        @ Matrix.Rotation(rot_euler[0], 4, "X")
    )
    rings = []
    for i in range(major_seg):
        theta = 2.0 * math.pi * i / major_seg
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(minor_seg):
            phi = 2.0 * math.pi * j / minor_seg
            cp, sp = math.cos(phi), math.sin(phi)
            r = major_r + minor_r * cp
            p = mat @ Vector((r * ct, r * st, minor_r * sp))
            ring.append(bm.verts.new(p))
        rings.append(ring)

    for i in range(major_seg):
        inext = (i + 1) % major_seg
        for j in range(minor_seg):
            jnext = (j + 1) % minor_seg
            f = bm.faces.new((rings[i][j], rings[inext][j], rings[inext][jnext], rings[i][jnext]))
            f.material_index = mat_idx
            f.smooth = smooth


def add_polygon_xz(
    bm: bmesh.types.BMesh,
    points_xz: list[tuple[float, float]],
    y_center: float,
    thickness: float,
    mat_idx: int = 0,
) -> None:
    """Extrude a 2D polygon in XZ centered at y_center along Y."""
    half_t = thickness * 0.5
    front_v = [bm.verts.new((x, y_center - half_t, z)) for (x, z) in points_xz]
    back_v = [bm.verts.new((x, y_center + half_t, z)) for (x, z) in points_xz]

    n = len(points_xz)
    faces = [
        bm.faces.new(front_v),
        bm.faces.new(list(reversed(back_v))),
    ]
    for i in range(n):
        j = (i + 1) % n
        faces.append(bm.faces.new((front_v[j], front_v[i], back_v[i], back_v[j])))

    for f in faces:
        f.material_index = mat_idx
        f.smooth = False


def add_chain_strand(
    bm: bmesh.types.BMesh,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    links_count: int = 8,
    sag: float = 0.14,
    link_r: float = 0.055,
    mat_idx: int = 2,
) -> None:
    """Build a low-poly draped chain between p0 and p1."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    direction = (v1 - v0).normalized()
    yaw = math.atan2(direction.y, direction.x)
    for i in range(links_count):
        t = (i + 0.5) / links_count
        pos = v0.lerp(v1, t)
        pos.z -= sag * 4.0 * t * (1.0 - t)
        rot_x = math.radians(90.0 if i % 2 == 0 else 25.0)
        add_torus(
            bm,
            major_r=link_r,
            minor_r=link_r * 0.28,
            major_seg=8,
            minor_seg=4,
            center=(pos.x, pos.y, pos.z),
            rot_euler=(rot_x, 0.0, yaw),
            mat_idx=mat_idx,
            smooth=False,
        )


# ---------------------------------------------------------------------------
# Base Gothic Door Architecture (exact 2.4m wide x 4.0m tall, front -Y)
# Material slots:
#   0: Primary stone / obsidian frame
#   1: Recessed door panel slab
#   2: Metallic / ornamental trim
#   3: Primary emission sigil / runes
#   4: Secondary emission accent
# ---------------------------------------------------------------------------
def build_gothic_door_base(bm: bmesh.types.BMesh, arch_peak_z: float = 3.82) -> None:
    # Stepped plinth (width = 2.40m, z in [0.0, 0.22])
    add_box(bm, size=(2.40, 0.62, 0.12), center=(0.0, 0.0, 0.06), mat_idx=0)
    add_box(bm, size=(2.24, 0.54, 0.10), center=(0.0, 0.0, 0.17), mat_idx=2)

    # Twin outer Gothic pillars (x = +-1.02, outer edge at +-1.18)
    for side in (-1.0, 1.0):
        px = side * 1.02
        add_box(bm, size=(0.32, 0.48, 2.86), center=(px, 0.0, 1.65), mat_idx=0)
        # Pillar base & capital moldings
        add_box(bm, size=(0.38, 0.54, 0.14), center=(px, 0.0, 0.29), mat_idx=2)
        add_box(bm, size=(0.38, 0.54, 0.16), center=(px, 0.0, 3.04), mat_idx=2)
        # Vertical front rib on pillar
        add_box(bm, size=(0.10, 0.10, 2.66), center=(px, -0.25, 1.65), mat_idx=2)
        # Glowing rune strip inset along each pillar
        add_box(bm, size=(0.04, 0.04, 2.10), center=(px, -0.29, 1.65), mat_idx=3)

    # Pointed Gothic arch frame (outer arch + inner bevel)
    arch_outer = [
        (-1.18, 3.08),
        (-1.10, 3.44),
        (-0.76, 3.74),
        (0.00, arch_peak_z),
        (0.76, 3.74),
        (1.10, 3.44),
        (1.18, 3.08),
        (0.86, 3.08),
        (0.74, 3.36),
        (0.48, 3.54),
        (0.00, arch_peak_z - 0.26),
        (-0.48, 3.54),
        (-0.74, 3.36),
        (-0.86, 3.08),
    ]
    # Build arch as two symmetric angled segments + keystone for clean convex faces
    for side in (-1.0, 1.0):
        add_box(
            bm,
            size=(0.34, 0.50, 0.72),
            center=(side * 0.90, 0.0, 3.36),
            rot_euler=(0.0, side * math.radians(34.0), 0.0),
            mat_idx=0,
        )
        add_box(
            bm,
            size=(0.32, 0.48, 0.86),
            center=(side * 0.40, 0.0, 3.66),
            rot_euler=(0.0, side * math.radians(66.0), 0.0),
            mat_idx=0,
        )
    # Arch keystone & finial spire reaching Z = 4.0
    add_box(bm, size=(0.32, 0.56, 0.34), center=(0.0, -0.02, 3.76), mat_idx=2)
    add_cone(bm, radius1=0.14, radius2=0.015, depth=0.22, segments=6, center=(0.0, -0.02, 3.89), mat_idx=2)

    # Recessed double door slabs (left & right leaves)
    for side in (-1.0, 1.0):
        add_box(bm, size=(0.82, 0.22, 3.22), center=(side * 0.43, 0.06, 1.83), mat_idx=1)
        # Raised Gothic framing strips on each leaf
        add_box(bm, size=(0.66, 0.06, 0.08), center=(side * 0.43, -0.06, 0.50), mat_idx=2)
        add_box(bm, size=(0.66, 0.06, 0.08), center=(side * 0.43, -0.06, 2.90), mat_idx=2)
        add_box(bm, size=(0.07, 0.06, 2.40), center=(side * 0.14, -0.06, 1.70), mat_idx=2)
        add_box(bm, size=(0.07, 0.06, 2.40), center=(side * 0.72, -0.06, 1.70), mat_idx=2)

    # Central seam astragal bar
    add_box(bm, size=(0.08, 0.10, 3.28), center=(0.0, -0.06, 1.84), mat_idx=2)


# ---------------------------------------------------------------------------
# 10 Boss-Specific Sculptural Ornaments (Front = -Y)
# ---------------------------------------------------------------------------
def decorate_door_01_naamah(bm: bmesh.types.BMesh) -> None:
    """#1 Naamah (Nahemoth): Obsidian gate with crossed chains & charm talisman."""
    add_chain_strand(bm, (-0.98, -0.22, 2.80), (0.98, -0.22, 1.15), links_count=10, sag=0.18, mat_idx=2)
    add_chain_strand(bm, (0.98, -0.22, 2.80), (-0.98, -0.22, 1.15), links_count=10, sag=0.18, mat_idx=2)
    add_chain_strand(bm, (-0.96, -0.22, 1.10), (0.96, -0.22, 1.10), links_count=9, sag=0.22, mat_idx=2)
    # Central charm medallion ring + glowing diamond seal
    add_torus(bm, major_r=0.38, minor_r=0.045, major_seg=20, minor_seg=6, center=(0.0, -0.20, 1.98), rot_euler=(math.radians(90.0), 0.0, 0.0), mat_idx=4)
    add_torus(bm, major_r=0.24, minor_r=0.030, major_seg=16, minor_seg=6, center=(0.0, -0.22, 1.98), rot_euler=(math.radians(90.0), 0.0, 0.0), mat_idx=3)
    diamond = [(0.0, 2.24), (0.18, 1.98), (0.0, 1.72), (-0.18, 1.98)]
    add_polygon_xz(bm, diamond, y_center=-0.22, thickness=0.06, mat_idx=3)
    # Hanging talisman pendants
    for x in (-0.48, 0.0, 0.48):
        add_box(bm, size=(0.12, 0.05, 0.24), center=(x, -0.24, 0.80), mat_idx=4)


def decorate_door_02_lilith(bm: bmesh.types.BMesh) -> None:
    """#2 Lilith (Gamaliel): Shattered mirror shards & glowing crescent moon."""
    # Crescent moon at upper center (composed of curved segments)
    for i in range(9):
        ang = math.radians(-115.0 + i * 28.0)
        r = 0.42
        x = r * math.cos(ang)
        z = 2.48 + r * math.sin(ang)
        thickness = 0.11 * math.sin(math.pi * (i + 0.5) / 9.0) + 0.03
        add_box(
            bm,
            size=(thickness, 0.09, 0.20),
            center=(x, -0.22, z),
            rot_euler=(0.0, ang, 0.0),
            mat_idx=3,
        )
    # Radiating shattered mirror shards across the door panels
    shard_specs = [
        ((-0.55, 1.40), (-0.12, 1.72), (-0.28, 1.12)),
        ((0.58, 1.52), (0.16, 1.80), (0.34, 1.18)),
        ((-0.44, 0.72), (-0.08, 1.06), (-0.56, 1.08)),
        ((0.46, 0.78), (0.12, 1.08), (0.58, 1.12)),
        ((-0.14, 1.24), (0.16, 1.36), (0.02, 0.84)),
        ((-0.62, 2.28), (-0.34, 2.50), (-0.42, 2.00)),
        ((0.62, 2.28), (0.34, 2.50), (0.42, 2.00)),
    ]
    for idx, pts in enumerate(shard_specs):
        add_polygon_xz(bm, list(pts), y_center=-0.16 - (idx % 2) * 0.04, thickness=0.05, mat_idx=4 if idx % 2 == 0 else 3)


def decorate_door_03_adramalech(bm: bmesh.types.BMesh) -> None:
    """#3 Adramalech (Samael): Peacock feather fan crest & glowing venom chalice."""
    # Peacock feather fan radiating around upper arch
    for i in range(-4, 5):
        ang = math.radians(i * 19.0)
        r = 0.66
        fx = math.sin(ang) * r
        fz = 2.66 + math.cos(ang) * r
        add_box(
            bm,
            size=(0.07, 0.06, 0.58),
            center=(fx * 0.65, -0.18, 2.66 + math.cos(ang) * r * 0.65),
            rot_euler=(0.0, ang, 0.0),
            mat_idx=2,
        )
        # Glowing peacock eye-spot at feather tip
        add_sphere(bm, radius=0.095, center=(fx, -0.22, fz), scale=(0.85, 0.45, 1.2), mat_idx=3, smooth=False)
        add_sphere(bm, radius=0.048, center=(fx, -0.26, fz), scale=(0.85, 0.45, 1.1), mat_idx=4, smooth=False)

    # Central venom chalice / amphora relief
    add_cone(bm, radius1=0.22, radius2=0.07, depth=0.24, segments=8, center=(0.0, -0.20, 1.05), mat_idx=2)
    add_cone(bm, radius1=0.08, radius2=0.30, depth=0.46, segments=8, center=(0.0, -0.20, 1.48), mat_idx=2)
    # Overflowing toxic green orb + dripping poison veins
    add_sphere(bm, radius=0.22, center=(0.0, -0.22, 1.76), scale=(1.0, 0.55, 0.9), mat_idx=3)
    for x, h in ((-0.26, 0.85), (0.0, 1.05), (0.26, 0.78)):
        add_box(bm, size=(0.05, 0.05, h), center=(x, -0.16, 1.18 - h * 0.25), mat_idx=3)


def decorate_door_04_baal(bm: bmesh.types.BMesh) -> None:
    """#4 Baal (Zaraq): Jagged lightning bolts & twin angular black crow wings."""
    # Sculpted angular crow wings spreading across the upper door
    for side in (-1.0, 1.0):
        wing = [
            (side * 0.12, 2.55),
            (side * 0.68, 2.98),
            (side * 1.12, 3.16),
            (side * 1.06, 2.74),
            (side * 1.14, 2.48),
            (side * 0.94, 2.28),
            (side * 0.96, 2.02),
            (side * 0.52, 1.96),
            (side * 0.14, 2.12),
        ]
        if side < 0:
            wing = list(reversed(wing))
        add_polygon_xz(bm, wing, y_center=-0.22, thickness=0.10, mat_idx=2)

    # Glowing electric lightning bolt zigzags down the doors
    bolt_pts = [
        (0.06, 3.30),
        (-0.24, 2.65),
        (0.18, 2.35),
        (-0.20, 1.65),
        (0.14, 1.40),
        (-0.08, 0.56),
    ]
    for i in range(len(bolt_pts) - 1):
        x0, z0 = bolt_pts[i]
        x1, z1 = bolt_pts[i + 1]
        cx, cz = (x0 + x1) * 0.5, (z0 + z1) * 0.5
        length = math.hypot(x1 - x0, z1 - z0)
        ang = math.atan2(x1 - x0, z1 - z0)
        add_box(
            bm,
            size=(0.09, 0.08, length + 0.06),
            center=(cx, -0.26, cz),
            rot_euler=(0.0, ang, 0.0),
            mat_idx=3,
        )
    # Central crow skull / storm core
    add_cone(bm, radius1=0.18, radius2=0.02, depth=0.34, segments=6, center=(0.0, -0.30, 2.32), rot_euler=(math.radians(180.0), 0.0, 0.0), mat_idx=4)


def decorate_door_05_belphegor(bm: bmesh.types.BMesh) -> None:
    """#5 Belphegor (Thagirion): Decayed monumental hourglass & cracked tombstone."""
    # Monumental hourglass frame in center
    add_box(bm, size=(0.94, 0.24, 0.14), center=(0.0, -0.20, 2.86), mat_idx=2)
    add_box(bm, size=(0.94, 0.24, 0.14), center=(0.0, -0.20, 1.02), mat_idx=2)
    for side in (-1.0, 1.0):
        add_cone(bm, radius1=0.055, radius2=0.055, depth=1.84, segments=8, center=(side * 0.38, -0.20, 1.94), mat_idx=2)
    # Upper & lower hourglass bulbs (glowing ochre sand)
    add_cone(bm, radius1=0.05, radius2=0.34, depth=0.82, segments=10, center=(0.0, -0.20, 2.38), mat_idx=3)
    add_cone(bm, radius1=0.34, radius2=0.05, depth=0.82, segments=10, center=(0.0, -0.20, 1.50), mat_idx=3)
    # Cracked tombstone slab relief at base + jagged fracture lines
    tomb = [(-0.54, 0.24), (0.54, 0.24), (0.54, 0.84), (0.28, 1.00), (-0.28, 1.00), (-0.54, 0.84)]
    add_polygon_xz(bm, tomb, y_center=-0.16, thickness=0.12, mat_idx=0)
    # Glowing decay fissure cracks
    for x, z, tilt, h in ((-0.46, 2.40, 24.0, 0.65), (0.48, 1.70, -28.0, 0.72), (-0.18, 0.68, 18.0, 0.45)):
        add_box(bm, size=(0.045, 0.06, h), center=(x, -0.23, z), rot_euler=(0.0, math.radians(tilt), 0.0), mat_idx=4)


def decorate_door_06_asmodeus(bm: bmesh.types.BMesh) -> None:
    """#6 Asmodeus (Golachab): Infernal forge gate with magma fissures & fiery shackles."""
    # Glowing lava fissure network splitting both doors
    cracks = [
        ((-0.62, 2.85), (-0.18, 2.25)),
        ((-0.18, 2.25), (0.22, 1.75)),
        ((0.22, 1.75), (0.64, 1.15)),
        ((0.60, 2.75), (0.14, 2.10)),
        ((-0.18, 2.25), (-0.56, 1.35)),
        ((0.0, 3.25), (0.0, 0.45)),
    ]
    for (x0, z0), (x1, z1) in cracks:
        cx, cz = (x0 + x1) * 0.5, (z0 + z1) * 0.5
        length = math.hypot(x1 - x0, z1 - z0)
        ang = math.atan2(x1 - x0, z1 - z0)
        add_box(bm, size=(0.08, 0.07, length), center=(cx, -0.15, cz), rot_euler=(0.0, ang, 0.0), mat_idx=3)

    # Heavy infernal iron shackles & fiery chains
    for side in (-1.0, 1.0):
        add_torus(bm, major_r=0.22, minor_r=0.055, major_seg=12, minor_seg=6, center=(side * 0.52, -0.24, 1.92), rot_euler=(math.radians(90.0), 0.0, 0.0), mat_idx=2)
        add_torus(bm, major_r=0.14, minor_r=0.032, major_seg=10, minor_seg=5, center=(side * 0.52, -0.26, 1.92), rot_euler=(math.radians(90.0), 0.0, 0.0), mat_idx=4)
    add_chain_strand(bm, (-0.52, -0.26, 1.92), (0.52, -0.26, 1.92), links_count=7, sag=0.24, mat_idx=4)
    # Forge anvil keystone at upper arch
    anvil = [(-0.42, 3.38), (0.42, 3.38), (0.26, 3.16), (-0.26, 3.16)]
    add_polygon_xz(bm, anvil, y_center=-0.24, thickness=0.16, mat_idx=2)


def decorate_door_07_astaroth(bm: bmesh.types.BMesh) -> None:
    """#7 Astaroth (Gha): Shattered royal crown & devouring rows of fangs."""
    # Shattered jagged royal crown mounted at upper arch
    add_box(bm, size=(1.10, 0.14, 0.16), center=(0.0, -0.24, 2.84), mat_idx=2)
    crown_spikes = [
        (-0.46, 3.24, -14.0, 0.42),
        (-0.18, 3.38, -5.0, 0.56),
        (0.16, 3.32, 8.0, 0.48),
        (0.48, 3.18, 18.0, 0.36),
    ]
    for cx, cz, tilt, h in crown_spikes:
        add_cone(bm, radius1=0.11, radius2=0.015, depth=h, segments=6, center=(cx, -0.24, cz), rot_euler=(0.0, math.radians(tilt), 0.0), mat_idx=4)

    # Devouring fangs lining left and right inner edges of the doorway
    for i in range(6):
        z = 0.66 + i * 0.36
        fang_len = 0.28 + (0.08 if i in (2, 3) else 0.0)
        for side in (-1.0, 1.0):
            add_cone(
                bm,
                radius1=0.085,
                radius2=0.012,
                depth=fang_len,
                segments=6,
                center=(side * (0.64 - fang_len * 0.35), -0.20, z),
                rot_euler=(0.0, side * math.radians(-90.0), 0.0),
                mat_idx=3 if i % 2 == 0 else 4,
            )
    # Crimson gullet glow down the central gap
    add_box(bm, size=(0.14, 0.06, 2.25), center=(0.0, -0.14, 1.66), mat_idx=3)


def decorate_door_08_lucifuge(bm: bmesh.types.BMesh) -> None:
    """#8 Lucifuge Rofocale (Satariel): Black mist veil & hidden glowing occult eye."""
    # Layered jagged shadow-veil drapery panels across the door
    for side in (-1.0, 1.0):
        veil = [
            (side * 0.16, 3.20),
            (side * 0.86, 3.10),
            (side * 0.92, 0.48),
            (side * 0.62, 0.72),
            (side * 0.40, 0.42),
            (side * 0.20, 0.82),
        ]
        if side < 0:
            veil = list(reversed(veil))
        add_polygon_xz(bm, veil, y_center=-0.16, thickness=0.08, mat_idx=0)

    # Large hidden occult eye peering from upper center
    eye_outline = [
        (-0.56, 2.18),
        (-0.26, 2.48),
        (0.00, 2.56),
        (0.26, 2.48),
        (0.56, 2.18),
        (0.26, 1.88),
        (0.00, 1.80),
        (-0.26, 1.88),
    ]
    add_polygon_xz(bm, eye_outline, y_center=-0.22, thickness=0.06, mat_idx=3)
    # Iris & vertical slit pupil
    add_sphere(bm, radius=0.22, center=(0.0, -0.25, 2.18), scale=(1.0, 0.35, 1.0), mat_idx=4)
    add_box(bm, size=(0.07, 0.10, 0.34), center=(0.0, -0.30, 2.18), mat_idx=0)


def decorate_door_09_beelzebub(bm: bmesh.types.BMesh) -> None:
    """#9 Beelzebub (Ghagiel): Inverted balance scales & Gothic fly wings."""
    # Pair of veined Gothic fly wings behind the upper door
    for side in (-1.0, 1.0):
        wing = [
            (side * 0.10, 2.48),
            (side * 0.56, 2.86),
            (side * 1.08, 2.74),
            (side * 1.14, 2.34),
            (side * 0.88, 1.98),
            (side * 0.42, 1.96),
            (side * 0.10, 2.18),
        ]
        if side < 0:
            wing = list(reversed(wing))
        add_polygon_xz(bm, wing, y_center=-0.18, thickness=0.06, mat_idx=3)
        # Wing vein ribs
        for ang_deg in (-15.0, 10.0, 32.0):
            add_box(
                bm,
                size=(0.76, 0.08, 0.04),
                center=(side * 0.58, -0.22, 2.42 + ang_deg * 0.004),
                rot_euler=(0.0, side * math.radians(ang_deg), 0.0),
                mat_idx=2,
            )

    # Inverted balance scales (base at top, tilted beam hanging below)
    add_cone(bm, radius1=0.05, radius2=0.05, depth=1.50, segments=8, center=(0.0, -0.24, 1.85), mat_idx=2)
    add_box(bm, size=(1.18, 0.08, 0.08), center=(0.0, -0.26, 1.24), rot_euler=(0.0, math.radians(12.0), 0.0), mat_idx=2)
    # Inverted scale pans (pointing upside-down)
    for side, z_pan in ((-1.0, 1.56), (1.0, 1.32)):
        add_cone(bm, radius1=0.22, radius2=0.06, depth=0.14, segments=10, center=(side * 0.54, -0.26, z_pan), mat_idx=4)
        add_box(bm, size=(0.03, 0.03, 0.34), center=(side * 0.54, -0.26, z_pan - 0.18), mat_idx=2)


def decorate_door_10_satan_moloch(bm: bmesh.types.BMesh) -> None:
    """#10 Satan & Moloch (Thaumiel): Grand Twin-Peak Horn Gate & central black-hole vortex."""
    # Twin towering curved demonic horn pillars reaching Z = 4.0m
    for side in (-1.0, 1.0):
        # Lower horn segment
        add_cone(
            bm,
            radius1=0.20,
            radius2=0.14,
            depth=0.58,
            segments=8,
            center=(side * 1.04, -0.04, 3.34),
            rot_euler=(math.radians(-6.0), side * math.radians(14.0), 0.0),
            mat_idx=2,
        )
        # Upper curved horn tip reaching Z = 4.00
        add_cone(
            bm,
            radius1=0.13,
            radius2=0.02,
            depth=0.52,
            segments=8,
            center=(side * 0.96, -0.08, 3.74),
            rot_euler=(math.radians(-10.0), side * math.radians(-18.0), 0.0),
            mat_idx=4,
        )

    # Central swirling black-hole vortex rings (crimson + blazing gold)
    add_torus(bm, major_r=0.58, minor_r=0.055, major_seg=24, minor_seg=6, center=(0.0, -0.22, 1.92), rot_euler=(math.radians(90.0), 0.0, 0.0), mat_idx=4)
    add_torus(bm, major_r=0.40, minor_r=0.050, major_seg=20, minor_seg=6, center=(0.0, -0.24, 1.92), rot_euler=(math.radians(90.0), 0.0, 0.0), mat_idx=3)
    add_torus(bm, major_r=0.22, minor_r=0.040, major_seg=16, minor_seg=6, center=(0.0, -0.26, 1.92), rot_euler=(math.radians(90.0), 0.0, 0.0), mat_idx=4)
    # Dark singularity core
    add_sphere(bm, radius=0.16, center=(0.0, -0.24, 1.92), scale=(1.0, 0.40, 1.0), mat_idx=0)
    # Swirling vortex blades
    for i in range(6):
        ang = math.radians(i * 60.0)
        bx = math.cos(ang) * 0.50
        bz = 1.92 + math.sin(ang) * 0.50
        add_box(bm, size=(0.28, 0.06, 0.06), center=(bx, -0.24, bz), rot_euler=(0.0, -(ang + 0.55), 0.0), mat_idx=3)


# ---------------------------------------------------------------------------
# Exact Normalization & GLB Export Pipeline
# ---------------------------------------------------------------------------
def normalize_door_bounds(bm: bmesh.types.BMesh) -> None:
    """
    Guarantee bottom center at (0, 0, 0), height exactly 4.0m (Z in [0, 4.0]),
    and width <= 2.40m (scaled to exactly 2.40m if slightly wider/narrower).
    """
    if not bm.verts:
        return

    xs = [v.co.x for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    min_x, max_x = min(xs), max(xs)
    min_z, max_z = min(zs), max(zs)

    cx = (min_x + max_x) * 0.5
    cur_w = max_x - min_x
    cur_h = max_z - min_z

    sx = TARGET_WIDTH / cur_w if cur_w > 1e-5 else 1.0
    sz = TARGET_HEIGHT / cur_h if cur_h > 1e-5 else 1.0

    for v in bm.verts:
        v.co.x = (v.co.x - cx) * sx
        v.co.z = (v.co.z - min_z) * sz


DOOR_SPECS = [
    (
        "door_01.glb", "Door_01_Naamah", decorate_door_01_naamah,
        # (frame, slab, trim, emit1, emit2)
        ("#14101C", "#1E182B", "#8C6D3B", "#7B3FA0", "#D4A24C"),
    ),
    (
        "door_02.glb", "Door_02_Lilith", decorate_door_02_lilith,
        ("#181A28", "#23283D", "#7C8BA6", "#A8C8E8", "#8B5CF6"),
    ),
    (
        "door_03.glb", "Door_03_Adramalech", decorate_door_03_adramalech,
        ("#161E1C", "#1F2A26", "#7A6234", "#32E875", "#C9182B"),
    ),
    (
        "door_04.glb", "Door_04_Baal", decorate_door_04_baal,
        ("#1A1D24", "#242832", "#3A4252", "#38D9FF", "#90E8FF"),
    ),
    (
        "door_05.glb", "Door_05_Belphegor", decorate_door_05_belphegor,
        ("#2E2118", "#3D2C20", "#6B4C35", "#C8A84B", "#9E7832"),
    ),
    (
        "door_06.glb", "Door_06_Asmodeus", decorate_door_06_asmodeus,
        ("#1C1314", "#291818", "#4A2B24", "#FF4D1A", "#FF9E1B"),
    ),
    (
        "door_07.glb", "Door_07_Astaroth", decorate_door_07_astaroth,
        ("#241518", "#331A1E", "#9C7330", "#C4212E", "#E6B44C"),
    ),
    (
        "door_08.glb", "Door_08_Lucifuge", decorate_door_08_lucifuge,
        ("#0B0B10", "#14151C", "#505662", "#B8C2CC", "#DCE4ED"),
    ),
    (
        "door_09.glb", "Door_09_Beelzebub", decorate_door_09_beelzebub,
        ("#1A2117", "#242E1F", "#545E34", "#A4B82E", "#D4E147"),
    ),
    (
        "door_10.glb", "Door_10_SatanMoloch", decorate_door_10_satan_moloch,
        ("#140B0E", "#210E13", "#8F6A2B", "#D91E2A", "#FFD147"),
    ),
]


def generate_all_doors() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    for idx, (filename, obj_name, decorator_fn, colors) in enumerate(DOOR_SPECS, start=1):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene

        c_frame, c_slab, c_trim, c_emit1, c_emit2 = colors
        mats = [
            create_pbr_material(f"{obj_name}_Frame", c_frame, metallic=0.15, roughness=0.78),
            create_pbr_material(f"{obj_name}_Slab", c_slab, metallic=0.25, roughness=0.62),
            create_pbr_material(f"{obj_name}_Trim", c_trim, metallic=0.72, roughness=0.35),
            create_pbr_material(f"{obj_name}_EmitPrimary", c_emit1, metallic=0.10, roughness=0.30, emission_hex=c_emit1, emission_strength=2.2),
            create_pbr_material(f"{obj_name}_EmitSecondary", c_emit2, metallic=0.25, roughness=0.28, emission_hex=c_emit2, emission_strength=1.8),
        ]

        bm = bmesh.new()
        build_gothic_door_base(bm, arch_peak_z=3.74 if idx == 10 else 3.82)
        decorator_fn(bm)
        normalize_door_bounds(bm)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

        mesh = bpy.data.meshes.new(obj_name + "_Mesh")
        bm.to_mesh(mesh)
        bm.free()

        for m in mats:
            mesh.materials.append(m)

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
        print(f"[Ag4] ({idx:02d}/10) Exported: {out_path} ({size_kb:.1f} KB)")

    print(f"[Ag4] All 10 Qliphoth 3D doors generated in {OUTPUT_DIR}")


if __name__ == "__main__":
    generate_all_doors()
