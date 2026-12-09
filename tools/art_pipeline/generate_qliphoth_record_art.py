# E:\ChessToDie\tools\art_pipeline\generate_qliphoth_record_art.py
# Generates 100% original Qliphoth Record Card (592x824 RGBA) and 10 aligned glowing Sigil overlays (seal_01..10.png).
import math
import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_CARD_PATH = r"E:\ChessToDie\assets\sprites\cards\qliphoth_record_card.png"
OUT_SEALS_DIR = r"E:\ChessToDie\assets\sprites\cards\qliphoth_seals"

W, H = 592, 824

# Exact 10 Qliphoth Boss sphere coordinates (cx, cy, radius) from bottom (#1 Naamah) to crown (#10 Satan & Moloch)
# Shared 1-1 between base card and seal_01..10.png
SPHERES = [
    (296, 728, 35),  # 1 Naamah (Crimson Rose)
    (296, 608, 34),  # 2 Lilith (Lunar Violet)
    (150, 526, 33),  # 3 Adramalech (Venom Green)
    (442, 526, 33),  # 4 Baal (Storm Cyan)
    (296, 444, 35),  # 5 Belphegor (Desert Gold)
    (150, 360, 33),  # 6 Asmodeus (Magma Red)
    (442, 360, 33),  # 7 Astaroth (Emerald)
    (158, 224, 33),  # 8 Lucifuge Rofocale (Glacial Ice Blue)
    (434, 224, 33),  # 9 Beelzebub (Moss Gold)
    (296, 132, 37),  # 10 Satan & Moloch (Blood Platinum)
]
DAATH_SPHERE = (296, 282, 24)

# Connections (0-based indices into SPHERES, or -1 for Da'ath)
BONE_EDGES = [
    (0, 1), (0, 2), (0, 3),
    (1, 2), (1, 3), (1, 4),
    (2, 3), (2, 4), (2, 5),
    (3, 4), (3, 6),
    (4, 5), (4, 6), (4, 7), (4, 8), (4, -1),
    (5, 6), (5, 7),
    (6, 8),
    (7, 8), (7, 9), (7, -1),
    (8, 9), (8, -1),
    (9, -1),
]

BOSS_COLORS = [
    ((225, 29, 72),   (255, 190, 205)),  # 1 Naamah - Crimson Rose
    ((168, 85, 247),  (242, 218, 255)),  # 2 Lilith - Lunar Violet
    ((34, 197, 94),   (200, 255, 220)),  # 3 Adramalech - Venom Green
    ((56, 189, 248),  (210, 245, 255)),  # 4 Baal - Storm Cyan
    ((245, 158, 11),  (255, 242, 195)),  # 5 Belphegor - Desert Gold
    ((239, 68, 68),   (255, 210, 195)),  # 6 Asmodeus - Magma Red
    ((16, 185, 129),  (195, 255, 232)),  # 7 Astaroth - Emerald Jade
    ((96, 165, 250),  (225, 240, 255)),  # 8 Lucifuge - Glacial Blue
    ((163, 230, 53),  (244, 255, 200)),  # 9 Beelzebub - Moss Gold
    ((220, 38, 38),   (255, 248, 240)),  # 10 Satan & Moloch - Blood Platinum
]


def _fbm_noise(h: int, w: int, seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 0.5
    for scale in (4, 8, 16, 32, 64, 128):
        gh = max(2, h // scale)
        gw = max(2, w // scale)
        grid = rng.random((gh, gw), dtype=np.float32)
        im = Image.fromarray((grid * 255).astype(np.uint8), mode="L").resize((w, h), Image.BICUBIC)
        acc += (np.asarray(im, dtype=np.float32) / 255.0) * amp
        amp *= 0.52
    acc -= acc.min()
    if acc.max() > 1e-6:
        acc /= acc.max()
    return acc


def create_parchment_base() -> Image.Image:
    n1 = _fbm_noise(H, W, seed=101)
    n2 = _fbm_noise(H, W, seed=202)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx / W - 0.5) * 2.0
    ny = (yy / H - 0.5) * 2.0
    radial = np.sqrt(nx * nx * 0.92 + ny * ny * 1.05)
    vignette = np.clip(1.0 - np.power(np.clip(radial - 0.42, 0.0, 1.5), 1.65) * 0.85, 0.25, 1.0)

    # Subtle paper fiber streaks
    rng = np.random.default_rng(303)
    fibers = rng.normal(0.0, 0.025, (H, W)).astype(np.float32)

    # Aged parchment RGB
    r = (212.0 + (n1 - 0.5) * 44.0 - (n2 > 0.68) * 18.0 + fibers * 120.0) * vignette
    g = (191.0 + (n1 - 0.5) * 40.0 - (n2 > 0.68) * 22.0 + fibers * 110.0) * vignette
    b = (150.0 + (n1 - 0.5) * 34.0 - (n2 > 0.68) * 24.0 + fibers * 90.0) * vignette

    # Burned edge darkening
    edge_dist = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
    burn = np.clip(edge_dist / 34.0, 0.32, 1.0)
    r = np.clip(r * burn, 0, 255).astype(np.uint8)
    g = np.clip(g * burn, 0, 255).astype(np.uint8)
    b = np.clip(b * burn, 0, 255).astype(np.uint8)
    a = np.full((H, W), 255, dtype=np.uint8)
    return Image.fromarray(np.stack([r, g, b, a], axis=-1), mode="RGBA")


def draw_thorny_border(draw: ImageDraw.ImageDraw, rng: random.Random) -> None:
    m = 26
    # Outer dark ink frame (double sketchy lines)
    for off in (0, 2, 5):
        col = (24, 18, 16, 235 if off == 0 else 155)
        draw.rectangle([m + off, m + off, W - m - off, H - m - off], outline=col, width=2 if off == 0 else 1)

    # Corner cross extensions (vintage etching registration lines)
    for cx, cy in ((m, m), (W - m, m), (m, H - m), (W - m, H - m)):
        draw.line([(cx - 18, cy), (cx + 18, cy)], fill=(25, 20, 18, 175), width=2)
        draw.line([(cx, cy - 18), (cx, cy + 18)], fill=(25, 20, 18, 175), width=2)

    # Barbed thorns along all 4 edges
    for x in range(m + 8, W - m - 8, 11):
        for y_edge, dy in ((m, -1), (H - m, 1)):
            tip_x = x + rng.randint(-4, 4)
            tip_y = y_edge + dy * rng.randint(5, 11)
            draw.line([(x, y_edge), (tip_x, tip_y)], fill=(22, 16, 15, 210), width=1)
    for y in range(m + 8, H - m - 8, 11):
        for x_edge, dx in ((m, -1), (W - m, 1)):
            tip_x = x_edge + dx * rng.randint(5, 11)
            tip_y = y + rng.randint(-4, 4)
            draw.line([(x_edge, y), (tip_x, tip_y)], fill=(22, 16, 15, 210), width=1)


def draw_raven_skull(img: Image.Image, mirror: bool = False) -> None:
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # Dark corner spandrel triangle with spiky white energy streaks
    spandrel = [(28, 28), (235, 28), (28, 245)]
    d.polygon(spandrel, fill=(18, 15, 16, 245))

    # White jagged ink streaks behind skull
    origin = (102, 108)
    for ang_deg in range(-55, 160, 13):
        ang = math.radians(ang_deg)
        r1 = 22
        r2 = 72 + (ang_deg % 3) * 14
        x1 = origin[0] + math.cos(ang) * r1
        y1 = origin[1] + math.sin(ang) * r1
        x2 = origin[0] + math.cos(ang) * r2
        y2 = origin[1] + math.sin(ang) * r2
        if x2 > 30 and y2 > 30 and (x2 + y2) < 260:
            d.line([(x1, y1), (x2, y2)], fill=(238, 228, 206, 200), width=2)

    # Raven skull silhouette (cranium + elongated beak pointing down-left)
    cranium = [
        (108, 48), (132, 54), (144, 72), (140, 96),
        (124, 118), (104, 138), (82, 168), (58, 204),
        (48, 212), (52, 192), (62, 154), (72, 118),
        (74, 86), (86, 60),
    ]
    d.polygon(cranium, fill=(214, 198, 168, 255), outline=(20, 15, 14, 255))
    d.line(cranium + [cranium[0]], fill=(22, 16, 15, 255), width=3)

    # Cranium shading & brow ridge
    d.ellipse([86, 62, 130, 102], fill=(226, 212, 184, 210), outline=(45, 35, 28, 170), width=1)
    # Eye socket
    d.polygon([(80, 96), (98, 92), (102, 114), (82, 120)], fill=(28, 22, 20, 245))
    # Nostril slit
    d.polygon([(68, 134), (78, 130), (74, 148), (64, 150)], fill=(30, 24, 22, 240))
    # Beak ridge line & hatching
    d.line([(96, 122), (52, 208)], fill=(45, 34, 26, 210), width=2)
    for t in np.linspace(0.15, 0.85, 8):
        bx = 96 + (52 - 96) * t
        by = 122 + (208 - 122) * t
        d.line([(bx - 6, by - 4), (bx + 8, by + 3)], fill=(65, 52, 40, 140), width=1)

    if mirror:
        layer = layer.transpose(Image.FLIP_LEFT_RIGHT)
    img.alpha_composite(layer)


def draw_bone(draw: ImageDraw.ImageDraw, p1: tuple, p2: tuple) -> None:
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 1.0:
        return
    ux, uy = dx / dist, dy / dist
    nx, ny = -uy, ux

    # Shorten ends slightly so bones meet sphere rim
    s1 = 22.0
    s2 = max(s1 + 4.0, dist - 22.0)
    ax, ay = x1 + ux * s1, y1 + uy * s1
    bx, by = x1 + ux * s2, y1 + uy * s2

    # Dark outline shaft
    draw.line([(ax, ay), (bx, by)], fill=(26, 20, 18, 240), width=11)
    # Bone cream core
    draw.line([(ax, ay), (bx, by)], fill=(224, 210, 182, 245), width=7)
    # Highlight ridge
    draw.line([(ax + nx * 1.2, ay + ny * 1.2), (bx + nx * 1.2, by + ny * 1.2)], fill=(246, 238, 218, 220), width=2)

    # Joint epiphyses (two small knobs at each end)
    for ex, ey in ((ax, ay), (bx, by)):
        for side in (-1, 1):
            kx = ex + nx * side * 4.5
            ky = ey + ny * side * 4.5
            draw.ellipse([kx - 5, ky - 5, kx + 5, ky + 5], fill=(220, 204, 175, 250), outline=(28, 22, 18, 235), width=2)


def draw_twin_serpents(img: Image.Image) -> None:
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # Left serpent winding from near bottom (#1) up to crown (#10)
    ctrl_y = np.linspace(705, 140, 220)
    pts = []
    for t, y in zip(np.linspace(0.0, 1.0, 220), ctrl_y):
        # Sinuous S-curves weaving between center and left pillar
        x = 226.0 - 44.0 * math.sin(t * math.pi * 5.2 + 0.4) - 18.0 * math.sin(t * math.pi * 2.0)
        if t > 0.85:
            # Curve head toward crown sphere #10
            blend = (t - 0.85) / 0.15
            x = x * (1.0 - blend) + 252.0 * blend
        pts.append((x, y))

    # Draw body with tapering width
    for i in range(len(pts) - 1):
        t = i / float(len(pts))
        w = int(6 + 14 * math.sin(min(1.0, t * 1.15) * math.pi * 0.88))
        d.line([pts[i], pts[i + 1]], fill=(16, 14, 15, 250), width=w + 3)
        d.line([pts[i], pts[i + 1]], fill=(28, 25, 28, 255), width=w)
        # Subtle scale ridge highlight
        if i % 4 == 0:
            x0, y0 = pts[i]
            d.ellipse([x0 - 2, y0 - 2, x0 + 2, y0 + 2], fill=(95, 86, 76, 140))

    # Serpent head at top facing #10
    hx, hy = pts[-1]
    head_poly = [(hx - 10, hy + 6), (hx + 2, hy - 8), (hx + 18, hy - 2), (hx + 6, hy + 10)]
    d.polygon(head_poly, fill=(20, 17, 19, 255), outline=(140, 125, 105, 180))
    d.ellipse([hx + 4, hy - 3, hx + 8, hy + 1], fill=(220, 190, 120, 240))
    # Forked tongue
    d.line([(hx + 18, hy - 2), (hx + 28, hy - 4)], fill=(35, 22, 22, 230), width=2)
    d.line([(hx + 28, hy - 4), (hx + 34, hy - 8)], fill=(35, 22, 22, 230), width=1)
    d.line([(hx + 28, hy - 4), (hx + 34, hy + 1)], fill=(35, 22, 22, 230), width=1)

    img.alpha_composite(layer)
    # Mirror for right twin serpent
    img.alpha_composite(layer.transpose(Image.FLIP_LEFT_RIGHT))


def draw_side_emblems(draw: ImageDraw.ImageDraw) -> None:
    ink = (26, 20, 18, 235)
    soft_ink = (54, 42, 34, 185)
    bone = (212, 196, 166, 235)

    # --- LEFT: Occult Star + Dagger with Coiled Serpent ---
    # Small starburst at (78, 290)
    sx, sy = 78, 290
    for a in range(0, 360, 30):
        rad = math.radians(a)
        l = 22 if a % 60 == 0 else 12
        draw.line([(sx, sy), (sx + math.cos(rad) * l, sy + math.sin(rad) * l)], fill=ink, width=1)
    draw.ellipse([sx - 4, sy - 4, sx + 4, sy + 4], fill=ink)

    # Dagger vertical at x = 80, y = 340..535
    dx = 80
    # Pommel & grip
    draw.ellipse([dx - 7, 336, dx + 7, 350], fill=bone, outline=ink, width=2)
    draw.rectangle([dx - 4, 350, dx + 4, 388], fill=(95, 76, 56, 240), outline=ink, width=2)
    # Crossguard
    draw.polygon([(dx - 24, 390), (dx + 24, 390), (dx + 18, 398), (dx - 18, 398)], fill=bone, outline=ink)
    # Blade
    draw.polygon([(dx - 9, 398), (dx + 9, 398), (dx, 535)], fill=(196, 182, 156, 245), outline=ink)
    draw.line([(dx, 398), (dx, 530)], fill=soft_ink, width=2)

    # Coiled serpent around dagger
    s_pts = []
    for i in range(60):
        t = i / 59.0
        yy = 412 + t * 130
        xx = dx + math.sin(t * math.pi * 4.2) * (20 - t * 6)
        s_pts.append((xx, yy))
    for i in range(len(s_pts) - 1):
        draw.line([s_pts[i], s_pts[i + 1]], fill=ink, width=8)
        draw.line([s_pts[i], s_pts[i + 1]], fill=(145, 130, 108, 230), width=4)

    # --- RIGHT: Inverted Pentagram + Weeping Eye + Serpent Chalice ---
    px, py, pr = 512, 294, 24
    star_pts = []
    for k in range(5):
        ang = math.radians(90 + k * 144)
        star_pts.append((px + math.cos(ang) * pr, py + math.sin(ang) * pr))
    draw.polygon(star_pts, outline=ink)
    for k in range(5):
        draw.line([star_pts[k], star_pts[(k + 1) % 5]], fill=ink, width=2)

    # All-Seeing Weeping Eye at (512, 360)
    ex, ey = 512, 360
    draw.polygon([(ex - 26, ey), (ex, ey - 13), (ex + 26, ey), (ex, ey + 13)], fill=bone, outline=ink)
    draw.line([(ex - 26, ey), (ex, ey - 13), (ex + 26, ey), (ex, ey + 13), (ex - 26, ey)], fill=ink, width=2)
    draw.ellipse([ex - 8, ey - 8, ex + 8, ey + 8], fill=(64, 52, 42, 240), outline=ink, width=2)
    draw.ellipse([ex - 3, ey - 3, ex + 3, ey + 3], fill=ink)
    # Tears falling into chalice
    for ty in (382, 398, 414, 428):
        draw.ellipse([ex - 2, ty - 4, ex + 2, ty + 4], fill=ink)

    # Chalice at (512, 438..540)
    cx = 512
    # Cup bowl
    draw.polygon([(cx - 28, 438), (cx + 28, 438), (cx + 20, 474), (cx, 486), (cx - 20, 474)], fill=bone, outline=ink)
    draw.line([(cx - 28, 438), (cx + 28, 438), (cx + 20, 474), (cx, 486), (cx - 20, 474), (cx - 28, 438)], fill=ink, width=2)
    # Stem & base
    draw.rectangle([cx - 5, 486, cx + 5, 530], fill=bone, outline=ink, width=2)
    draw.polygon([(cx - 24, 540), (cx + 24, 540), (cx + 14, 530), (cx - 14, 530)], fill=bone, outline=ink)
    # Mini serpent coiling up chalice stem
    c_pts = []
    for i in range(45):
        t = i / 44.0
        yy = 538 - t * 88
        xx = cx + math.sin(t * math.pi * 3.8) * 16
        c_pts.append((xx, yy))
    for i in range(len(c_pts) - 1):
        draw.line([c_pts[i], c_pts[i + 1]], fill=ink, width=7)
        draw.line([c_pts[i], c_pts[i + 1]], fill=(140, 128, 108, 225), width=3)


def draw_bottom_seals_and_banner(draw: ImageDraw.ImageDraw, rng: random.Random) -> None:
    ink = (22, 17, 16, 240)
    bone = (218, 202, 172, 240)

    # Bottom-Left Circle Seal (Skull & Crossed Bones)
    lx, ly, lr = 114, 684, 56
    for a in range(0, 360, 5):
        rad = math.radians(a)
        r_out = lr + rng.randint(4, 14)
        draw.line([(lx + math.cos(rad) * lr, ly + math.sin(rad) * lr),
                   (lx + math.cos(rad) * r_out, ly + math.sin(rad) * r_out)], fill=(24, 18, 16, 170), width=1)
    draw.ellipse([lx - lr, ly - lr, lx + lr, ly + lr], fill=(198, 180, 146, 235), outline=ink, width=4)
    draw.ellipse([lx - lr + 6, ly - lr + 6, lx + lr - 6, ly + lr - 6], outline=ink, width=2)
    # Crossed bones inside
    draw.line([(lx - 28, ly - 24), (lx + 28, ly + 24)], fill=ink, width=7)
    draw.line([(lx - 28, ly - 24), (lx + 28, ly + 24)], fill=bone, width=3)
    draw.line([(lx + 28, ly - 24), (lx - 28, ly + 24)], fill=ink, width=7)
    draw.line([(lx + 28, ly - 24), (lx - 28, ly + 24)], fill=bone, width=3)
    # Mini skull at center-right
    draw.ellipse([lx + 4, ly - 10, lx + 30, ly + 16], fill=bone, outline=ink, width=2)
    draw.ellipse([lx + 10, ly - 2, lx + 15, ly + 3], fill=ink)
    draw.ellipse([lx + 19, ly - 2, lx + 24, ly + 3], fill=ink)
    # Pendant noose motif left-center
    draw.line([(lx - 12, ly - 38), (lx - 12, ly + 4)], fill=ink, width=2)
    draw.ellipse([lx - 19, ly + 4, lx - 5, ly + 22], outline=ink, width=2)

    # Bottom-Right Circle Seal (Octagonal Arcane Diagram)
    rx, ry, rr = 478, 684, 56
    for a in range(0, 360, 5):
        rad = math.radians(a)
        r_out = rr + rng.randint(4, 14)
        draw.line([(rx + math.cos(rad) * rr, ry + math.sin(rad) * rr),
                   (rx + math.cos(rad) * r_out, ry + math.sin(rad) * r_out)], fill=(24, 18, 16, 170), width=1)
    draw.ellipse([rx - rr, ry - rr, rx + rr, ry + rr], fill=(198, 180, 146, 235), outline=ink, width=4)
    draw.ellipse([rx - rr + 6, ry - rr + 6, rx + rr - 6, ry + rr - 6], outline=ink, width=1)
    # Geometric occult diagram lines
    draw.polygon([(rx, ry - 38), (rx + 36, ry + 18), (rx - 36, ry + 18)], outline=ink)
    draw.polygon([(rx, ry + 38), (rx + 36, ry - 18), (rx - 36, ry - 18)], outline=ink)
    draw.line([(rx, ry - 44), (rx, ry + 44)], fill=ink, width=2)
    draw.line([(rx - 44, ry), (rx + 44, ry)], fill=ink, width=2)
    draw.ellipse([rx - 9, ry - 26, rx + 9, ry - 16], fill=bone, outline=ink, width=2)
    draw.ellipse([rx - 2, ry - 23, rx + 2, ry - 19], fill=ink)

    # Bottom Latin Scroll Banner
    bx1, by1, bx2, by2 = 136, 774, 456, 798
    draw.rectangle([bx1, by1, bx2, by2], fill=(222, 208, 178, 245), outline=ink, width=2)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\georgiai.ttf", 13)
    except Exception:
        font = ImageFont.load_default()
    text = "EX TENEBRIS LUX ET MORS VITAM FACIT"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text(((bx1 + bx2 - tw) * 0.5, (by1 + by2 - th) * 0.5 - 1), text, fill=(28, 20, 18, 240), font=font)


def draw_boss_sigil_geometry(draw: ImageDraw.ImageDraw, boss_idx: int, cx: int, cy: int, r: int, color: tuple, width: int = 2) -> None:
    """Draws 10 distinct, crisp occult geometric sigils for Boss #1..#10."""
    s = r * 0.62

    def pt(ang_deg: float, rad: float) -> tuple:
        a = math.radians(ang_deg)
        return (cx + math.cos(a) * rad, cy + math.sin(a) * rad)

    if boss_idx == 0:
        # #1 Naamah — Inverted Crescent Crown + 8-point Abyssal Star
        for k in range(8):
            draw.line([pt(k * 45, s * 0.25), pt(k * 45, s)], fill=color, width=width)
        draw.ellipse([cx - s * 0.45, cy - s * 0.45, cx + s * 0.45, cy + s * 0.45], outline=color, width=width)
        draw.arc([cx - s * 0.75, cy - s * 0.9, cx + s * 0.75, cy + s * 0.2], 20, 160, fill=color, width=width + 1)

    elif boss_idx == 1:
        # #2 Lilith — Triple Lunar Crescent + Vertical Trident
        draw.line([(cx, cy - s), (cx, cy + s)], fill=color, width=width)
        draw.arc([cx - s * 0.75, cy - s * 0.5, cx + s * 0.75, cy + s * 0.5], 200, 340, fill=color, width=width)
        draw.arc([cx - s * 0.75, cy - s * 0.5, cx + s * 0.75, cy + s * 0.5], 20, 160, fill=color, width=width)
        draw.ellipse([cx - s * 0.34, cy - s * 0.34, cx + s * 0.34, cy + s * 0.34], outline=color, width=width)
        draw.line([(cx - s * 0.45, cy + s * 0.65), (cx + s * 0.45, cy + s * 0.65)], fill=color, width=width)

    elif boss_idx == 2:
        # #3 Adramalech — Peacock Plume Trident + Diamond Venom Core
        draw.line([(cx, cy - s), (cx, cy + s)], fill=color, width=width)
        draw.line([(cx - s * 0.7, cy - s * 0.55), (cx, cy + s * 0.2), (cx + s * 0.7, cy - s * 0.55)], fill=color, width=width)
        draw.polygon([(cx, cy - s * 0.65), (cx + s * 0.48, cy), (cx, cy + s * 0.65), (cx - s * 0.48, cy)], outline=color)
        draw.line([(cx, cy - s * 0.65), (cx + s * 0.48, cy), (cx, cy + s * 0.65), (cx - s * 0.48, cy), (cx, cy - s * 0.65)], fill=color, width=width)

    elif boss_idx == 3:
        # #4 Baal — Lightning Fork + Horned Crown
        draw.line([(cx - s * 0.35, cy - s * 0.9), (cx + s * 0.15, cy - s * 0.15), (cx - s * 0.2, cy + s * 0.1), (cx + s * 0.35, cy + s * 0.9)], fill=color, width=width + 1)
        draw.line([(cx - s * 0.8, cy - s * 0.25), (cx + s * 0.8, cy - s * 0.25)], fill=color, width=width)
        draw.arc([cx - s * 0.8, cy - s * 0.95, cx + s * 0.8, cy + s * 0.1], 15, 165, fill=color, width=width)

    elif boss_idx == 4:
        # #5 Belphegor — Hourglass of Sloth + Solar Cross
        draw.polygon([(cx - s * 0.65, cy - s * 0.75), (cx + s * 0.65, cy - s * 0.75), (cx - s * 0.65, cy + s * 0.75), (cx + s * 0.65, cy + s * 0.75)], outline=color)
        draw.line([(cx - s * 0.65, cy - s * 0.75), (cx + s * 0.65, cy - s * 0.75), (cx - s * 0.65, cy + s * 0.75), (cx + s * 0.65, cy + s * 0.75), (cx - s * 0.65, cy - s * 0.75)], fill=color, width=width)
        draw.line([(cx, cy - s), (cx, cy + s)], fill=color, width=width)
        draw.ellipse([cx - s * 0.26, cy - s * 0.26, cx + s * 0.26, cy + s * 0.26], outline=color, width=width)

    elif boss_idx == 5:
        # #6 Asmodeus — Three-Headed Spear + Inverted Flame Triangle
        pts = [pt(90, s), pt(210, s), pt(330, s)]
        draw.line(pts + [pts[0]], fill=color, width=width)
        draw.line([(cx, cy - s * 0.95), (cx, cy + s * 0.95)], fill=color, width=width)
        draw.line([(cx - s * 0.5, cy - s * 0.55), (cx, cy - s * 0.95), (cx + s * 0.5, cy - s * 0.55)], fill=color, width=width)
        draw.line([(cx - s * 0.55, cy + s * 0.1), (cx + s * 0.55, cy + s * 0.1)], fill=color, width=width)

    elif boss_idx == 6:
        # #7 Astaroth — Hexagram of Secrets + Central Eye
        t1 = [pt(-90, s), pt(30, s), pt(150, s)]
        t2 = [pt(90, s), pt(210, s), pt(330, s)]
        draw.line(t1 + [t1[0]], fill=color, width=width)
        draw.line(t2 + [t2[0]], fill=color, width=width)
        draw.ellipse([cx - s * 0.30, cy - s * 0.20, cx + s * 0.30, cy + s * 0.20], outline=color, width=width)
        draw.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=color)

    elif boss_idx == 7:
        # #8 Lucifuge Rofocale — Twin Keys / Glacial Crossed Blades
        draw.line([(cx - s * 0.72, cy - s * 0.72), (cx + s * 0.72, cy + s * 0.72)], fill=color, width=width)
        draw.line([(cx + s * 0.72, cy - s * 0.72), (cx - s * 0.72, cy + s * 0.72)], fill=color, width=width)
        draw.ellipse([cx - s * 0.55, cy - s * 0.55, cx + s * 0.55, cy + s * 0.55], outline=color, width=width)
        draw.line([(cx - s * 0.85, cy), (cx + s * 0.85, cy)], fill=color, width=width)
        draw.ellipse([cx - s * 0.22, cy - s * 0.92, cx + s * 0.22, cy - s * 0.48], outline=color, width=width)

    elif boss_idx == 8:
        # #9 Beelzebub — Winged Lord of Flies Emblem
        draw.line([(cx, cy - s * 0.95), (cx, cy + s * 0.95)], fill=color, width=width)
        draw.ellipse([cx - s * 0.22, cy - s * 0.55, cx + s * 0.22, cy + s * 0.55], outline=color, width=width)
        # Left & Right wings
        draw.polygon([(cx - s * 0.18, cy - s * 0.25), (cx - s * 0.92, cy - s * 0.65), (cx - s * 0.78, cy + s * 0.25), (cx - s * 0.18, cy + s * 0.1)], outline=color)
        draw.line([(cx - s * 0.18, cy - s * 0.25), (cx - s * 0.92, cy - s * 0.65), (cx - s * 0.78, cy + s * 0.25), (cx - s * 0.18, cy + s * 0.1)], fill=color, width=width)
        draw.polygon([(cx + s * 0.18, cy - s * 0.25), (cx + s * 0.92, cy - s * 0.65), (cx + s * 0.78, cy + s * 0.25), (cx + s * 0.18, cy + s * 0.1)], outline=color)
        draw.line([(cx + s * 0.18, cy - s * 0.25), (cx + s * 0.92, cy - s * 0.65), (cx + s * 0.78, cy + s * 0.25), (cx + s * 0.18, cy + s * 0.1)], fill=color, width=width)

    else:
        # #10 Satan & Moloch — Twin-Horned Inverted Pentagram Crown (Thaumiel)
        p_pts = [pt(90 + k * 144, s * 0.95) for k in range(5)]
        for k in range(5):
            draw.line([p_pts[k], p_pts[(k + 1) % 5]], fill=color, width=width)
        draw.arc([cx - s * 0.95, cy - s * 1.15, cx + s * 0.95, cy - s * 0.15], 15, 165, fill=color, width=width + 1)
        draw.line([(cx, cy - s * 0.55), (cx, cy + s * 0.85)], fill=color, width=width)
        draw.line([(cx - s * 0.45, cy + s * 0.45), (cx + s * 0.45, cy + s * 0.45)], fill=color, width=width)


def draw_dormant_spheres(draw: ImageDraw.ImageDraw, rng: random.Random) -> None:
    # Hidden Da'ath sphere (cracked pale-dark bone ring)
    dx, dy, dr = DAATH_SPHERE
    draw.ellipse([dx - dr, dy - dr, dx + dr, dy + dr], fill=(56, 46, 40, 230), outline=(228, 214, 186, 235), width=3)
    draw.ellipse([dx - dr + 5, dy - dr + 5, dx + dr - 5, dy + dr - 5], outline=(24, 18, 16, 210), width=1)
    for k in range(6):
        ang = math.radians(k * 60)
        draw.line([(dx, dy), (dx + math.cos(ang) * (dr - 6), dy + math.sin(ang) * (dr - 6))], fill=(140, 124, 102, 130), width=1)

    # Crown flame behind #10
    cx10, cy10, r10 = SPHERES[9]
    draw.ellipse([cx10 - 22, cy10 - r10 - 34, cx10 + 22, cy10 - r10 + 4], fill=(246, 238, 214, 175))
    draw.polygon([(cx10, cy10 - r10 - 38), (cx10 - 8, cy10 - r10 + 2), (cx10 + 8, cy10 - r10 + 2)], fill=(26, 20, 18, 235))

    # 10 Boss spheres in DARK / DORMANT state
    for idx, (cx, cy, r) in enumerate(SPHERES):
        # Thorny ink flame bristles around each sphere
        for a in range(0, 360, 6):
            rad = math.radians(a)
            r_out = r + rng.randint(5, 16)
            draw.line([(cx + math.cos(rad) * (r - 2), cy + math.sin(rad) * (r - 2)),
                       (cx + math.cos(rad) * r_out, cy + math.sin(rad) * r_out)],
                      fill=(22, 17, 16, 175), width=1)

        # Dark obsidian stone disc
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(22, 18, 20, 250), outline=(46, 38, 34, 240), width=3)
        draw.ellipse([cx - r + 4, cy - r + 4, cx + r - 4, cy + r - 4], fill=(32, 27, 30, 245), outline=(88, 76, 66, 150), width=1)
        # Faint etched dormant sigil (dark obsidian etching so lit overlay pops dramatically)
        draw_boss_sigil_geometry(draw, idx, cx, cy, r, color=(74, 65, 58, 255), width=2)


def generate_base_card() -> None:
    rng = random.Random(777)
    img = create_parchment_base()
    draw = ImageDraw.Draw(img)

    # Subtle background cross-hatching via alpha-composited layer (avoids PIL RGBA overwrite)
    hatch = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hatch)
    for y in range(60, H - 60, 7):
        hd.line([(42, y), (W - 42, y)], fill=(65, 50, 36, 22), width=1)
    img.alpha_composite(hatch)
    draw = ImageDraw.Draw(img)

    draw_thorny_border(draw, rng)
    draw_raven_skull(img, mirror=False)
    draw_raven_skull(img, mirror=True)

    # Draw bone pathways first (behind serpents & spheres)
    draw = ImageDraw.Draw(img)
    for a, b in BONE_EDGES:
        p1 = DAATH_SPHERE[:2] if a == -1 else SPHERES[a][:2]
        p2 = DAATH_SPHERE[:2] if b == -1 else SPHERES[b][:2]
        draw_bone(draw, p1, p2)

    # Twin black serpents winding up the pillars
    draw_twin_serpents(img)

    # Side occult emblems & bottom seals + Latin banner
    draw = ImageDraw.Draw(img)
    draw_side_emblems(draw)
    draw_bottom_seals_and_banner(draw, rng)
    # Dormant spheres rendered on a dedicated alpha-composited layer
    draw_dormant_spheres(draw, rng)

    os.makedirs(os.path.dirname(OUT_CARD_PATH), exist_ok=True)
    img.save(OUT_CARD_PATH, "PNG")
    print(f"[OK] Saved base card: {OUT_CARD_PATH} ({img.size})")


def generate_seal_overlays() -> None:
    os.makedirs(OUT_SEALS_DIR, exist_ok=True)
    for idx, (cx, cy, r) in enumerate(SPHERES):
        boss_id = idx + 1
        main_col, core_col = BOSS_COLORS[idx]

        # 1. Wide soft aura glow layer
        glow_wide = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gw_d = ImageDraw.Draw(glow_wide)
        gw_d.ellipse([cx - r - 12, cy - r - 12, cx + r + 12, cy + r + 12], fill=(main_col[0], main_col[1], main_col[2], 190))
        glow_wide = glow_wide.filter(ImageFilter.GaussianBlur(radius=18))

        # 2. Tight bright inner bloom
        glow_tight = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gt_d = ImageDraw.Draw(glow_tight)
        gt_d.ellipse([cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1], fill=(main_col[0], main_col[1], main_col[2], 160))
        draw_boss_sigil_geometry(gt_d, idx, cx, cy, r, color=(core_col[0], core_col[1], core_col[2], 255), width=5)
        glow_tight = glow_tight.filter(ImageFilter.GaussianBlur(radius=5))

        # 3. Crisp rune ring + sharp incandescent sigil core
        crisp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        c_d = ImageDraw.Draw(crisp)
        # Double glowing rune circle
        c_d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(main_col[0], main_col[1], main_col[2], 255), width=3)
        c_d.ellipse([cx - r + 4, cy - r + 4, cx + r - 4, cy + r - 4], outline=(core_col[0], core_col[1], core_col[2], 230), width=1)
        # 12 radial rune ticks around perimeter
        for k in range(12):
            ang = math.radians(k * 30)
            x1 = cx + math.cos(ang) * (r - 2)
            y1 = cy + math.sin(ang) * (r - 2)
            x2 = cx + math.cos(ang) * (r + 5)
            y2 = cy + math.sin(ang) * (r + 5)
            c_d.line([(x1, y1), (x2, y2)], fill=(core_col[0], core_col[1], core_col[2], 235), width=2)

        # Colored sigil stroke + bright white-gold inner stroke
        draw_boss_sigil_geometry(c_d, idx, cx, cy, r, color=(main_col[0], main_col[1], main_col[2], 255), width=4)
        draw_boss_sigil_geometry(c_d, idx, cx, cy, r, color=(255, 252, 238, 255), width=2)

        # Composite layers
        out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        out.alpha_composite(glow_wide)
        out.alpha_composite(glow_tight)
        out.alpha_composite(crisp)

        out_path = os.path.join(OUT_SEALS_DIR, f"seal_{boss_id:02d}.png")
        out.save(out_path, "PNG")
        print(f"[OK] Saved seal overlay: {out_path} ({out.size})")


if __name__ == "__main__":
    generate_base_card()
    generate_seal_overlays()
    print("[DONE] Qliphoth Record Card + 10 Seal Overlays generated successfully.")
