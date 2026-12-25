"""
Generate the Animated Isometric 3D Contribution City from real GitHub calendar data.

Outputs:
  - assets/contributions/contribution-city.gif (1280x420, 5.0s @ 12 FPS)
  - assets/contributions/contribution-city.png (1280x420 static keyframe)
  - assets/contributions/preview.mp4           (local preview)
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDTH = 1280
HEIGHT = 420
FPS = 12
N_FRAMES = 60  # 5.0s @ 12 FPS

DEEP_CHARCOAL = (11, 13, 20)
MIDNIGHT_PURPLE = (24, 19, 43)
ELECTRIC_PURPLE = (168, 85, 247)
WARM_AMBER = (245, 158, 11)
EMERALD = (52, 211, 153)
SOFT_WHITE = (241, 245, 249)
SLATE_TEXT = (190, 202, 222)

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT_DIR / "assets" / "analytics" / "github_data.json"
OUT_DIR = ROOT_DIR / "assets" / "contributions"


def load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    is_mono = "consola" in name.lower()
    linux_fallback = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
        if is_mono
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    )
    for p in (
        Path("C:/Windows/Fonts") / name,
        Path("C:/Windows/Fonts/consola.ttf"),
        Path(linux_fallback),
    ):
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default(size=size)


FONT_H1 = load_font("bahnschrift.ttf", 26)
FONT_SUB = load_font("segoeui.ttf", 12)
FONT_MONO_SM = load_font("consola.ttf", 10)


def draw_iso_building(
    d: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    hw: int,
    hh: int,
    bh: int,
    count: int,
    highlight: bool,
) -> None:
    """Draw a crisp isometric building column whose height reflects contribution count."""
    top_y = cy - bh
    if count == 0:
        d.polygon(
            [(cx, cy - hh), (cx + hw, cy), (cx, cy + hh), (cx - hw, cy)],
            fill=(20, 23, 36, 255),
            outline=(42, 46, 70, 255),
        )
        return

    top_col = EMERALD if highlight else ELECTRIC_PURPLE
    left_col = (26, 22, 52) if not highlight else (24, 62, 56)
    right_col = (18, 16, 38) if not highlight else (18, 46, 44)

    # Left face
    d.polygon(
        [(cx - hw, top_y), (cx, top_y + hh), (cx, cy + hh), (cx - hw, cy)],
        fill=(*left_col, 255),
        outline=(*top_col, 130),
    )
    # Right face
    d.polygon(
        [(cx, top_y + hh), (cx + hw, top_y), (cx + hw, cy), (cx, cy + hh)],
        fill=(*right_col, 255),
        outline=(*top_col, 130),
    )
    # Roof
    d.polygon(
        [(cx, top_y - hh), (cx + hw, top_y), (cx, top_y + hh), (cx - hw, top_y)],
        fill=(*top_col, 235),
        outline=(*SOFT_WHITE, 180),
    )
    # Illuminated window dots along height
    if bh >= 16:
        win_col = WARM_AMBER if highlight else EMERALD
        for wy in range(top_y + hh + 5, cy, 8):
            d.point((cx - hw // 2, wy), fill=(*win_col, 230))
            d.point((cx + hw // 2, wy), fill=(*ELECTRIC_PURPLE, 220))


def render_city_frame(i: int, n_frames: int, weeks: list[dict], period: str) -> Image.Image:
    t = i / float(n_frames)
    img = Image.new("RGBA", (WIDTH, HEIGHT), (*DEEP_CHARCOAL, 255))
    d = ImageDraw.Draw(img)

    # Header
    d.text((28, 18), "3D CONTRIBUTION CITY", font=FONT_H1, fill=(*SOFT_WHITE, 255))
    d.text((28, 48), f"Isometric skyline generated from real daily GitHub contributions ({period})", font=FONT_SUB, fill=(*EMERALD, 235))

    max_count = max(
        1,
        max(day["contributionCount"] for w in weeks for day in w["contributionDays"]),
    )

    # Subtle vertical camera bob (2px) and sweeping highlight wave across weeks
    bob_y = int(round(2.0 * math.sin(2 * math.pi * t)))
    wave_w = int(t * len(weeks)) % len(weeks)

    origin_x = 185
    origin_y = 248 + bob_y
    hw, hh = 9, 5

    # Draw back-to-front (week 0..N, day 0..6)
    for wi, week in enumerate(weeks):
        is_wave = abs(wi - wave_w) <= 1
        for di, day in enumerate(week["contributionDays"]):
            cnt = day["contributionCount"]
            bh = 0 if cnt == 0 else max(8, int((cnt / max_count) * 92))
            ix = origin_x + wi * 16 + di * 10
            iy = origin_y - wi * 2 + di * 12
            draw_iso_building(d, ix, iy, hw, hh, bh, cnt, is_wave and cnt > 0)

    # Legend
    d.rounded_rectangle([28, 370, 620, 404], radius=6, fill=(*MIDNIGHT_PURPLE, 220), outline=(*ELECTRIC_PURPLE, 130))
    d.text((42, 381), f"LEGEND: Flat pad = 0 contribs  |  Tower height = 1 to {max_count} daily contribs", font=FONT_MONO_SM, fill=(*SLATE_TEXT, 235))

    return img.convert("RGB")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    weeks = data.get("calendar_weeks", [])
    if not weeks:
        print("Error: contribution calendar unavailable; refusing to fabricate city.", file=sys.stderr)
        sys.exit(1)

    out_gif = OUT_DIR / "contribution-city.gif"
    out_png = OUT_DIR / "contribution-city.png"
    out_mp4 = OUT_DIR / "preview.mp4"

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for i in range(N_FRAMES):
            rgb = render_city_frame(i, N_FRAMES, weeks, data.get("period", ""))
            rgb.save(tmp_path / f"frame_{i:04d}.png", optimize=False)
            if i == 15:
                rgb.save(out_png, optimize=True)

        pattern = str(tmp_path / "frame_%04d.png")
        subprocess.run(
            ["ffmpeg", "-y", "-framerate", str(FPS), "-i", pattern, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", str(out_mp4)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        pal = tmp_path / "palette.png"
        subprocess.run(
            ["ffmpeg", "-y", "-framerate", str(FPS), "-i", pattern, "-vf", "palettegen=max_colors=128:stats_mode=diff", str(pal)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        subprocess.run(
            ["ffmpeg", "-y", "-framerate", str(FPS), "-i", pattern, "-i", str(pal), "-lavfi", "paletteuse=dither=none:diff_mode=rectangle", "-loop", "0", str(out_gif)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )

    print(f"Built contribution-city.gif: {out_gif.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
