# E:\ChessToDie\tools\art_pipeline\generate_pbr_textures.py
# Generates 12 seamless tileable 1024x1024 PBR textures (albedo, normal, roughness)
# plus Gothic Crimson-Gold Velvet Rug (512x1024 RGBA albedo + normal) in assets/textures/pbr/.
import os
import numpy as np
from PIL import Image

OUT_DIR = r"E:\ChessToDie\assets\textures\pbr"
SIZE = 1024


def tileable_value_noise(h: int, w: int, grid_h: int, grid_w: int, seed: int) -> np.ndarray:
    """Generates a seamlessly tileable 2D smooth value noise field in [0, 1] of shape (h, w)."""
    rng = np.random.default_rng(seed)
    grid = rng.random((grid_h, grid_w), dtype=np.float32)

    cy = np.linspace(0.0, grid_h, h, endpoint=False, dtype=np.float32)
    cx = np.linspace(0.0, grid_w, w, endpoint=False, dtype=np.float32)

    y0 = np.floor(cy).astype(np.int32) % grid_h
    y1 = (y0 + 1) % grid_h
    fy = cy - np.floor(cy)
    v = fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0)

    x0 = np.floor(cx).astype(np.int32) % grid_w
    x1 = (x0 + 1) % grid_w
    fx = cx - np.floor(cx)
    u = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0)

    c00 = grid[y0[:, None], x0[None, :]]
    c10 = grid[y0[:, None], x1[None, :]]
    c01 = grid[y1[:, None], x0[None, :]]
    c11 = grid[y1[:, None], x1[None, :]]

    nx0 = c00 * (1.0 - u[None, :]) + c10 * u[None, :]
    nx1 = c01 * (1.0 - u[None, :]) + c11 * u[None, :]
    return nx0 * (1.0 - v[:, None]) + nx1 * v[:, None]


def tileable_fbm(size: int, octaves: tuple, seed_base: int) -> np.ndarray:
    acc = np.zeros((size, size), dtype=np.float32)
    amp = 0.5
    total_amp = 0.0
    for i, res in enumerate(octaves):
        acc += tileable_value_noise(size, size, res, res, seed_base + i * 37) * amp
        total_amp += amp
        amp *= 0.52
    return acc / max(total_amp, 1e-6)


def tileable_fbm_rect(h: int, w: int, octaves: tuple, seed_base: int) -> np.ndarray:
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 0.5
    total_amp = 0.0
    for i, (gh, gw) in enumerate(octaves):
        acc += tileable_value_noise(h, w, gh, gw, seed_base + i * 41) * amp
        total_amp += amp
        amp *= 0.52
    return acc / max(total_amp, 1e-6)


def height_to_normal(height: np.ndarray, strength: float = 6.0) -> Image.Image:
    """Computes OpenGL tangent-space normal map from heightmap in [0, 1]."""
    # Sobel-weighted periodic central differences for crisp AA micro-relief
    dx = (
        (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
        + (np.roll(np.roll(height, -1, axis=1), -1, axis=0) - np.roll(np.roll(height, 1, axis=1), -1, axis=0)) * 0.25
        + (np.roll(np.roll(height, -1, axis=1), 1, axis=0) - np.roll(np.roll(height, 1, axis=1), 1, axis=0)) * 0.25
    ) * strength
    dy = (
        (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
        + (np.roll(np.roll(height, -1, axis=0), -1, axis=1) - np.roll(np.roll(height, 1, axis=0), -1, axis=1)) * 0.25
        + (np.roll(np.roll(height, -1, axis=0), 1, axis=1) - np.roll(np.roll(height, 1, axis=0), 1, axis=1)) * 0.25
    ) * strength

    nx = -dx
    ny = -dy
    nz = np.ones_like(height, dtype=np.float32)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len

    r = np.clip((nx * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    g = np.clip((ny * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    b = np.clip((nz * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(np.stack([r, g, b], axis=-1), mode="RGB")


def save_pbr_set(prefix: str, albedo_rgb: np.ndarray, height: np.ndarray, roughness: np.ndarray, normal_strength: float) -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    albedo_img = Image.fromarray(np.clip(albedo_rgb, 0, 255).astype(np.uint8), mode="RGB")
    normal_img = height_to_normal(height, strength=normal_strength)
    rough_img = Image.fromarray(np.clip(roughness * 255.0, 0, 255).astype(np.uint8), mode="L")

    p_alb = os.path.join(OUT_DIR, f"{prefix}_albedo.png")
    p_nrm = os.path.join(OUT_DIR, f"{prefix}_normal.png")
    p_rgh = os.path.join(OUT_DIR, f"{prefix}_roughness.png")
    albedo_img.save(p_alb, "PNG")
    normal_img.save(p_nrm, "PNG")
    rough_img.save(p_rgh, "PNG")
    print(f"[OK] Saved {SIZE}x{SIZE} PBR set: {prefix}_{{albedo,normal,roughness}}.png")


def generate_wood_planks() -> None:
    """1024p Dark aged oak floorboards with deep bevel seams, anisotropic grain, worn varnish, and iron rivets."""
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    num_planks = 8
    plank_h = SIZE / num_planks
    plank_idx = np.floor(yy / plank_h).astype(np.int32)
    local_y = (yy % plank_h) / plank_h

    rng = np.random.default_rng(11)
    plank_tone = rng.uniform(0.80, 1.18, size=num_planks).astype(np.float32)
    plank_shift = rng.integers(0, SIZE, size=num_planks)

    base_n = tileable_fbm(SIZE, (4, 8, 16, 32, 64), 1001)
    fine_n = tileable_fbm(SIZE, (32, 64, 128, 256), 1055)
    wear_n = tileable_fbm(SIZE, (4, 8, 16), 1099)

    # Anisotropic horizontal wood grain + wood knot rings
    grain_wave = np.sin(yy * 0.28 + base_n * 18.0 + plank_idx * 4.1) * 0.5 + 0.5
    fine_fibers = np.sin(yy * 1.15 + fine_n * 8.0) * 0.5 + 0.5
    grain = grain_wave * 0.55 + fine_n * 0.25 + fine_fibers * 0.20

    # Deep chamfered horizontal seam groove between planks
    seam_h = np.minimum(local_y, 1.0 - local_y)
    groove_h = np.clip((seam_h - 0.012) / 0.048, 0.0, 1.0)

    # Vertical butt-joint seam + iron nail heads
    groove_v = np.ones((SIZE, SIZE), dtype=np.float32)
    nails = np.zeros((SIZE, SIZE), dtype=np.float32)
    for p in range(num_planks):
        mask = (plank_idx == p)
        jx = float(plank_shift[p])
        dx = np.abs(((xx - jx + SIZE * 0.5) % SIZE) - SIZE * 0.5)
        gv = np.clip((dx - 2.0) / 5.5, 0.0, 1.0)
        groove_v = np.where(mask, gv, groove_v)

        y_center = (p + 0.5) * plank_h
        for ny_off in (-plank_h * 0.28, plank_h * 0.28):
            for nx_off in (-22.0, 22.0):
                nx_pos = (jx + nx_off) % SIZE
                ny_pos = (y_center + ny_off) % SIZE
                ddx = np.abs(((xx - nx_pos + SIZE * 0.5) % SIZE) - SIZE * 0.5)
                ddy = np.abs(((yy - ny_pos + SIZE * 0.5) % SIZE) - SIZE * 0.5)
                dist = np.sqrt(ddx * ddx + ddy * ddy)
                nails = np.maximum(nails, np.clip(1.0 - dist / 7.5, 0.0, 1.0))

    groove = np.minimum(groove_h, groove_v)
    tone_map = plank_tone[plank_idx]

    height = groove * (0.46 + grain * 0.48) - nails * 0.28
    height = np.clip(height, 0.0, 1.0)

    # Rich candlelit dark oak albedo with deep shadowed grooves
    ao = 0.20 + 0.80 * (groove ** 0.75)
    r = (68.0 + grain * 42.0) * tone_map * ao
    g = (44.0 + grain * 26.0) * tone_map * ao
    b = (26.0 + grain * 16.0) * tone_map * ao

    # Dark wrought-iron nails
    r = r * (1.0 - nails * 0.72) + 28.0 * nails * 0.72
    g = g * (1.0 - nails * 0.72) + 26.0 * nails * 0.72
    b = b * (1.0 - nails * 0.72) + 25.0 * nails * 0.72
    albedo = np.stack([r, g, b], axis=-1)

    # High-contrast roughness: glossy worn lacquer patches (0.36-0.55), matte grain/seams (0.94), semi-gloss iron nails
    roughness = 0.42 + (1.0 - grain) * 0.24 + (1.0 - wear_n) * 0.16 + (1.0 - groove) * 0.36 - nails * 0.22
    roughness = np.clip(roughness, 0.28, 0.98)
    save_pbr_set("wood_planks", albedo, height, roughness, normal_strength=9.5)


def generate_tavern_plaster() -> None:
    """1024p Aged warm tavern plaster with trowel arcs, deeper hairline cracks, and candle-smoke patina."""
    n_macro = tileable_fbm(SIZE, (4, 8, 16), 2001)
    n_mid = tileable_fbm(SIZE, (8, 16, 32, 64), 2033)
    n_micro = tileable_fbm(SIZE, (64, 128, 256), 2099)

    crack_src = tileable_fbm(SIZE, (4, 8, 16, 32, 64), 2141)
    cracks = np.clip(1.0 - np.abs(crack_src - 0.5) * 48.0, 0.0, 1.0)
    fine_crack_src = tileable_fbm(SIZE, (16, 32, 64), 2188)
    fine_cracks = np.clip(1.0 - np.abs(fine_crack_src - 0.5) * 65.0, 0.0, 1.0) * 0.55
    all_cracks = np.maximum(cracks, fine_cracks)

    height = np.clip(0.50 * n_mid + 0.34 * n_micro + 0.16 * n_macro - all_cracks * 0.50, 0.0, 1.0)

    stain = 0.72 + 0.32 * n_macro
    r = (96.0 + n_mid * 34.0 + n_micro * 16.0) * stain * (1.0 - all_cracks * 0.56)
    g = (76.0 + n_mid * 27.0 + n_micro * 13.0) * stain * (1.0 - all_cracks * 0.56)
    b = (58.0 + n_mid * 19.0 + n_micro * 11.0) * stain * (1.0 - all_cracks * 0.56)
    albedo = np.stack([r, g, b], axis=-1)

    # Damp/polished plaster pockets vs dry chalky cracks
    roughness = np.clip(0.68 + (1.0 - n_mid) * 0.20 + (1.0 - n_macro) * 0.10 + all_cracks * 0.18, 0.54, 0.99)
    save_pbr_set("tavern_plaster", albedo, height, roughness, normal_strength=7.8)


def generate_gothic_stone() -> None:
    """1024p Staggered hand-hewn Gothic ashlar stone blocks with deep mortar, chisel marks, and damp sheen."""
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    rows = 8
    cols = 4
    row_h = SIZE / rows
    col_w = SIZE / cols

    row_idx = np.floor(yy / row_h).astype(np.int32)
    xx_stagger = (xx + (row_idx % 2) * (col_w * 0.5)) % SIZE
    col_idx = np.floor(xx_stagger / col_w).astype(np.int32)

    ly = (yy % row_h) / row_h
    lx = (xx_stagger % col_w) / col_w

    warp = (tileable_fbm(SIZE, (8, 16, 32, 64), 3011) - 0.5) * 0.065
    edge_y = np.minimum(ly, 1.0 - ly) + warp
    edge_x = np.minimum(lx, 1.0 - lx) * (col_w / row_h) + warp
    mortar_mask = np.clip((np.minimum(edge_y, edge_x) - 0.015) / 0.075, 0.0, 1.0)

    rng = np.random.default_rng(305)
    block_tones = rng.uniform(0.76, 1.22, size=(rows, cols)).astype(np.float32)
    btone = block_tones[row_idx, col_idx]

    stone_macro = tileable_fbm(SIZE, (8, 16, 32, 64), 3099)
    stone_micro = tileable_fbm(SIZE, (64, 128, 256), 3121)
    stone_detail = stone_macro * 0.65 + stone_micro * 0.35

    moss_n = tileable_fbm(SIZE, (4, 8, 16, 32), 3155)
    moss = np.clip((1.0 - mortar_mask) * 1.45 * np.clip(moss_n - 0.44, 0.0, 1.0) * 2.3, 0.0, 0.70)
    damp_n = tileable_fbm(SIZE, (4, 8, 16), 3201)

    height = np.clip(mortar_mask * (0.44 + stone_detail * 0.54) + (1.0 - mortar_mask) * 0.08, 0.0, 1.0)

    base_val = (54.0 + stone_detail * 44.0) * btone
    ao = 0.28 + 0.72 * mortar_mask
    r = base_val * ao * 0.94
    g = base_val * ao * 0.97
    b = base_val * ao * 1.10

    # Damp moss in deep mortar
    r = r * (1.0 - moss) + 30.0 * moss
    g = g * (1.0 - moss) + 52.0 * moss
    b = b * (1.0 - moss) + 28.0 * moss
    albedo = np.stack([r, g, b], axis=-1)

    # Contrasty wet/damp patches on Gothic stone (0.38..0.98) so torchlight glints on stone faces
    damp_gloss = np.clip((damp_n - 0.48) * 1.6, 0.0, 0.34) * mortar_mask
    roughness = np.clip(0.74 + (1.0 - stone_detail) * 0.18 + (1.0 - mortar_mask) * 0.22 - damp_gloss, 0.36, 0.99)
    save_pbr_set("gothic_stone", albedo, height, roughness, normal_strength=10.5)


def generate_dark_oak() -> None:
    """1024p Deep charred dark oak timber with crisp vertical grain for beams, pillars, and trim."""
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    n_coarse = tileable_fbm(SIZE, (4, 8, 16, 32), 4001)
    n_fine = tileable_fbm(SIZE, (32, 64, 128, 256), 4055)

    rings = np.sin(xx * 0.24 + n_coarse * 18.0) * 0.5 + 0.5
    fibers = np.sin(xx * 0.95 + n_fine * 6.0) * 0.5 + 0.5
    grain = rings * 0.54 + n_fine * 0.28 + fibers * 0.18
    height = np.clip(0.24 + grain * 0.72, 0.0, 1.0)

    r = 36.0 + grain * 32.0
    g = 22.0 + grain * 20.0
    b = 14.0 + grain * 12.0
    albedo = np.stack([r, g, b], axis=-1)

    roughness = np.clip(0.48 + (1.0 - grain) * 0.34, 0.36, 0.94)
    save_pbr_set("dark_oak", albedo, height, roughness, normal_strength=8.2)


def generate_tavern_rug() -> None:
    """
    Generates 512x1024 RGBA Gothic Crimson-Gold Velvet Runner Rug:
      - assets/textures/pbr/tavern_rug_albedo.png (RGBA with fringed tassel ends)
      - assets/textures/pbr/tavern_rug_normal.png (RGB woven velvet + raised gold embroidery)
    """
    os.makedirs(OUT_DIR, exist_ok=True)
    W, H = 512, 1024
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = xx / float(W)   # 0..1 across width
    v = yy / float(H)   # 0..1 along length

    # Symmetric distance from edges
    du = np.minimum(u, 1.0 - u)
    dv = np.minimum(v, 1.0 - v)

    # Woven velvet micro-texture
    weave_x = np.sin(xx * 1.8) * 0.5 + 0.5
    weave_y = np.sin(yy * 1.8) * 0.5 + 0.5
    fabric_n = tileable_fbm_rect(H, W, ((8, 4), (16, 8), (32, 16), (64, 32)), 5011)
    micro_n = tileable_fbm_rect(H, W, ((64, 32), (128, 64)), 5077)
    velvet = 0.78 + 0.16 * fabric_n + 0.06 * (weave_x * weave_y)

    # Main rug body (v in [0.055 .. 0.945], u in [0.025 .. 0.975])
    body_mask = (dv >= 0.055) & (du >= 0.025)

    # Tassel fringe at both ends (v < 0.055 or v > 0.945)
    fringe_zone = (dv < 0.055) & (du >= 0.04)
    tassel_strand = (np.sin(xx * 0.78) > -0.15) & (dv > (0.008 + 0.012 * micro_n))
    fringe_mask = fringe_zone & tassel_strand

    # Alpha mask (RGBA)
    alpha = np.where(body_mask | fringe_mask, 255.0, 0.0)

    # Deep wine-crimson velvet base
    r = np.full((H, W), 108.0, dtype=np.float32) * velvet
    g = np.full((H, W), 18.0, dtype=np.float32) * velvet
    b = np.full((H, W), 24.0, dtype=np.float32) * velvet
    height = 0.38 + fabric_n * 0.14 + (weave_x * weave_y) * 0.08

    # Inner dark-burgundy border field
    in_border_band = (
        body_mask
        & ((du < 0.165) | (dv < 0.120))
        & ((du >= 0.048) & (dv >= 0.068))
    )
    r = np.where(in_border_band, r * 0.62, r)
    g = np.where(in_border_band, g * 0.62, g)
    b = np.where(in_border_band, b * 0.65, b)

    # Ornate Antique Bronze-Gold geometric trim lines
    def band_line(dist: np.ndarray, pos: float, half_w: float) -> np.ndarray:
        return np.abs(dist - pos) < half_w

    outer_gold = body_mask & (
        ((band_line(du, 0.052, 0.011) | band_line(du, 0.158, 0.010)) & (dv >= 0.064))
        | ((band_line(dv, 0.072, 0.007) | band_line(dv, 0.122, 0.006)) & (du >= 0.046))
    )
    inner_gold = body_mask & (
        (band_line(du, 0.195, 0.005) & (dv >= 0.142))
        | (band_line(dv, 0.145, 0.0035) & (du >= 0.190))
    )

    # Classical Gothic repeating diamond lattice inside the border band
    # Side borders
    side_band = body_mask & (du >= 0.072) & (du <= 0.138) & (dv >= 0.125)
    su = ((du - 0.105) / 0.033)
    sv = ((v * 24.0) % 1.0) * 2.0 - 1.0
    side_diamonds = side_band & (np.abs(np.abs(su) + np.abs(sv) - 0.72) < 0.18)

    # Top/Bottom end borders
    end_band = body_mask & (dv >= 0.080) & (dv <= 0.114) & (du >= 0.070)
    eu = ((u * 12.0) % 1.0) * 2.0 - 1.0
    ev = ((dv - 0.097) / 0.017)
    end_diamonds = end_band & (np.abs(np.abs(eu) + np.abs(ev) - 0.72) < 0.20)

    # Central Gothic Medallions (3 ornate diamond rosettes along the center axis)
    medallion = np.zeros((H, W), dtype=bool)
    medallion_fill = np.zeros((H, W), dtype=bool)
    for cy_v in (0.27, 0.50, 0.73):
        dx_m = (u - 0.5) / 0.24
        dy_m = (v - cy_v) / 0.095
        d_manh = np.abs(dx_m) + np.abs(dy_m)
        d_eucl = np.sqrt(dx_m * dx_m + dy_m * dy_m)
        medallion |= (np.abs(d_manh - 1.0) < 0.085) | (np.abs(d_manh - 0.62) < 0.065) | (np.abs(d_eucl - 0.24) < 0.05)
        medallion_fill |= (d_manh < 0.94) & (d_manh > 0.66)

    # Subtle central spine runner ornament connecting medallions
    spine_gold = body_mask & (np.abs(u - 0.5) < 0.008) & (dv >= 0.155)
    gold_pattern = outer_gold | inner_gold | side_diamonds | end_diamonds | medallion | spine_gold

    # Deeper velvet tone inside medallion ring
    r = np.where(medallion_fill, r * 0.66, r)
    g = np.where(medallion_fill, g * 0.58, g)
    b = np.where(medallion_fill, b * 0.62, b)

    # Apply antique gold thread color + raised embroidery height
    gold_shimmer = 0.84 + 0.22 * micro_n + 0.08 * weave_x
    r = np.where(gold_pattern, 204.0 * gold_shimmer, r)
    g = np.where(gold_pattern, 158.0 * gold_shimmer, g)
    b = np.where(gold_pattern, 68.0 * gold_shimmer, b)
    height = np.where(gold_pattern, height + 0.28, height)

    # Golden-ochre tassels on both ends
    tassel_shade = 0.72 + 0.28 * (np.sin(xx * 0.78) * 0.5 + 0.5)
    r = np.where(fringe_mask, 184.0 * tassel_shade, r)
    g = np.where(fringe_mask, 142.0 * tassel_shade, g)
    b = np.where(fringe_mask, 66.0 * tassel_shade, b)
    height = np.where(fringe_mask, 0.22 + 0.20 * tassel_shade, height)

    # Subtle aged dirt/wear patina near center walking path
    center_wear = np.exp(-((u - 0.5) / 0.22) ** 2) * 0.12 * (1.0 - fabric_n)
    r = r * (1.0 - center_wear)
    g = g * (1.0 - center_wear)
    b = b * (1.0 - center_wear)

    rgba = np.stack([
        np.clip(r, 0, 255),
        np.clip(g, 0, 255),
        np.clip(b, 0, 255),
        np.clip(alpha, 0, 255),
    ], axis=-1).astype(np.uint8)

    albedo_img = Image.fromarray(rgba, mode="RGBA")
    normal_img = height_to_normal(np.clip(height, 0.0, 1.0), strength=6.5)

    p_alb = os.path.join(OUT_DIR, "tavern_rug_albedo.png")
    p_nrm = os.path.join(OUT_DIR, "tavern_rug_normal.png")
    albedo_img.save(p_alb, "PNG")
    normal_img.save(p_nrm, "PNG")
    print(f"[OK] Saved {W}x{H} Gothic Velvet Rug: tavern_rug_albedo.png & tavern_rug_normal.png")


if __name__ == "__main__":
    generate_wood_planks()
    generate_tavern_plaster()
    generate_gothic_stone()
    generate_dark_oak()
    generate_tavern_rug()
    print("[DONE] All 12 1024p PBR textures + Gothic Velvet Rug generated successfully.")
