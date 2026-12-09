# E:\ChessToDie\tools\art_pipeline\generate_mega_frames.py
# Python / generate_mega_frames.py / Python 3 + Pillow / Chess to Die (Ag3)
"""
Generate Pixel Art Mega card frame and Abyss Tarot card back for Chess to Die.
Base grid: 74x103 -> 2x NEAREST upscale -> 148x206 RGBA.

Outputs:
  - assets/ui/textures/frame_mega.png        (148x206 RGBA, transparent window (6,30,141,123))
  - assets/sprites/cards/the_abyss_back.png  (148x206 RGBA, '* THE ABYSS *' Tarot back)
"""

import math
from pathlib import Path
from typing import Dict, List, Tuple
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
FRAME_OUT = ROOT / "assets" / "ui" / "textures" / "frame_mega.png"
BACK_OUT = ROOT / "assets" / "sprites" / "cards" / "the_abyss_back.png"

BASE_W = 74
BASE_H = 103
SCALE = 2

RGBA = Tuple[int, int, int, int]


def hex_rgba(code: str, alpha: int = 255) -> RGBA:
    c = code.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), alpha)


# Obsidian Crimson Gold palette
TRANS: RGBA = (0, 0, 0, 0)
INK: RGBA = hex_rgba("#121014")
ABYSS_DARK: RGBA = hex_rgba("#240A12")
CRIMSON_DEEP: RGBA = hex_rgba("#5C0F18")
CRIMSON: RGBA = hex_rgba("#B91C1C")
CRIMSON_BRIGHT: RGBA = hex_rgba("#DC2626")
GOLD: RGBA = hex_rgba("#F59E0B")
GOLD_LIGHT: RGBA = hex_rgba("#FEF3C7")
PAPER: RGBA = hex_rgba("#F5EFE6")
PAPER_SHADOW: RGBA = hex_rgba("#D9CEBE")
PAPER_HI: RGBA = hex_rgba("#FFFDF8")
TINT: RGBA = hex_rgba("#E8D2C8")

# Crisp 3x5 pixel bitmap font matching generate_golden_samples.py
FONT_3X5: Dict[str, List[str]] = {
    "A": ["010", "101", "111", "101", "101"],
    "B": ["110", "101", "110", "101", "110"],
    "C": ["011", "100", "100", "100", "011"],
    "D": ["110", "101", "101", "101", "110"],
    "E": ["111", "100", "110", "100", "111"],
    "F": ["111", "100", "110", "100", "100"],
    "G": ["011", "100", "101", "101", "011"],
    "H": ["101", "101", "111", "101", "101"],
    "I": ["111", "010", "010", "010", "111"],
    "J": ["001", "001", "001", "101", "010"],
    "K": ["101", "101", "110", "101", "101"],
    "L": ["100", "100", "100", "100", "111"],
    "M": ["101", "111", "111", "101", "101"],
    "N": ["110", "101", "101", "101", "101"],
    "O": ["010", "101", "101", "101", "010"],
    "P": ["110", "101", "110", "100", "100"],
    "Q": ["010", "101", "101", "111", "001"],
    "R": ["110", "101", "110", "101", "101"],
    "S": ["011", "100", "010", "001", "110"],
    "T": ["111", "010", "010", "010", "010"],
    "U": ["101", "101", "101", "101", "111"],
    "V": ["101", "101", "101", "101", "010"],
    "W": ["101", "101", "111", "111", "101"],
    "X": ["101", "101", "010", "101", "101"],
    "Y": ["101", "101", "010", "010", "010"],
    "Z": ["111", "001", "010", "100", "111"],
    "*": ["000", "010", "111", "010", "000"],
    " ": ["00", "00", "00", "00", "00"],
}


def set_px(px, x: int, y: int, color: RGBA) -> None:
    if 0 <= x < BASE_W and 0 <= y < BASE_H:
        px[x, y] = color


def fill_rect(px, x0: int, y0: int, x1: int, y1: int, color: RGBA) -> None:
    for y in range(max(0, y0), min(BASE_H, y1)):
        for x in range(max(0, x0), min(BASE_W, x1)):
            px[x, y] = color


def draw_circle(px, cx: int, cy: int, r: int, color: RGBA) -> None:
    r2 = r * r
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r2:
                set_px(px, cx + dx, cy + dy, color)


def measure_pixel_text(text: str, spacing: int = 1) -> int:
    total = 0
    for i, ch in enumerate(text.upper()):
        glyph = FONT_3X5.get(ch, FONT_3X5[" "])
        total += len(glyph[0])
        if i < len(text) - 1:
            total += spacing
    return total


def draw_pixel_text(px, text: str, x0: int, y0: int, color: RGBA, spacing: int = 1) -> None:
    cx = x0
    for ch in text.upper():
        glyph = FONT_3X5.get(ch, FONT_3X5[" "])
        gw = len(glyph[0])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == "1":
                    set_px(px, cx + rx, y0 + ry, color)
        cx += gw + spacing


def apply_rounded_corners(px) -> None:
    corner_cut = [
        (0, 0), (1, 0), (2, 0), (3, 0),
        (0, 1), (1, 1),
        (0, 2),
        (0, 3),
    ]
    corner_ink = [
        (3, 1), (2, 1), (1, 2), (2, 2), (1, 3), (3, 2), (2, 3), (3, 3),
    ]
    for cx, cy in corner_cut:
        px[cx, cy] = TRANS
        px[BASE_W - 1 - cx, cy] = TRANS
        px[cx, BASE_H - 1 - cy] = TRANS
        px[BASE_W - 1 - cx, BASE_H - 1 - cy] = TRANS
    for ix, iy in corner_ink:
        px[ix, iy] = INK
        px[BASE_W - 1 - ix, iy] = INK
        px[ix, BASE_H - 1 - iy] = INK
        px[BASE_W - 1 - ix, BASE_H - 1 - iy] = INK


def build_frame_mega() -> Image.Image:
    """
    Build 74x103 -> 148x206 Obsidian Crimson Gold Mega frame.
    Art window (6,30,141,123) at 2x == (3,15,71,62) on 74x103 base grid,
    kept strictly transparent inside so Mega art shines cleanly.
    """
    img = Image.new("RGBA", (BASE_W, BASE_H), TRANS)
    px = img.load()

    # 1. Outer obsidian ink border
    fill_rect(px, 0, 0, BASE_W, BASE_H, INK)

    # 2. Inner crimson-gold metallic trim along outer frame (x=2, x=71, y=2, y=100)
    for x in range(2, BASE_W - 2):
        set_px(px, x, 2, GOLD if x % 3 == 0 else CRIMSON)
        set_px(px, x, BASE_H - 3, GOLD if x % 3 == 0 else CRIMSON)
    for y in range(2, BASE_H - 2):
        set_px(px, 2, y, GOLD if y % 4 == 0 else CRIMSON)
        set_px(px, BASE_W - 3, y, GOLD if y % 4 == 0 else CRIMSON)

    # 3. Top title parchment bar (x=3..71, y=3..14)
    fill_rect(px, 3, 3, 71, 14, PAPER)
    for x in range(3, 71):
        set_px(px, x, 3, PAPER_HI)
        set_px(px, x, 13, PAPER_SHADOW)
        set_px(px, x, 14, INK)

    # 4. Transparent art window: (3,15) to (71,62) -> (6,30) to (142,124) at 2x
    fill_rect(px, 3, 15, 71, 62, TRANS)

    # 5. Ornamental crimson-gold mist divider & bottom parchment box (y=62..100)
    fill_rect(px, 3, 62, 71, 100, PAPER)
    for x in range(3, 71):
        set_px(px, x, 62, INK)
        set_px(px, x, 63, GOLD if x % 3 == 0 else CRIMSON)
        set_px(px, x, 64, GOLD_LIGHT if x % 4 == 0 else CRIMSON_DEEP)
        set_px(px, x, 65, TINT if x % 2 == 0 else PAPER_SHADOW)

    # Side crimson filigree accents hugging bottom parchment box
    for y in range(66, 94, 3):
        set_px(px, 4, y, CRIMSON)
        set_px(px, 5, y + 1, GOLD)
        set_px(px, 69, y, CRIMSON)
        set_px(px, 68, y + 1, GOLD)

    # 6. Bottom crimson-gold bar (y=96..99, x=13..61)
    fill_rect(px, 13, 95, 61, 96, PAPER_SHADOW)
    fill_rect(px, 13, 96, 61, 99, CRIMSON)
    for x in range(14, 60):
        if x % 3 == 0:
            set_px(px, x, 96, GOLD)
            set_px(px, x, 97, GOLD_LIGHT if x % 6 == 0 else GOLD)
    # Center crown diamond pip
    set_px(px, 36, 96, GOLD_LIGHT)
    set_px(px, 37, 96, GOLD_LIGHT)
    set_px(px, 36, 97, INK)
    set_px(px, 37, 97, INK)

    # 7. Top-left Qliphoth Crown / Abyss Eye medallion (stays above y=15 so art window stays clean)
    cx, cy = 8, 8
    draw_circle(px, cx, cy, 5, INK)
    draw_circle(px, cx, cy, 4, CRIMSON)
    draw_circle(px, cx, cy, 3, GOLD)
    draw_circle(px, cx, cy, 2, ABYSS_DARK)
    # Vertical golden slit eye inside medallion
    set_px(px, cx, cy - 1, GOLD_LIGHT)
    set_px(px, cx, cy, GOLD_LIGHT)
    set_px(px, cx, cy + 1, GOLD)
    set_px(px, cx - 1, cy, CRIMSON_BRIGHT)
    set_px(px, cx + 1, cy, CRIMSON_BRIGHT)

    # 8. Top-right crimson-gold crown ornament (stays y=3..14)
    for x, y, col in [
        (62, 5, GOLD), (64, 4, GOLD_LIGHT), (66, 5, GOLD), (68, 4, GOLD_LIGHT), (69, 6, CRIMSON),
        (63, 6, CRIMSON), (64, 6, GOLD), (65, 6, CRIMSON), (66, 6, GOLD), (67, 6, CRIMSON), (68, 6, GOLD),
        (63, 7, INK), (64, 7, CRIMSON), (65, 7, GOLD), (66, 7, CRIMSON), (67, 7, GOLD), (68, 7, INK),
        (64, 8, INK), (65, 8, CRIMSON_DEEP), (66, 8, CRIMSON_DEEP), (67, 8, INK),
    ]:
        set_px(px, x, y, col)

    # 9. Bottom-left mini abyssal seal (x=7, y=94)
    bx, by = 7, 94
    fill_rect(px, 3, 96, 12, 100, INK)
    draw_circle(px, bx, by, 4, INK)
    draw_circle(px, bx, by, 3, CRIMSON)
    draw_circle(px, bx, by, 2, GOLD)
    set_px(px, bx, by, GOLD_LIGHT)

    # 10. Bottom-right gothic spiral seal (x=61..70, y=90..99)
    for y in range(90, 100):
        for x in range(61, 71):
            dx = x - 66
            dy = y - 95
            if dx * dx + dy * dy <= 25 or (x >= 65 and y >= 94):
                set_px(px, x, y, INK)
    spiral_pts = [
        (62, 97), (62, 95), (63, 93), (64, 92), (66, 92),
        (68, 93), (68, 95), (67, 97), (65, 97), (64, 95), (66, 94),
    ]
    for sx, sy in spiral_pts:
        set_px(px, sx, sy, GOLD)
    set_px(px, 66, 95, GOLD_LIGHT)
    set_px(px, 65, 95, CRIMSON_BRIGHT)

    # 11. Reinforce outer 2px ink border
    for x in range(BASE_W):
        for y in (0, 1, BASE_H - 2, BASE_H - 1):
            px[x, y] = INK
    for y in range(BASE_H):
        for x in (0, 1, BASE_W - 2, BASE_W - 1):
            px[x, y] = INK

    # Double-check transparent interior window (3..70, 15..61) -> (6..141, 30..123) at 2x
    fill_rect(px, 3, 15, 71, 62, TRANS)

    apply_rounded_corners(px)
    return img.resize((BASE_W * SCALE, BASE_H * SCALE), Image.Resampling.NEAREST)


def _stamp_star(px, cx: int, cy: int, size: int, hi: RGBA, mid: RGBA) -> None:
    set_px(px, cx, cy, hi)
    for d in range(1, size + 1):
        col = hi if d < size else mid
        for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d)):
            set_px(px, cx + dx, cy + dy, col)
    if size >= 3:
        for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            set_px(px, cx + dx, cy + dy, mid)


def build_abyss_back() -> Image.Image:
    """
    Build 74x103 -> 148x206 Tarot card back '* THE ABYSS *' in Obsidian / Blood Crimson / Gold.
    """
    img = Image.new("RGBA", (BASE_W, BASE_H), ABYSS_DARK)
    px = img.load()

    cx, cy = 37, 45

    # 1. Radial abyssal vignette & occult Qliphoth rings
    for y in range(4, 88):
        for x in range(4, BASE_W - 4):
            d = math.hypot(x - cx, y - cy)
            if 28.0 <= d <= 30.0:
                px[x, y] = CRIMSON_DEEP
            elif 23.0 <= d <= 24.4:
                px[x, y] = CRIMSON
            elif 21.5 <= d <= 22.5:
                px[x, y] = GOLD if (x + y) % 2 == 0 else CRIMSON
            elif d < 18.0:
                px[x, y] = INK if d < 12.0 else ABYSS_DARK

    # 2. 12 jagged crimson-gold Abyss rays radiating from center
    for i in range(12):
        ang = math.radians(i * 30.0)
        for r in range(14, 29 if i % 2 == 0 else 24):
            tx = int(round(cx + math.cos(ang) * r))
            ty = int(round(cy + math.sin(ang) * r))
            col = GOLD if (i % 2 == 0 and r < 25) else (GOLD_LIGHT if r == 28 else CRIMSON)
            set_px(px, tx, ty, col)

    # 3. 10-point Qliphoth nodes around outer ring
    for i in range(10):
        ang = math.radians(i * 36.0 - 90.0)
        nx = int(round(cx + math.cos(ang) * 23.0))
        ny = int(round(cy + math.sin(ang) * 23.0))
        draw_circle(px, nx, ny, 2, INK)
        draw_circle(px, nx, ny, 1, GOLD if i % 2 == 0 else CRIMSON_BRIGHT)
        set_px(px, nx, ny, GOLD_LIGHT)

    # 4. Central Abyssal All-Seeing Eye + Wicked Crown
    # Almond eye silhouette
    for y in range(cy - 10, cy + 11):
        for x in range(cx - 17, cx + 18):
            dx = (x - cx) / 16.0
            dy = (y - cy) / 9.0
            v = dx * dx + dy * dy
            if v <= 1.05:
                if v >= 0.78:
                    set_px(px, x, y, GOLD if (x + y) % 2 == 0 else CRIMSON)
                elif v >= 0.62:
                    set_px(px, x, y, INK)
                else:
                    set_px(px, x, y, CRIMSON_BRIGHT if v > 0.28 else GOLD)

    # Glowing slit pupil
    for dy in range(-5, 6):
        set_px(px, cx - 1, cy + dy, INK)
        set_px(px, cx, cy + dy, GOLD_LIGHT if abs(dy) <= 2 else INK)
        set_px(px, cx + 1, cy + dy, INK)
    set_px(px, cx, cy, GOLD_LIGHT)

    # Wicked grin beneath the eye (matching Tarot aesthetic)
    for gx in range(cx - 12, cx + 13):
        u = (gx - cx) / 12.0
        top_y = int(round(cy + 13 - 2.0 * (u * u)))
        bot_y = int(round(cy + 17 - 3.0 * (u * u)))
        for gy in range(top_y, bot_y + 1):
            if gy == top_y or gy == bot_y:
                set_px(px, gx, gy, INK)
            elif gx % 3 == 0:
                set_px(px, gx, gy, INK)
            else:
                set_px(px, gx, gy, GOLD_LIGHT)

    # Crown spires above the eye
    crown_pts = [
        (cx - 8, cy - 12), (cx - 6, cy - 16), (cx - 4, cy - 13),
        (cx, cy - 18),
        (cx + 4, cy - 13), (cx + 6, cy - 16), (cx + 8, cy - 12),
    ]
    for px_c, py_c in crown_pts:
        draw_circle(px, px_c, py_c, 1, GOLD)
        set_px(px, px_c, py_c, GOLD_LIGHT)
    for x in range(cx - 8, cx + 9):
        set_px(px, x, cy - 11, CRIMSON)
        set_px(px, x, cy - 12, GOLD if x % 2 == 0 else CRIMSON)

    # 5. Four corner sparkle stars
    _stamp_star(px, 12, 13, 3, GOLD_LIGHT, GOLD)
    _stamp_star(px, 61, 13, 3, GOLD_LIGHT, GOLD)
    _stamp_star(px, 12, 77, 2, GOLD_LIGHT, CRIMSON_BRIGHT)
    _stamp_star(px, 61, 77, 2, GOLD_LIGHT, CRIMSON_BRIGHT)

    # 6. Outer Tarot frame (matching apply_tarot_card_frame_and_banner)
    for x in range(BASE_W):
        for dy in (0, 1, BASE_H - 2, BASE_H - 1):
            px[x, dy] = INK
    for y in range(BASE_H):
        for dx in (0, 1, BASE_W - 2, BASE_W - 1):
            px[dx, y] = INK
    for x in range(3, BASE_W - 3):
        px[x, 2] = GOLD_LIGHT if x % 3 == 0 else GOLD
        px[x, BASE_H - 3] = GOLD_LIGHT if x % 3 == 0 else GOLD
        px[x, 3] = INK
        px[x, BASE_H - 4] = INK
    for y in range(3, BASE_H - 3):
        px[2, y] = GOLD_LIGHT if y % 3 == 0 else CRIMSON
        px[BASE_W - 3, y] = GOLD_LIGHT if y % 3 == 0 else CRIMSON
        px[3, y] = INK
        px[BASE_W - 4, y] = INK

    # Corner brackets
    corner_pts = [
        (4, 4, GOLD_LIGHT), (5, 4, GOLD), (6, 4, CRIMSON), (7, 4, INK),
        (4, 5, GOLD), (5, 5, CRIMSON_DEEP), (6, 5, INK),
        (4, 6, CRIMSON), (5, 6, INK),
        (4, 7, INK),
    ]
    for kx, ky, col in corner_pts:
        px[kx, ky] = col
        px[BASE_W - 1 - kx, ky] = col
        px[kx, BASE_H - 1 - ky] = col
        px[BASE_W - 1 - kx, BASE_H - 1 - ky] = col

    # 7. Bottom Tarot name banner (`* THE ABYSS *`)
    fill_rect(px, 4, 88, BASE_W - 4, 99, CRIMSON_DEEP)
    for x in range(4, BASE_W - 4):
        px[x, 88] = INK
        px[x, 89] = GOLD if x % 2 == 0 else GOLD_LIGHT
        px[x, 90] = INK
        px[x, 98] = INK

    label = "* THE ABYSS *"
    tw = measure_pixel_text(label, spacing=1)
    tx = (BASE_W - tw) // 2
    ty = 92
    draw_pixel_text(px, label, tx, ty + 1, INK, spacing=1)
    draw_pixel_text(px, label, tx, ty, GOLD_LIGHT, spacing=1)

    apply_rounded_corners(px)
    return img.resize((BASE_W * SCALE, BASE_H * SCALE), Image.Resampling.NEAREST)


def main() -> None:
    FRAME_OUT.parent.mkdir(parents=True, exist_ok=True)
    BACK_OUT.parent.mkdir(parents=True, exist_ok=True)

    frame = build_frame_mega()
    frame.save(FRAME_OUT, format="PNG")
    # Verify transparent window (6,30,141,123)
    win = frame.crop((6, 30, 141, 123))
    max_alpha = max(p[3] for p in win.getdata())
    print(f"Wrote {FRAME_OUT} ({frame.size[0]}x{frame.size[1]}, mode={frame.mode}, window_max_alpha={max_alpha})")

    back = build_abyss_back()
    back.save(BACK_OUT, format="PNG")
    print(f"Wrote {BACK_OUT} ({back.size[0]}x{back.size[1]}, mode={back.mode})")


if __name__ == "__main__":
    main()
