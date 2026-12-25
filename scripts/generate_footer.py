"""
Generate the Cinematic Animated Skyline Footer (Phase 6).

Outputs:
  - assets/footer/footer-skyline.gif (1280x240, 5.0s @ 12 FPS)
  - assets/footer/footer-skyline.png (1280x240 static keyframe)
  - assets/footer/preview.mp4        (local preview)
"""

from __future__ import annotations

import math
import random
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDTH = 1280
HEIGHT = 240
FPS = 12
N_FRAMES = 60

DEEP_CHARCOAL = (11, 13, 20)
MIDNIGHT_PURPLE = (24, 19, 43)
ELECTRIC_PURPLE = (168, 85, 247)
WARM_AMBER = (245, 158, 11)
EMERALD = (52, 211, 153)
SOFT_WHITE = (241, 245, 249)

ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT_DIR / "assets" / "footer"


def load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    for p in (Path("C:/Windows/Fonts") / name, Path("C:/Windows/Fonts/consola.ttf")):
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


FONT_H1 = load_font("bahnschrift.ttf", 30)
FONT_SUB = load_font("consolab.ttf", 14)

RNG = random.Random(20260606)
BUILDINGS = [
    (x, RNG.randint(70, 145), RNG.randint(36, 62))
    for x in range(10, WIDTH - 20, 52)
]
LIGHTS = [
    (bx + RNG.randint(6, bw - 8), HEIGHT - RNG.randint(14, bh - 12), RNG.choice([ELECTRIC_PURPLE, EMERALD, WARM_AMBER]), RNG.uniform(0, 2 * math.pi))
    for bx, bh, bw in BUILDINGS
    for _ in range(4)
]


def render_footer_frame(i: int, n_frames: int) -> Image.Image:
    t = i / float(n_frames)
    img = Image.new("RGBA", (WIDTH, HEIGHT), (*DEEP_CHARCOAL, 255))
    d = ImageDraw.Draw(img)

    # Skyline silhouette
    for bx, bh, bw in BUILDINGS:
        d.rectangle([bx, HEIGHT - bh, bx + bw, HEIGHT], fill=(16, 15, 30, 255), outline=(42, 36, 72, 200))

    # Twinkling city lights
    for lx, ly, col, ph in LIGHTS:
        a = int(65 + 170 * (0.5 + 0.5 * math.sin(2 * math.pi * t * 2 + ph)))
        d.rectangle([lx, ly, lx + 2, ly + 2], fill=(*col, a))

    # Flowing energy trail across horizon
    tx = int(t * (WIDTH - 90))
    d.line([(0, HEIGHT - 28), (WIDTH, HEIGHT - 28)], fill=(*ELECTRIC_PURPLE, 75), width=1)
    d.line([(tx, HEIGHT - 28), (tx + 90, HEIGHT - 28)], fill=(*EMERALD, 240), width=2)

    # Typography scrim & text
    d.rounded_rectangle([310, 34, 970, 134], radius=10, fill=(11, 13, 20, 215), outline=(*ELECTRIC_PURPLE, 150))
    t1 = "STILL BUILDING THE FUTURE..."
    t2 = "ARYAN KUMAR"
    w1 = d.textlength(t1, font=FONT_SUB)
    w2 = d.textlength(t2, font=FONT_H1)
    d.text(((WIDTH - w1) / 2, 52), t1, font=FONT_SUB, fill=(*EMERALD, 245))
    d.text(((WIDTH - w2) / 2, 78), t2, font=FONT_H1, fill=(*SOFT_WHITE, 255))

    return img.convert("RGB")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_gif = OUT_DIR / "footer-skyline.gif"
    out_png = OUT_DIR / "footer-skyline.png"
    out_mp4 = OUT_DIR / "preview.mp4"

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for i in range(N_FRAMES):
            rgb = render_footer_frame(i, N_FRAMES)
            rgb.save(tmp_path / f"frame_{i:04d}.png", optimize=False)
            if i == 20:
                rgb.save(out_png, optimize=True)
        pattern = str(tmp_path / "frame_%04d.png")
        subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", pattern, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", str(out_mp4)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        pal = tmp_path / "palette.png"
        subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", pattern, "-vf", "palettegen=max_colors=96:stats_mode=diff", str(pal)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", pattern, "-i", str(pal), "-lavfi", "paletteuse=dither=none:diff_mode=rectangle", "-loop", "0", str(out_gif)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    print(f"Built footer-skyline.gif: {out_gif.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
