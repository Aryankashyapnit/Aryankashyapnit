"""
Generate lightweight animated circuit section dividers (Phase 6).

Outputs:
  - assets/dividers/circuit-divider.gif (1280x28, 3.0s @ 12 FPS)
"""

from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

WIDTH = 1280
HEIGHT = 28
FPS = 12
N_FRAMES = 36

DEEP_CHARCOAL = (11, 13, 20)
ELECTRIC_PURPLE = (168, 85, 247)
WARM_AMBER = (245, 158, 11)
EMERALD = (52, 211, 153)

ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT_DIR / "assets" / "dividers"


def render_divider_frame(i: int, n_frames: int) -> Image.Image:
    t = i / float(n_frames)
    img = Image.new("RGBA", (WIDTH, HEIGHT), (*DEEP_CHARCOAL, 255))
    d = ImageDraw.Draw(img)

    # Center circuit line + energy wave
    d.line([(20, 14), (WIDTH - 20, 14)], fill=(52, 42, 88, 220), width=1)
    # Travelling purple & amber pulses
    px1 = 20 + int(t * (WIDTH - 80))
    px2 = (WIDTH - 60) - int(t * (WIDTH - 80))
    d.line([(px1, 14), (px1 + 44, 14)], fill=(*ELECTRIC_PURPLE, 245), width=2)
    d.line([(px2, 14), (px2 + 32, 14)], fill=(*WARM_AMBER, 245), width=2)
    # Center node
    cx = WIDTH // 2
    pulse = int(160 + 95 * math.sin(2 * math.pi * t * 2))
    d.ellipse([cx - 5, 9, cx + 5, 19], fill=(*EMERALD, pulse))
    return img.convert("RGB")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_gif = OUT_DIR / "circuit-divider.gif"
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for i in range(N_FRAMES):
            render_divider_frame(i, N_FRAMES).save(tmp_path / f"frame_{i:04d}.png", optimize=False)
        pattern = str(tmp_path / "frame_%04d.png")
        pal = tmp_path / "palette.png"
        subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", pattern, "-vf", "palettegen=max_colors=64:stats_mode=diff", str(pal)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", pattern, "-i", str(pal), "-lavfi", "paletteuse=dither=none:diff_mode=rectangle", "-loop", "0", str(out_gif)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    print(f"Built circuit-divider.gif: {out_gif.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
