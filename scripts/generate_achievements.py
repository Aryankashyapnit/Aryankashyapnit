"""
Generate the Animated Achievement Vault & Leadership Showcase (Phase 5).

Outputs:
  - assets/achievements/achievement-vault.gif/.png  (1280x440)
  - assets/achievements/chess.gif/.png              (620x320)
  - assets/achievements/leadership.gif/.png         (620x320)
  - assets/achievements/entrepreneurship.gif/.png   (620x320)
  - assets/achievements/education.gif/.png          (620x320)
  - assets/achievements/preview/*.mp4               (local previews)
"""

from __future__ import annotations

import math
import random
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------------------------------------------------------------------------
# Configuration & Palette
# ---------------------------------------------------------------------------
FPS = 12
N_FRAMES = 72  # 6.0s @ 12 FPS -> seamless infinite loop

DEEP_CHARCOAL = (11, 13, 20)      # #0B0D14
MIDNIGHT_PURPLE = (24, 19, 43)    # #18132B
PANEL_DARK = (15, 17, 29)
ELECTRIC_PURPLE = (168, 85, 247)  # #A855F7
WARM_AMBER = (245, 158, 11)       # #F59E0B
GOLD = (251, 191, 36)             # #FBBF24
GOLD_DARK = (180, 120, 16)
EMERALD = (52, 211, 153)          # #34D399
SOFT_WHITE = (241, 245, 249)
SLATE_TEXT = (195, 206, 224)

ROOT_DIR = Path(__file__).resolve().parent.parent
ACH_DIR = ROOT_DIR / "assets" / "achievements"
PREVIEW_DIR = ACH_DIR / "preview"


def load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    for path in (
        Path("C:/Windows/Fonts") / name,
        Path("C:/Windows/Fonts/segoeui.ttf"),
        Path("C:/Windows/Fonts/consola.ttf"),
    ):
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


FONT_H1 = load_font("bahnschrift.ttf", 34)
FONT_H2 = load_font("bahnschrift.ttf", 22)
FONT_H3 = load_font("bahnschrift.ttf", 18)
FONT_SUB = load_font("segoeui.ttf", 14)
FONT_MONO = load_font("consola.ttf", 11)
FONT_MONO_B = load_font("consolab.ttf", 11)
FONT_MONO_SM = load_font("consola.ttf", 10)

RNG = random.Random(20260505)
VAULT_PARTICLES = [
    (RNG.randint(40, 1240), RNG.randint(80, 400), RNG.choice([GOLD, ELECTRIC_PURPLE, EMERALD]), RNG.uniform(0, 2 * math.pi))
    for _ in range(32)
]


def encode_gif_and_mp4(frames_dir: Path, out_gif: Path, out_mp4: Path, max_mb: float) -> None:
    pattern = str(frames_dir / "frame_%04d.png")
    subprocess.run(
        [
            "ffmpeg", "-y", "-framerate", str(FPS), "-i", pattern,
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", str(out_mp4),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    pal = frames_dir / "palette.png"
    for max_colors in (128, 96, 72, 56):
        subprocess.run(
            ["ffmpeg", "-y", "-framerate", str(FPS), "-i", pattern, "-vf", f"palettegen=max_colors={max_colors}:stats_mode=diff", str(pal)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        subprocess.run(
            ["ffmpeg", "-y", "-framerate", str(FPS), "-i", pattern, "-i", str(pal), "-lavfi", "paletteuse=dither=none:diff_mode=rectangle", "-loop", "0", str(out_gif)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        if out_gif.stat().st_size / (1024 * 1024) <= max_mb:
            break


def draw_trophy(d: ImageDraw.ImageDraw, cx: int, cy: int, scale: float = 1.0, glow_a: int = 255) -> None:
    """Draw a detailed golden trophy silhouette."""
    s = scale
    # Cup body
    cup = [
        (cx - int(22 * s), cy - int(26 * s)),
        (cx + int(22 * s), cy - int(26 * s)),
        (cx + int(14 * s), cy + int(4 * s)),
        (cx - int(14 * s), cy + int(4 * s)),
    ]
    d.polygon(cup, fill=(*GOLD, glow_a), outline=(*SOFT_WHITE, 220))
    # Handles
    d.arc([cx - int(32 * s), cy - int(22 * s), cx - int(14 * s), cy - int(2 * s)], start=90, end=270, fill=(*WARM_AMBER, glow_a), width=2)
    d.arc([cx + int(14 * s), cy - int(22 * s), cx + int(32 * s), cy - int(2 * s)], start=270, end=90, fill=(*WARM_AMBER, glow_a), width=2)
    # Stem & base
    d.rectangle([cx - int(4 * s), cy + int(4 * s), cx + int(4 * s), cy + int(18 * s)], fill=(*GOLD_DARK, glow_a))
    d.polygon([
        (cx - int(16 * s), cy + int(18 * s)),
        (cx + int(16 * s), cy + int(18 * s)),
        (cx + int(20 * s), cy + int(26 * s)),
        (cx - int(20 * s), cy + int(26 * s)),
    ], fill=(*WARM_AMBER, glow_a), outline=(*GOLD, glow_a))


# ---------------------------------------------------------------------------
# 1. Main Achievement Vault (1280 x 440)
# ---------------------------------------------------------------------------
def build_vault_static() -> Image.Image:
    w, h = 1280, 440
    img = Image.new("RGBA", (w, h), (*DEEP_CHARCOAL, 255))
    d = ImageDraw.Draw(img)

    # Perspective circuit floor (bottom 150px)
    horizon_y = 295
    for gx in range(-400, w + 401, 80):
        d.line([(w // 2 + (gx - w // 2) // 4, horizon_y), (gx, h)], fill=(45, 36, 82, 130), width=1)
    for gy in (315, 340, 372, 410):
        d.line([(0, gy), (w, gy)], fill=(45, 36, 82, 130), width=1)

    # Ambient golden + purple vault glow
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([440, 120, 840, 360], fill=(*MIDNIGHT_PURPLE, 200))
    gd.ellipse([540, 165, 740, 295], fill=(*GOLD, 38))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=30))
    img = Image.alpha_composite(img, glow)
    d = ImageDraw.Draw(img)

    # Title & Subtitle
    title = "ACHIEVEMENT VAULT"
    sub = "Beyond the code — leadership, strategy and innovation."
    tw = d.textlength(title, font=FONT_H1)
    sw = d.textlength(sub, font=FONT_SUB)
    d.text(((w - tw) / 2, 18), title, font=FONT_H1, fill=(*SOFT_WHITE, 255))
    d.text(((w - sw) / 2, 58), sub, font=FONT_SUB, fill=(*GOLD, 240))
    d.line([((w - 280) / 2, 82), ((w + 280) / 2, 82)], fill=(*ELECTRIC_PURPLE, 150), width=2)

    return img


def render_vault(i: int, n_frames: int, static_bg: Image.Image) -> Image.Image:
    w, h = 1280, 440
    t = i / float(n_frames)
    img = static_bg.copy()
    d = ImageDraw.Draw(img)

    # Twinkling light particles
    for px, py, col, ph in VAULT_PARTICLES:
        a = int(75 + 145 * (0.5 + 0.5 * math.sin(2 * math.pi * t * 2 + ph)))
        d.ellipse([px, py, px + 2, py + 2], fill=(*col, a))

    # Central floating golden trophy + rotating energy rings
    cx, cy = 640, 215
    float_y = int(round(6 * math.sin(2 * math.pi * t)))
    for rad, cycles, col in [(72, 1, GOLD), (56, -2, ELECTRIC_PURPLE)]:
        base = (t * 360 * cycles) % 360
        for s in range(4):
            a0 = base + s * 90
            d.arc([cx - rad, cy - rad + float_y, cx + rad, cy + rad + float_y], start=a0, end=a0 + 48, fill=(*col, 195), width=2)

    draw_trophy(d, cx, cy + float_y, scale=1.25)

    # Central holographic pedestal
    d.ellipse([cx - 64, 304, cx + 64, 326], fill=(*MIDNIGHT_PURPLE, 235), outline=(*GOLD, 210), width=2)
    d.ellipse([cx - 44, 310, cx + 44, 322], outline=(*EMERALD, 180), width=1)

    # 4 Futuristic Glass Display Cases
    cases = [
        (72, 126, "CHESS CHAMPION", "1st Place • NIT Agartala", "Inter NIT Qualified", GOLD),
        (292, 152, "TECHNICAL LEAD", "Consulting Club", "NIT Agartala", ELECTRIC_PURPLE),
        (828, 152, "E-CELL MEMBER", "Entrepreneurship", "NIT Agartala", EMERALD),
        (1048, 126, "B.TECH CSE", "NIT Agartala", "Engineering Student", WARM_AMBER),
    ]
    active_c = int(t * 4) % 4
    for idx, (kx, ky, t1, t2, t3, col) in enumerate(cases):
        is_act = idx == active_c
        hover = int(round(3 * math.sin(2 * math.pi * t + idx * 1.4)))
        cy_box = ky + hover
        d.rounded_rectangle([kx, cy_box, kx + 165, cy_box + 106], radius=8, fill=(*MIDNIGHT_PURPLE, 200), outline=(*col, 245 if is_act else 130), width=2 if is_act else 1)
        d.line([(kx + 12, cy_box + 28), (kx + 153, cy_box + 28)], fill=(*col, 110), width=1)
        d.text((kx + 12, cy_box + 10), t1, font=FONT_MONO_B, fill=(*col, 255))
        d.text((kx + 12, cy_box + 40), t2, font=FONT_MONO_SM, fill=(*SOFT_WHITE, 235))
        d.text((kx + 12, cy_box + 58), t3, font=FONT_MONO_SM, fill=(*SLATE_TEXT, 220))
        # Pedestal beam down to floor
        d.line([(kx + 82, cy_box + 106), (kx + 82, 330)], fill=(*col, 80), width=2)
        d.ellipse([kx + 56, 326, kx + 108, 338], fill=(*MIDNIGHT_PURPLE, 220), outline=(*col, 160))

    return img.convert("RGB")


# ---------------------------------------------------------------------------
# 2. Chess Achievement Card (620 x 320)
# ---------------------------------------------------------------------------
def draw_chess_piece(d: ImageDraw.ImageDraw, kind: str, x: int, y: int, col: tuple[int, int, int]) -> None:
    if kind == "king":
        d.polygon([(x - 8, y + 12), (x + 8, y + 12), (x + 5, y - 6), (x - 5, y - 6)], fill=(*col, 255), outline=(*SOFT_WHITE, 200))
        d.line([(x, y - 14), (x, y - 6)], fill=(*GOLD, 255), width=2)
        d.line([(x - 4, y - 11), (x + 4, y - 11)], fill=(*GOLD, 255), width=2)
    elif kind == "queen":
        d.polygon([(x - 8, y + 12), (x + 8, y + 12), (x + 6, y - 4), (x, y - 12), (x - 6, y - 4)], fill=(*col, 255), outline=(*SOFT_WHITE, 200))
        d.ellipse([x - 2, y - 15, x + 2, y - 11], fill=(*GOLD, 255))
    elif kind == "knight":
        d.polygon([(x - 8, y + 12), (x + 8, y + 12), (x + 6, y - 4), (x + 1, y - 12), (x - 7, y - 6), (x - 3, y)], fill=(*col, 255), outline=(*GOLD, 230))


def render_chess(i: int, n_frames: int) -> Image.Image:
    w, h = 620, 320
    t = i / float(n_frames)
    img = Image.new("RGBA", (w, h), (*DEEP_CHARCOAL, 255))
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([8, 8, w - 8, h - 8], radius=8, fill=(*PANEL_DARK, 240), outline=(*GOLD, 180), width=2)

    # Left: 3D-perspective 4x4 chessboard section (x=30..270, y=95..275)
    ox, oy = 150, 210
    sq = 32
    for row in range(4):
        for col_i in range(4):
            # Isometric-like perspective trapezoid
            x_c = 44 + col_i * 46 + (3 - row) * 10
            y_c = 115 + row * 36
            c = (44, 38, 72) if (row + col_i) % 2 == 0 else (20, 22, 34)
            d.polygon([(x_c, y_c), (x_c + 44, y_c), (x_c + 38, y_c + 34), (x_c - 6, y_c + 34)], fill=(*c, 255), outline=(*ELECTRIC_PURPLE, 90))

    # King & Queen stationary
    draw_chess_piece(d, "king", 86, 128, ELECTRIC_PURPLE)
    draw_chess_piece(d, "queen", 132, 128, EMERALD)

    # Knight performing a legal L-move: (col=1, row=3) -> (col=2, row=1)
    move_f = min(1.0, max(0.0, (t - 0.15) / 0.45)) if t < 0.75 else max(0.0, 1.0 - (t - 0.75) / 0.25)
    kx0, ky0 = 90, 232
    kx1, ky1 = 156, 162
    kx = int(kx0 + (kx1 - kx0) * move_f)
    ky = int(ky0 + (ky1 - ky0) * move_f - 18 * math.sin(math.pi * move_f))
    if 0.05 < move_f < 0.95:
        d.line([(kx0, ky0), (kx1, ky1)], fill=(*GOLD, 150), width=2)
    draw_chess_piece(d, "knight", kx, ky, GOLD)

    # Right: Trophy & Achievement Text
    draw_trophy(d, 445, 76, scale=0.95, glow_a=int(190 + 65 * math.sin(2 * math.pi * t * 2)))
    d.text((312, 134), "CHESS CHAMPION", font=FONT_H2, fill=(*GOLD, 255))
    d.text((312, 164), "First Place — NIT Agartala", font=FONT_SUB, fill=(*SOFT_WHITE, 245))
    d.line([(312, 196), (582, 196)], fill=(*ELECTRIC_PURPLE, 120), width=1)
    d.text((312, 212), "INTER NIT CHESS", font=FONT_H3, fill=(*EMERALD, 255))
    d.text((312, 238), "Qualified to Participate", font=FONT_SUB, fill=(*SLATE_TEXT, 235))

    return img.convert("RGB")


# ---------------------------------------------------------------------------
# 3. Technical Leadership Card (620 x 320)
# ---------------------------------------------------------------------------
def render_leadership(i: int, n_frames: int) -> Image.Image:
    w, h = 620, 320
    t = i / float(n_frames)
    img = Image.new("RGBA", (w, h), (*DEEP_CHARCOAL, 255))
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([8, 8, w - 8, h - 8], radius=8, fill=(*PANEL_DARK, 240), outline=(*ELECTRIC_PURPLE, 180), width=2)
    d.text((26, 22), "TECHNICAL LEAD", font=FONT_H2, fill=(*SOFT_WHITE, 255))
    d.text((26, 50), "Consulting Club — NIT Agartala", font=FONT_SUB, fill=(*ELECTRIC_PURPLE, 245))

    # Connected workstations & central architecture hub
    hub = (310, 184)
    nodes = [(115, 132, "ARCH"), (115, 242, "CODE"), (505, 132, "SYSTEMS"), (505, 242, "REVIEW")]
    for idx, (nx, ny, label) in enumerate(nodes):
        d.line([hub, (nx, ny)], fill=(*ELECTRIC_PURPLE, 120), width=2)
        pf = (t * 2 + idx * 0.25) % 1.0
        px = int(nx + (hub[0] - nx) * pf)
        py = int(ny + (hub[1] - ny) * pf)
        d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(*EMERALD, 255))
        d.rounded_rectangle([nx - 52, ny - 22, nx + 52, ny + 22], radius=6, fill=(*MIDNIGHT_PURPLE, 235), outline=(*EMERALD, 175))
        lw = d.textlength(label, font=FONT_MONO_B)
        d.text((int(nx - lw / 2), ny - 7), label, font=FONT_MONO_B, fill=(*SOFT_WHITE, 240))

    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t * 2)
    d.ellipse([hub[0] - 34, hub[1] - 34, hub[0] + 34, hub[1] + 34], fill=(*MIDNIGHT_PURPLE, 250), outline=(*WARM_AMBER, int(170 + 80 * pulse)), width=2)
    d.text((hub[0] - 18, hub[1] - 7), "LEAD", font=FONT_MONO_B, fill=(*WARM_AMBER, 255))
    return img.convert("RGB")


# ---------------------------------------------------------------------------
# 4. Entrepreneurship & Innovation Card (620 x 320)
# ---------------------------------------------------------------------------
def render_entrepreneurship(i: int, n_frames: int) -> Image.Image:
    w, h = 620, 320
    t = i / float(n_frames)
    img = Image.new("RGBA", (w, h), (*DEEP_CHARCOAL, 255))
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([8, 8, w - 8, h - 8], radius=8, fill=(*PANEL_DARK, 240), outline=(*EMERALD, 180), width=2)
    d.text((26, 22), "ENTREPRENEURSHIP & INNOVATION", font=FONT_H2, fill=(*SOFT_WHITE, 255))
    d.text((26, 50), "E-Cell — NIT Agartala", font=FONT_SUB, fill=(*EMERALD, 245))

    # Concept -> Prototype -> Launch pipeline
    # 1. Illuminated Idea Bulb
    bx, by = 112, 178
    glow_a = int(140 + 115 * (0.5 + 0.5 * math.sin(2 * math.pi * t * 2)))
    d.ellipse([bx - 24, by - 28, bx + 24, by + 20], fill=(*MIDNIGHT_PURPLE, 235), outline=(*GOLD, glow_a), width=2)
    d.rectangle([bx - 9, by + 20, bx + 9, by + 30], fill=(*SLATE_TEXT, 220))
    d.text((bx - 16, by - 10), "IDEA", font=FONT_MONO_B, fill=(*GOLD, glow_a))

    # 2. Product Prototype wireframe
    px, py = 310, 178
    d.rounded_rectangle([px - 46, py - 32, px + 46, py + 32], radius=6, fill=(*MIDNIGHT_PURPLE, 235), outline=(*ELECTRIC_PURPLE, 210), width=2)
    d.text((px - 32, py - 8), "PROTOTYPE", font=FONT_MONO_B, fill=(*SOFT_WHITE, 240))

    # 3. Subtle Rocket Launch visualization
    rx = 508
    ry = 186 - int(22 * ((0.5 + 0.5 * math.sin(2 * math.pi * t - math.pi / 2))))
    d.polygon([(rx, ry - 26), (rx + 12, ry + 8), (rx - 12, ry + 8)], fill=(*EMERALD, 245), outline=(*SOFT_WHITE, 210))
    d.polygon([(rx - 5, ry + 8), (rx + 5, ry + 8), (rx, ry + 22 + int(6 * math.sin(2 * math.pi * t * 4)))], fill=(*WARM_AMBER, 240))
    d.text((rx - 22, 246), "LAUNCH", font=FONT_MONO_B, fill=(*EMERALD, 235))

    # Circuit connections & pulses
    d.line([(bx + 24, by), (px - 46, py)], fill=(*ELECTRIC_PURPLE, 140), width=2)
    d.line([(px + 46, py), (rx - 18, 178)], fill=(*EMERALD, 140), width=2)
    p1 = int((bx + 24) + ((t * 2) % 1.0) * (px - 46 - (bx + 24)))
    p2 = int((px + 46) + ((t * 2) % 1.0) * (rx - 18 - (px + 46)))
    d.ellipse([p1 - 3, py - 3, p1 + 3, py + 3], fill=(*GOLD, 255))
    d.ellipse([p2 - 3, py - 3, p2 + 3, py + 3], fill=(*EMERALD, 255))
    return img.convert("RGB")


# ---------------------------------------------------------------------------
# 5. Academic Identity Card (620 x 320)
# ---------------------------------------------------------------------------
def render_education(i: int, n_frames: int) -> Image.Image:
    w, h = 620, 320
    t = i / float(n_frames)
    img = Image.new("RGBA", (w, h), (*DEEP_CHARCOAL, 255))
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([8, 8, w - 8, h - 8], radius=8, fill=(*PANEL_DARK, 240), outline=(*WARM_AMBER, 175), width=2)
    d.text((26, 28), "NATIONAL INSTITUTE OF TECHNOLOGY", font=FONT_H2, fill=(*SOFT_WHITE, 255))
    d.text((26, 56), "AGARTALA", font=FONT_H2, fill=(*WARM_AMBER, 255))
    d.line([(26, 92), (594, 92)], fill=(*ELECTRIC_PURPLE, 120), width=1)

    d.rounded_rectangle([26, 114, 380, 224], radius=8, fill=(*MIDNIGHT_PURPLE, 220), outline=(*EMERALD, 160))
    d.text((44, 134), "B.Tech", font=FONT_H2, fill=(*EMERALD, 255))
    d.text((44, 168), "Computer Science and Engineering", font=FONT_SUB, fill=(*SOFT_WHITE, 245))

    # Animated engineering gear/atom emblem on right
    cx, cy = 500, 172
    ang0 = 2 * math.pi * t
    for k in range(6):
        a = ang0 + k * (math.pi / 3)
        x1 = int(cx + 26 * math.cos(a))
        y1 = int(cy + 26 * math.sin(a))
        d.line([(cx, cy), (x1, y1)], fill=(*ELECTRIC_PURPLE, 180), width=2)
        d.ellipse([x1 - 4, y1 - 4, x1 + 4, y1 + 4], fill=(*WARM_AMBER, 240))
    d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(*MIDNIGHT_PURPLE, 255), outline=(*EMERALD, 240), width=2)

    # Bottom circuit pulse
    px = 26 + int(t * 540)
    d.line([(26, 268), (594, 268)], fill=(*ELECTRIC_PURPLE, 80), width=2)
    d.line([(px, 268), (px + 28, 268)], fill=(*EMERALD, 245), width=2)
    return img.convert("RGB")


# ---------------------------------------------------------------------------
# Main Runner
# ---------------------------------------------------------------------------
def build_asset(slug: str, max_mb: float, render_fn) -> None:
    out_gif = ACH_DIR / f"{slug}.gif"
    out_png = ACH_DIR / f"{slug}.png"
    out_mp4 = PREVIEW_DIR / f"{slug}.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for i in range(N_FRAMES):
            rgb = render_fn(i, N_FRAMES)
            rgb.save(tmp_path / f"frame_{i:04d}.png", optimize=False)
            if i == 24:
                rgb.save(out_png, optimize=True)
        encode_gif_and_mp4(tmp_path, out_gif, out_mp4, max_mb=max_mb)
    print(f"Built {slug}.gif: {out_gif.stat().st_size / 1024:.1f} KB")


def main() -> None:
    ACH_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    vault_bg = build_vault_static()

    build_asset("achievement-vault", 0.35, lambda i, n: render_vault(i, n, vault_bg))
    build_asset("chess", 0.16, render_chess)
    build_asset("leadership", 0.16, render_leadership)
    build_asset("entrepreneurship", 0.16, render_entrepreneurship)
    build_asset("education", 0.16, render_education)


if __name__ == "__main__":
    main()
