# E:\ChessToDie\tools\blender\render_black_crow.py
# Python / Blender bpy / Chess to Die (Ag4 - Milestone 2B: Black Crow 3D-to-Pixel)
r"""
Procedural 3D-to-Pixel renderer for Boss #4 Baal's Black Crow piece:
  - E:\ChessToDie\assets\sprites\pieces\black_crow_white.png
  - E:\ChessToDie\assets\sprites\pieces\black_crow_black.png

Uses the exact 3D-to-Pixel pipeline from render_all_pieces.py:
  - 64x64 RGBA PNG, transparent film, filter_size=0.01 (no AA)
  - Freestyle #0A080C outline
  - 3-step CONSTANT Cel shading
  - Hard binary alpha post-process {0, 255}

Run with:
  & "E:\\blender\\blender.exe" --background --python E:\\ChessToDie\\tools\\blender\\render_black_crow.py
"""

import math
import os
import sys

import bpy
import bmesh

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import render_all_pieces as rap


# Pedestal profile matching the Gothic chess set in render_all_pieces.py
CROW_PEDESTAL_PROFILE = [
    (0.000, 0.000, False),
    (0.435, 0.000, True),
    (0.435, 0.080, True),
    (0.390, 0.130, True),
    (0.350, 0.165, False),
    (0.365, 0.210, True),
    (0.305, 0.255, True),
    (0.245, 0.300, False),
    (0.275, 0.340, True),
    (0.220, 0.375, True),
    (0.000, 0.380, False),
]


def build_black_crow() -> bpy.types.Object:
    """
    Build a perched Tarot Crow on a Gothic chess pedestal:
      - mat_idx 0: Primary body, wings, tail, pedestal
      - mat_idx 1: Accent trim (beak, talons, pedestal collar ring)
      - mat_idx 2: Eye accent (flat emission dot for readability at 64x64)
    """
    bm = bmesh.new()

    # 1. Gothic pedestal base
    rap.add_lathe(bm, CROW_PEDESTAL_PROFILE, segments=24, mat_idx=0)
    # Accent collar ring on pedestal
    rap.add_torus_ring(
        bm,
        major_r=0.255,
        minor_r=0.032,
        major_seg=24,
        minor_seg=8,
        center=(0.0, 0.0, 0.335),
        mat_idx=1,
        sharp=True,
    )

    # 2. Perched talons gripping the pedestal top (mat_idx=1)
    for side in (-1.0, 1.0):
        # Leg/ankle
        rap.add_cone(
            bm,
            radius1=0.042,
            radius2=0.036,
            depth=0.14,
            segments=8,
            center=(side * 0.105, -0.02, 0.42),
            rot_euler=(math.radians(10.0), side * math.radians(6.0), 0.0),
            mat_idx=1,
            sharp=True,
        )
        # Forward claws
        for toe_ang in (-0.32, 0.0, 0.32):
            rap.add_cone(
                bm,
                radius1=0.028,
                radius2=0.008,
                depth=0.13,
                segments=6,
                center=(side * 0.11 + math.sin(toe_ang) * 0.04, -0.10, 0.37),
                rot_euler=(math.radians(82.0), 0.0, toe_ang),
                mat_idx=1,
                sharp=True,
            )

    # 3. Crow torso (proud puffed chest + tapered rump, slightly turned 3/4)
    # Main breast/body
    rap.add_uv_sphere(
        bm,
        radius=0.235,
        center=(0.01, -0.02, 0.65),
        scale=(0.88, 0.96, 1.18),
        u_segments=16,
        v_rings=10,
        mat_idx=0,
    )
    # Upper shoulder / mantle
    rap.add_uv_sphere(
        bm,
        radius=0.195,
        center=(0.02, 0.00, 0.80),
        scale=(0.95, 0.88, 0.92),
        u_segments=16,
        v_rings=10,
        mat_idx=0,
    )
    # Neck ruff feathers (angular collar)
    rap.add_cone(
        bm,
        radius1=0.21,
        radius2=0.14,
        depth=0.16,
        segments=10,
        center=(0.03, -0.03, 0.87),
        rot_euler=(math.radians(8.0), 0.0, 0.0),
        mat_idx=0,
        sharp=True,
    )

    # 4. Tail feathers fanning downward/backward
    tail_poly = [
        (-0.14, 0.56),
        (0.10, 0.56),
        (0.18, 0.25),
        (0.06, 0.22),
        (-0.02, 0.27),
        (-0.10, 0.21),
        (-0.22, 0.26),
    ]
    rap.add_extruded_xz_polygon(
        bm,
        tail_poly,
        half_thickness=0.032,
        taper_front=0.85,
        rot_z=math.radians(-18.0),
        offset=(-0.06, 0.16, 0.0),
        mat_idx=0,
        sharp=True,
    )

    # 5. Half-spread angular Gothic wings (kept below head height for clean negative space)
    left_wing_pts = [
        (-0.10, 0.78),
        (-0.34, 0.90),
        (-0.58, 0.92),
        (-0.55, 0.79),
        (-0.62, 0.70),
        (-0.50, 0.62),
        (-0.52, 0.52),
        (-0.34, 0.48),
        (-0.14, 0.52),
    ]
    rap.add_extruded_xz_polygon(
        bm,
        left_wing_pts,
        half_thickness=0.040,
        taper_front=0.72,
        rot_z=math.radians(16.0),
        offset=(-0.02, 0.05, 0.0),
        mat_idx=0,
        sharp=True,
    )

    right_wing_pts = [
        (0.10, 0.78),
        (0.34, 0.90),
        (0.58, 0.92),
        (0.55, 0.79),
        (0.62, 0.70),
        (0.50, 0.62),
        (0.52, 0.52),
        (0.34, 0.48),
        (0.14, 0.52),
    ]
    rap.add_extruded_xz_polygon(
        bm,
        right_wing_pts,
        half_thickness=0.040,
        taper_front=0.72,
        rot_z=math.radians(-16.0),
        offset=(0.02, 0.05, 0.0),
        mat_idx=0,
        sharp=True,
    )

    # Secondary upper wing coverts
    for side in (-1.0, 1.0):
        rap.add_box(
            bm,
            size=(0.22, 0.09, 0.12),
            center=(side * 0.27, 0.02, 0.78),
            rot_euler=(math.radians(8.0), side * math.radians(-18.0), side * math.radians(-14.0)),
            mat_idx=0,
            sharp=True,
        )

    # 6. Crow head raised clear above wings so profile & beak pop at 64x64
    rap.add_uv_sphere(
        bm,
        radius=0.165,
        center=(-0.02, -0.04, 1.07),
        scale=(1.04, 1.02, 0.96),
        u_segments=16,
        v_rings=10,
        mat_idx=0,
    )
    # Angular crown crest swept back
    crest_pts = [
        (-0.18, 1.09),
        (-0.10, 1.24),
        (0.02, 1.21),
        (0.09, 1.11),
    ]
    rap.add_extruded_xz_polygon(
        bm,
        crest_pts,
        half_thickness=0.048,
        taper_front=0.70,
        rot_z=math.radians(-6.0),
        offset=(0.0, -0.02, 0.0),
        mat_idx=0,
        sharp=True,
    )

    # 7. Prominent sharp Tarot Crow beak pointing cleanly to +X in open silhouette
    # Upper hooked mandible
    rap.add_cone(
        bm,
        radius1=0.072,
        radius2=0.010,
        depth=0.36,
        segments=6,
        center=(0.24, -0.07, 1.08),
        rot_euler=(0.0, math.radians(96.0), math.radians(-8.0)),
        mat_idx=1,
        sharp=True,
    )
    # Lower mandible
    rap.add_cone(
        bm,
        radius1=0.048,
        radius2=0.008,
        depth=0.28,
        segments=6,
        center=(0.20, -0.07, 1.02),
        rot_euler=(0.0, math.radians(86.0), math.radians(-8.0)),
        mat_idx=1,
        sharp=True,
    )

    # 8. Glowing Tarot eye (mat_idx=2) on the camera-facing side of the head
    rap.add_uv_sphere(
        bm,
        radius=0.044,
        center=(0.06, -0.18, 1.10),
        scale=(1.0, 0.6, 1.0),
        u_segments=10,
        v_rings=8,
        mat_idx=2,
    )

    return rap.finalize_bmesh_object("BlackCrow", bm, max_z=1.26)


def render_black_crow() -> None:
    os.makedirs(rap.OUTPUT_DIR, exist_ok=True)

    rap.clear_scene()
    scene = bpy.context.scene
    view_layer = bpy.context.view_layer

    piece_col = bpy.data.collections.new("PieceCollection")
    scene.collection.children.link(piece_col)

    shadow_obj = rap.build_contact_shadow_disc()
    shadow_obj.scale = (1.06 * 1.04, 0.92 * 1.04, 1.0)
    scene.collection.objects.link(shadow_obj)

    rap.setup_camera_and_lights(scene)
    rap.configure_render(scene, view_layer, piece_col)

    # Materials
    mat_white = rap.create_cel_material("Mat_White", rap.PALETTE_WHITE)
    mat_black = rap.create_cel_material("Mat_Black", rap.PALETTE_BLACK)
    mat_accent_w = rap.create_cel_material("Mat_CrowAccentWhite", rap.PALETTE_SUPER_WHITE_ACCENT)
    mat_accent_b = rap.create_cel_material("Mat_CrowAccentBlack", rap.PALETTE_SUPER_BLACK_ACCENT)
    mat_eye_w = rap.create_flat_emission_material("Mat_CrowEyeWhite", "#100E12")
    mat_eye_b = rap.create_flat_emission_material("Mat_CrowEyeBlack", "#38D9FF")

    obj = build_black_crow()
    piece_col.objects.link(obj)

    variants = [
        ("black_crow_white.png", [mat_white, mat_accent_w, mat_eye_w], rap.PALETTE_WHITE["outline"]),
        ("black_crow_black.png", [mat_black, mat_accent_b, mat_eye_b], rap.PALETTE_BLACK["outline"]),
    ]

    for idx, (filename, mats, outline_hex) in enumerate(variants, start=1):
        while len(obj.data.materials) < len(mats):
            obj.data.materials.append(None)
        for slot_idx, m in enumerate(mats):
            obj.data.materials[slot_idx] = m

        out_path = os.path.join(rap.OUTPUT_DIR, filename)
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)

        rap.enforce_hard_pixel_alpha(out_path, outline_hex)
        print(f"[Ag4] ({idx:02d}/02) Exported: {out_path}")

    print("[Ag4] Black Crow 3D-to-Pixel render complete.")


if __name__ == "__main__":
    render_black_crow()
