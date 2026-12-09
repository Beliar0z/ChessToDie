# E:\ChessToDie\tools\art_pipeline\generate_tavern_paintings.py
# Generates 5 antique woodcut/ink parchment paintings (512x512 RGBA) for the Tavern Left Menu Wall:
#   - painting_deck.png     ("BỘ BÀI 27 LÁ")
#   - painting_tutorial.png ("HƯỚNG DẪN")
#   - painting_settings.png ("CÀI ĐẶT")
#   - painting_doors.png    ("10 CÁNH CỬA")
#   - painting_quit.png     ("THOÁT GAME")
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = r"E:\ChessToDie\assets\sprites\tavern"
SIZE = 512

INK_DARK = (34, 22, 16, 255)
INK_MID = (74, 48, 32, 255)
INK_SOFT = (118, 86, 58, 220)
GOLD_BRIGHT = (224, 174, 72, 255)
GOLD_DEEP = (156, 108, 36, 255)
CRIMSON = (148, 34, 38, 255)
CRIMSON_GLOW = (212, 74, 52, 235)
SILVER_BLUE = (120, 152, 188, 235)
AMBER_GLOW = (242, 192, 86, 210)


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates = [
        r"C:\Windows\Fonts\timesbd.ttf" if bold else r"C:\Windows\Fonts\times.ttf",
        r"C:\Windows\Fonts\georgiab.ttf" if bold else r"C:\Windows\Fonts\georgia.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def make_parchment_canvas(seed: int) -> Image.Image:
    """Creates a richly textured antique parchment canvas with vignette, foxing spots, and woodcut border."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    u = (xx / SIZE) * 2.0 - 1.0
    v = (yy / SIZE) * 2.0 - 1.0
    rad = np.sqrt(u * u + v * v)

    # Multi-frequency paper grain
    g1 = rng.normal(0.0, 1.0, (SIZE // 16, SIZE // 16)).astype(np.float32)
    g1_img = Image.fromarray(np.clip((g1 * 0.25 + 0.5) * 255, 0, 255).astype(np.uint8)).resize((SIZE, SIZE), Image.BICUBIC)
    n_coarse = np.asarray(g1_img, dtype=np.float32) / 255.0

    n_fine = rng.uniform(-1.0, 1.0, (SIZE, SIZE)).astype(np.float32) * 0.035

    # Warm parchment base with darkened burnt edges
    vig = np.clip(1.0 - (rad ** 2.2) * 0.34, 0.55, 1.0)
    base = (0.82 + 0.16 * n_coarse + n_fine) * vig

    r = np.clip(base * 228.0, 0, 255)
    g = np.clip(base * 204.0, 0, 255)
    b = np.clip(base * 162.0, 0, 255)
    a = np.full((SIZE, SIZE), 255.0, dtype=np.float32)

    img = Image.fromarray(np.stack([r, g, b, a], axis=-1).astype(np.uint8), mode="RGBA")
    draw = ImageDraw.Draw(img, "RGBA")

    # Subtle antique horizontal engraving hatch lines in background
    for y in range(28, SIZE - 28, 7):
        draw.line([(24, y), (SIZE - 24, y)], fill=(95, 68, 44, 16), width=1)

    # Ornate double woodcut border + corner flourishes
    draw.rectangle([16, 16, SIZE - 17, SIZE - 17], outline=INK_DARK, width=4)
    draw.rectangle([26, 26, SIZE - 27, SIZE - 27], outline=GOLD_DEEP, width=2)
    draw.rectangle([33, 33, SIZE - 34, SIZE - 34], outline=INK_MID, width=1)

    # Corner diamond rosettes
    for cx, cy in ((26, 26), (SIZE - 27, 26), (26, SIZE - 27), (SIZE - 27, SIZE - 27)):
        pts = [(cx, cy - 11), (cx + 11, cy), (cx, cy + 11), (cx - 11, cy)]
        draw.polygon(pts, fill=GOLD_BRIGHT, outline=INK_DARK)

    # Delicate mystical compass halo in center-top area
    cx, cy = SIZE // 2, 226
    draw.ellipse([cx - 148, cy - 148, cx + 148, cy + 148], outline=(110, 78, 46, 85), width=2)
    draw.ellipse([cx - 138, cy - 138, cx + 138, cy + 138], outline=(156, 108, 36, 70), width=1)
    for deg in range(0, 360, 15):
        ang = math.radians(deg)
        r0 = 138 if deg % 30 == 0 else 142
        r1 = 152 if deg % 30 == 0 else 148
        draw.line(
            [(cx + math.cos(ang) * r0, cy + math.sin(ang) * r0),
             (cx + math.cos(ang) * r1, cy + math.sin(ang) * r1)],
            fill=(96, 66, 38, 110),
            width=2 if deg % 30 == 0 else 1,
        )

    return img


def draw_title_banner(img: Image.Image, title: str, subtitle: str) -> None:
    """Draws an integrated antique ink scroll banner at the bottom of the painting."""
    draw = ImageDraw.Draw(img, "RGBA")
    y0, y1 = 414, 468
    # Ribbon tails
    draw.polygon([(46, y0 + 10), (88, y0 + 10), (88, y1 - 4), (46, y1 - 4), (62, (y0 + y1) // 2)], fill=(182, 152, 112, 235), outline=INK_DARK)
    draw.polygon([(SIZE - 46, y0 + 10), (SIZE - 88, y0 + 10), (SIZE - 88, y1 - 4), (SIZE - 46, y1 - 4), (SIZE - 62, (y0 + y1) // 2)], fill=(182, 152, 112, 235), outline=INK_DARK)
    # Main scroll plaque
    draw.rectangle([76, y0, SIZE - 76, y1], fill=(224, 200, 156, 245), outline=INK_DARK, width=3)
    draw.rectangle([82, y0 + 5, SIZE - 82, y1 - 5], outline=GOLD_DEEP, width=1)

    font_title = load_font(28, bold=True)
    font_sub = load_font(15, bold=False)

    bbox = draw.textbbox((0, 0), title, font=font_title)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = (SIZE - tw) // 2
    ty = y0 + (y1 - y0 - th) // 2 - 4
    draw.text((tx + 1, ty + 1), title, font=font_title, fill=(168, 128, 64, 160))
    draw.text((tx, ty), title, font=font_title, fill=INK_DARK)

    sbbox = draw.textbbox((0, 0), subtitle, font=font_sub)
    sw = sbbox[2] - sbbox[0]
    draw.text(((SIZE - sw) // 2, 474), subtitle, font=font_sub, fill=INK_MID)


def add_radial_glow(img: Image.Image, center: tuple, radius: float, color: tuple) -> None:
    overlay = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay, "RGBA")
    cx, cy = center
    for step in range(8, 0, -1):
        r = radius * (step / 8.0)
        alpha = int(color[3] * (1.0 - step / 9.0) * 0.45)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(color[0], color[1], color[2], alpha))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=10))
    img.alpha_composite(overlay)


def draw_rotated_card(img: Image.Image, center: tuple, angle_deg: float, w: int, h: int, fill_col: tuple, symbol: str) -> None:
    card = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card, "RGBA")
    x0, y0, x1, y1 = 10, 10, 10 + w, 10 + h
    cd.rounded_rectangle([x0, y0, x1, y1], radius=10, fill=fill_col, outline=INK_DARK, width=4)
    cd.rounded_rectangle([x0 + 7, y0 + 7, x1 - 7, y1 - 7], radius=6, outline=GOLD_BRIGHT, width=2)

    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    if symbol == "sun":
        cd.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=GOLD_BRIGHT, outline=INK_DARK, width=3)
        for deg in range(0, 360, 30):
            ang = math.radians(deg)
            cd.line([(cx + math.cos(ang) * 26, cy + math.sin(ang) * 26),
                     (cx + math.cos(ang) * 40, cy + math.sin(ang) * 40)], fill=GOLD_BRIGHT, width=3)
    elif symbol == "moon":
        cd.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=SILVER_BLUE, outline=INK_DARK, width=3)
        cd.ellipse([cx - 8, cy - 24, cx + 30, cy + 16], fill=fill_col)
        for sx, sy in ((cx - 22, cy - 38), (cx + 22, cy - 34), (cx, cy + 38)):
            cd.polygon([(sx, sy - 6), (sx + 4, sy), (sx, sy + 6), (sx - 4, sy)], fill=GOLD_BRIGHT)
    elif symbol == "star":
        pts = []
        for i in range(16):
            ang = math.radians(i * 22.5 - 90)
            rr = 34 if i % 2 == 0 else 13
            pts.append((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr))
        cd.polygon(pts, fill=CRIMSON_GLOW, outline=INK_DARK)
        cd.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=GOLD_BRIGHT, outline=INK_DARK, width=2)

    rotated = card.rotate(angle_deg, resample=Image.BICUBIC, expand=True)
    px = int(center[0] - rotated.width // 2)
    py = int(center[1] - rotated.height // 2)
    img.alpha_composite(rotated, (px, py))


def generate_painting_deck() -> None:
    """1. painting_deck.png — BỘ BÀI 27 LÁ (Hand fanning 3 glowing Sun & Moon Tarot cards)."""
    img = make_parchment_canvas(101)
    add_radial_glow(img, (256, 198), 155, AMBER_GLOW)

    # 3 fanned Tarot cards (Moon left, Crimson Star right, Sun center)
    draw_rotated_card(img, (186, 214), 22, 106, 162, (36, 42, 62, 255), "moon")
    draw_rotated_card(img, (326, 214), -22, 106, 162, (62, 24, 30, 255), "star")
    draw_rotated_card(img, (256, 194), 0, 114, 174, (44, 32, 26, 255), "sun")

    # Stylized woodcut hand gripping the fanned cards from below
    draw = ImageDraw.Draw(img, "RGBA")
    palm = [(214, 396), (206, 330), (222, 286), (256, 276), (290, 288), (308, 330), (298, 396)]
    draw.polygon(palm, fill=(216, 192, 152, 255), outline=INK_DARK)
    draw.line(palm + [palm[0]], fill=INK_DARK, width=4)
    # Cuff & gold bracelet
    draw.rectangle([208, 368, 304, 394], fill=(56, 28, 32, 255), outline=INK_DARK, width=3)
    draw.line([(212, 376), (300, 376)], fill=GOLD_BRIGHT, width=3)
    # Woodcut thumb & fingers over card base
    draw.rounded_rectangle([196, 288, 226, 336], radius=10, fill=(220, 196, 158, 255), outline=INK_DARK, width=3)
    for fx in (232, 254, 276):
        draw.rounded_rectangle([fx, 274, fx + 20, 318], radius=8, fill=(220, 196, 158, 255), outline=INK_DARK, width=3)

    draw_title_banner(img, "BỘ BÀI 27 LÁ", "ARCANA & THẦN THÁNH")
    img.save(os.path.join(OUT_DIR, "painting_deck.png"), "PNG")


def generate_painting_tutorial() -> None:
    """2. painting_tutorial.png — HƯỚNG DẪN (Chess King atop an open tome surrounded by a ring of fire)."""
    img = make_parchment_canvas(202)
    add_radial_glow(img, (256, 205), 145, CRIMSON_GLOW)
    draw = ImageDraw.Draw(img, "RGBA")

    # Fiery Death Ring halo behind the King
    cx, cy = 256, 196
    for i in range(28):
        ang = math.radians(i * (360.0 / 28.0))
        r_in = 82
        r_out = 104 + (i % 3) * 10
        a1 = ang - 0.11
        a2 = ang + 0.11
        flame = [
            (cx + math.cos(a1) * r_in, cy + math.sin(a1) * r_in),
            (cx + math.cos(ang) * r_out, cy + math.sin(ang) * r_out),
            (cx + math.cos(a2) * r_in, cy + math.sin(a2) * r_in),
        ]
        col = CRIMSON_GLOW if i % 2 == 0 else GOLD_BRIGHT
        draw.polygon(flame, fill=col, outline=INK_DARK)
    draw.ellipse([cx - 84, cy - 84, cx + 84, cy + 84], outline=GOLD_BRIGHT, width=4)

    # Open grimoire / scroll book at bottom
    left_page = [(104, 344), (254, 366), (254, 294), (118, 278)]
    right_page = [(408, 344), (258, 366), (258, 294), (394, 278)]
    draw.polygon([(94, 354), (256, 378), (418, 354), (402, 286), (256, 304), (110, 286)], fill=(68, 34, 26, 255), outline=INK_DARK)
    draw.polygon(left_page, fill=(236, 218, 178, 255), outline=INK_DARK)
    draw.polygon(right_page, fill=(228, 208, 166, 255), outline=INK_DARK)
    draw.line(left_page + [left_page[0]], fill=INK_DARK, width=3)
    draw.line(right_page + [right_page[0]], fill=INK_DARK, width=3)
    # Ink text lines on book pages
    for k in range(5):
        yy_l = 294 + k * 11
        draw.line([(128, yy_l), (236, yy_l + 10)], fill=INK_MID, width=2)
        draw.line([(276, yy_l + 10), (384, yy_l)], fill=INK_MID, width=2)

    # Bold woodcut Chess King silhouette standing on the open book
    king_pts = [
        (214, 318), (298, 318), (290, 296), (274, 282),
        (282, 220), (296, 174), (276, 162), (288, 134),
        (224, 134), (236, 162), (216, 174), (230, 220),
        (238, 282), (222, 296)
    ]
    draw.polygon(king_pts, fill=(46, 32, 24, 255), outline=INK_DARK)
    draw.line(king_pts + [king_pts[0]], fill=INK_DARK, width=4)
    # Golden collar & cross crown
    draw.rectangle([226, 164, 286, 176], fill=GOLD_BRIGHT, outline=INK_DARK, width=2)
    draw.rectangle([249, 86, 263, 136], fill=GOLD_BRIGHT, outline=INK_DARK, width=3)
    draw.rectangle([233, 100, 279, 114], fill=GOLD_BRIGHT, outline=INK_DARK, width=3)
    # Highlight stripe on King body
    draw.line([(244, 186), (240, 282)], fill=(138, 106, 72, 190), width=4)

    draw_title_banner(img, "HƯỚNG DẪN", "LUẬT CỜ • ACTIVE • PASSIVE")
    img.save(os.path.join(OUT_DIR, "painting_tutorial.png"), "PNG")


def draw_gear(draw: ImageDraw.ImageDraw, cx: int, cy: int, r_outer: float, r_inner: float, teeth: int, fill_col: tuple) -> None:
    pts = []
    for i in range(teeth * 2):
        ang = math.radians(i * (360.0 / (teeth * 2)))
        rr = r_outer if i % 2 == 0 else r_outer - 14.0
        pts.append((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr))
    draw.polygon(pts, fill=fill_col, outline=INK_DARK)
    draw.line(pts + [pts[0]], fill=INK_DARK, width=3)
    draw.ellipse([cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner], fill=(214, 190, 148, 255), outline=INK_DARK, width=3)
    for k in range(4):
        a = math.radians(k * 90 + 45)
        draw.line([(cx + math.cos(a) * 14, cy + math.sin(a) * 14),
                   (cx + math.cos(a) * r_inner, cy + math.sin(a) * r_inner)], fill=INK_DARK, width=5)
    draw.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=GOLD_BRIGHT, outline=INK_DARK, width=3)


def generate_painting_settings() -> None:
    """3. painting_settings.png — CÀI ĐẶT (Antique clockwork gears & occult compass)."""
    img = make_parchment_canvas(303)
    add_radial_glow(img, (256, 224), 140, AMBER_GLOW)
    draw = ImageDraw.Draw(img, "RGBA")

    # Interlocking antique bronze clockwork gears
    draw_gear(draw, 186, 178, 72, 40, 12, (164, 118, 52, 255))
    draw_gear(draw, 326, 268, 64, 34, 10, (124, 86, 44, 255))
    draw_gear(draw, 256, 228, 92, 58, 16, (196, 148, 64, 255))

    # Mystical 4-point compass rose overlaid on central gear
    cx, cy = 256, 228
    draw.ellipse([cx - 64, cy - 64, cx + 64, cy + 64], fill=(42, 30, 26, 240), outline=GOLD_BRIGHT, width=3)
    for deg, col in ((0, GOLD_BRIGHT), (90, GOLD_BRIGHT), (180, GOLD_BRIGHT), (270, CRIMSON_GLOW)):
        ang = math.radians(deg)
        a_l = math.radians(deg - 24)
        a_r = math.radians(deg + 24)
        needle = [
            (cx, cy),
            (cx + math.cos(a_l) * 18, cy + math.sin(a_l) * 18),
            (cx + math.cos(ang) * 58, cy + math.sin(ang) * 58),
            (cx + math.cos(a_r) * 18, cy + math.sin(a_r) * 18),
        ]
        draw.polygon(needle, fill=col, outline=INK_DARK)
    draw.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=GOLD_BRIGHT, outline=INK_DARK, width=2)

    draw_title_banner(img, "CÀI ĐẶT", "CHUỘT • ÂM LƯỢNG • HIỂN THỊ")
    img.save(os.path.join(OUT_DIR, "painting_settings.png"), "PNG")


def generate_painting_doors() -> None:
    """4. painting_doors.png — 10 CÁNH CỬA (Gothic pointed archway opening into radiant Qliphoth light)."""
    img = make_parchment_canvas(404)
    add_radial_glow(img, (256, 225), 165, CRIMSON_GLOW)
    draw = ImageDraw.Draw(img, "RGBA")

    # Pointed Gothic stone arch frame
    arch_outer = [(132, 386), (132, 200), (156, 134), (206, 88), (256, 68), (306, 88), (356, 134), (380, 200), (380, 386)]
    arch_inner = [(164, 386), (164, 210), (184, 154), (220, 118), (256, 102), (292, 118), (328, 154), (348, 210), (348, 386)]
    draw.polygon(arch_outer, fill=(64, 52, 48, 255), outline=INK_DARK)
    draw.line(arch_outer + [arch_outer[0]], fill=INK_DARK, width=4)
    draw.polygon(arch_inner, fill=(32, 14, 22, 255), outline=GOLD_BRIGHT)

    # Radiant Qliphoth rays pouring out of the open archway
    cx, cy = 256, 240
    for deg in range(-75, 80, 15):
        ang = math.radians(deg - 90)
        draw.line([(cx, cy), (cx + math.cos(ang) * 125, cy + math.sin(ang) * 125)], fill=AMBER_GLOW, width=3)

    # 10 tiny Qliphoth tree glowing spheres inside the doorway
    tree_pts = [
        (256, 136), (228, 164), (284, 164), (256, 194),
        (224, 224), (288, 224), (256, 252), (232, 282), (280, 282), (256, 316)
    ]
    edges = [(0, 1), (0, 2), (1, 2), (1, 3), (2, 3), (3, 4), (3, 5), (4, 6), (5, 6), (6, 7), (6, 8), (7, 9), (8, 9)]
    for a, b in edges:
        draw.line([tree_pts[a], tree_pts[b]], fill=GOLD_DEEP, width=2)
    for px, py in tree_pts:
        draw.ellipse([px - 7, py - 7, px + 7, py + 7], fill=CRIMSON_GLOW, outline=GOLD_BRIGHT, width=2)

    # Two slightly ajar iron-bound oak door leaves flanking the inner arch
    draw.polygon([(164, 386), (164, 210), (206, 226), (206, 386)], fill=(78, 44, 30, 255), outline=INK_DARK)
    draw.polygon([(348, 386), (348, 210), (306, 226), (306, 386)], fill=(78, 44, 30, 255), outline=INK_DARK)
    draw.ellipse([192, 302, 202, 312], fill=GOLD_BRIGHT, outline=INK_DARK, width=2)
    draw.ellipse([310, 302, 320, 312], fill=GOLD_BRIGHT, outline=INK_DARK, width=2)

    # Stone threshold steps
    draw.rectangle([118, 376, 394, 394], fill=(92, 76, 64, 255), outline=INK_DARK, width=3)

    draw_title_banner(img, "10 CÁNH CỬA", "THỬ THÁCH TẦNG QLIPHOTH")
    img.save(os.path.join(OUT_DIR, "painting_doors.png"), "PNG")


def generate_painting_quit() -> None:
    """5. painting_quit.png — THOÁT GAME (Snuffed candle with curling smoke & closed Gothic door)."""
    img = make_parchment_canvas(505)
    add_radial_glow(img, (256, 210), 120, (128, 124, 146, 170))
    draw = ImageDraw.Draw(img, "RGBA")

    # Closed arched wooden tavern door in background
    door_pts = [(154, 386), (154, 176), (186, 114), (256, 86), (326, 114), (358, 176), (358, 386)]
    draw.polygon(door_pts, fill=(84, 58, 42, 255), outline=INK_DARK)
    draw.line(door_pts + [door_pts[0]], fill=INK_DARK, width=4)
    for vx in (196, 236, 276, 316):
        draw.line([(vx, 128), (vx, 384)], fill=INK_DARK, width=2)
    # Iron hinges & ring latch
    draw.rectangle([156, 206, 214, 218], fill=INK_DARK)
    draw.rectangle([156, 312, 214, 324], fill=INK_DARK)
    draw.ellipse([314, 258, 338, 282], outline=GOLD_BRIGHT, width=4)

    # Ornate bronze candlestick & snuffed wax candle in foreground
    draw.polygon([(204, 388), (308, 388), (288, 368), (224, 368)], fill=GOLD_DEEP, outline=INK_DARK)
    draw.rectangle([232, 248, 280, 368], fill=(236, 224, 198, 255), outline=INK_DARK, width=3)
    # Melted wax drips
    draw.ellipse([234, 242, 278, 258], fill=(242, 232, 208, 255), outline=INK_DARK, width=2)
    draw.rounded_rectangle([240, 252, 250, 294], radius=4, fill=(232, 218, 190, 255), outline=INK_MID, width=1)
    draw.rounded_rectangle([264, 252, 274, 282], radius=4, fill=(232, 218, 190, 255), outline=INK_MID, width=1)

    # Glowing ember tip on snuffed black wick
    draw.line([(256, 248), (258, 230)], fill=INK_DARK, width=4)
    draw.ellipse([253, 226, 263, 236], fill=CRIMSON_GLOW, outline=GOLD_BRIGHT, width=1)

    # Curling ribbon of silver-grey smoke drifting upward
    smoke_pts = []
    for step in range(36):
        t = step / 35.0
        sy = 224 - t * 142
        sx = 258 + math.sin(t * 7.2) * (12.0 + t * 22.0)
        smoke_pts.append((sx, sy))
    for i in range(len(smoke_pts) - 1):
        t = i / float(len(smoke_pts))
        w = max(2, int(9 - t * 6))
        a = int(190 * (1.0 - t * 0.72))
        draw.line([smoke_pts[i], smoke_pts[i + 1]], fill=(185, 178, 168, a), width=w)
        draw.line([(smoke_pts[i][0] + 4, smoke_pts[i][1]), (smoke_pts[i + 1][0] + 4, smoke_pts[i + 1][1])], fill=(64, 52, 48, a // 2), width=max(1, w // 2))

    draw_title_banner(img, "THOÁT GAME", "RỜI KHỎI QUÁN RƯỢU")
    img.save(os.path.join(OUT_DIR, "painting_quit.png"), "PNG")


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    generate_painting_deck()
    generate_painting_tutorial()
    generate_painting_settings()
    generate_painting_doors()
    generate_painting_quit()
    print(f"[DONE] Generated 5 antique 512x512 paintings in {OUT_DIR}")
