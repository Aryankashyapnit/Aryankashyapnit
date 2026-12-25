"""
Generate the Animated GitHub Mission Control Dashboard & Language Distribution SVG.

Outputs:
  - assets/analytics/mission-control.gif        (1280x480, 5.0s @ 12 FPS)
  - assets/analytics/mission-control.png        (1280x480 static keyframe)
  - assets/analytics/language-distribution.svg  (lightweight animated SVG)
  - assets/analytics/preview.mp4                (local preview)
"""

from __future__ import annotations

import json
import math
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDTH = 1280
HEIGHT = 480
FPS = 12
N_FRAMES = 60  # 5.0s @ 12 FPS

DEEP_CHARCOAL = (11, 13, 20)      # #0B0D14
MIDNIGHT_PURPLE = (24, 19, 43)    # #18132B
PANEL_DARK = (15, 17, 29)
ELECTRIC_PURPLE = (168, 85, 247)  # #A855F7
WARM_AMBER = (245, 158, 11)       # #F59E0B
EMERALD = (52, 211, 153)          # #34D399
SOFT_WHITE = (241, 245, 249)
SLATE_TEXT = (190, 202, 222)

ROOT_DIR = Path(__file__).resolve().parent.parent
ANALYTICS_DIR = ROOT_DIR / "assets" / "analytics"
DATA_PATH = ANALYTICS_DIR / "github_data.json"


def load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    is_mono = "consola" in name.lower()
    linux_fallback = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
        if is_mono and "b." in name.lower()
        else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
        if is_mono
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    )
    for p in (
        Path("C:/Windows/Fonts") / name,
        Path("C:/Windows/Fonts/segoeui.ttf"),
        Path("C:/Windows/Fonts/consola.ttf"),
        Path(linux_fallback),
    ):
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default(size=size)


FONT_H1 = load_font("bahnschrift.ttf", 30)
FONT_NUM = load_font("bahnschrift.ttf", 28)
FONT_SUB = load_font("segoeui.ttf", 13)
FONT_MONO = load_font("consola.ttf", 11)
FONT_MONO_B = load_font("consolab.ttf", 11)
FONT_MONO_SM = load_font("consola.ttf", 10)


def hex_to_rgb(hx: str) -> tuple[int, int, int]:
    hx = hx.lstrip("#")
    if len(hx) != 6:
        return ELECTRIC_PURPLE
    return tuple(int(hx[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def generate_language_svg(data: dict, out_svg: Path) -> None:
    """Create a lightweight animated SVG for language byte distribution."""
    langs = data.get("languages", [])[:6]
    w, h = 1280, 240
    cx, cy, r = 170, 128, 66
    circumference = 2 * math.pi * r

    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" height="{h}">',
        '<defs>',
        '<style>',
        '  .title { font: 700 18px "Segoe UI", system-ui, sans-serif; fill: #F1F5F9; letter-spacing: 1px; }',
        '  .sub { font: 400 12px "Segoe UI", system-ui, sans-serif; fill: #34D399; }',
        '  .lbl { font: 600 12px Consolas, monospace; fill: #F1F5F9; }',
        '  .pct { font: 400 12px Consolas, monospace; fill: #CBD5E1; }',
        '  .note { font: 400 11px Consolas, monospace; fill: #94A3B8; }',
        '</style>',
        '</defs>',
        f'<rect width="{w}" height="{h}" rx="10" fill="#0B0D14" stroke="#A855F7" stroke-opacity="0.55" stroke-width="1.5"/>',
        '<text x="28" y="34" class="title">LANGUAGE DISTRIBUTION (MEASURED BYTES)</text>',
        f'<text x="28" y="54" class="sub">Scope: {data.get("public_repos", "N/A")} non-fork public repositories • Updated {data.get("fetched_at_utc", "N/A")}</text>',
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#18132B" stroke-width="22"/>',
    ]

    offset = 0.0
    for lang in langs:
        pct = lang["percentage"]
        seg = circumference * (pct / 100.0)
        col = lang.get("color") or "#A855F7"
        svg_parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{col}" stroke-width="22" '
            f'stroke-dasharray="{seg:.2f} {circumference:.2f}" stroke-dashoffset="{-offset:.2f}" '
            f'transform="rotate(-90 {cx} {cy})">'
            f'<animate attributeName="stroke-opacity" values="0.75;1;0.75" dur="4s" repeatCount="indefinite"/>'
            f'</circle>'
        )
        offset += seg

    svg_parts.append(f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" class="lbl">{len(data.get("languages", []))} LANGS</text>')

    # Horizontal bars on right
    bx0 = 330
    bar_max = 740
    for idx, lang in enumerate(langs):
        by = 78 + idx * 24
        pct = lang["percentage"]
        bw = max(4.0, bar_max * (pct / 100.0))
        col = lang.get("color") or "#A855F7"
        svg_parts.append(f'<text x="{bx0}" y="{by + 11}" class="lbl">{lang["name"]}</text>')
        svg_parts.append(f'<rect x="{bx0 + 110}" y="{by + 1}" width="{bar_max}" height="12" rx="4" fill="#18132B"/>')
        svg_parts.append(
            f'<rect x="{bx0 + 110}" y="{by + 1}" width="{bw:.1f}" height="12" rx="4" fill="{col}">'
            f'<animate attributeName="width" from="0" to="{bw:.1f}" dur="1.2s" fill="freeze"/>'
            f'</rect>'
        )
        svg_parts.append(f'<text x="{bx0 + 110 + bar_max + 14}" y="{by + 11}" class="pct">{pct:.2f}%</text>')

    svg_parts.append('<text x="28" y="226" class="note">Note: Measured from repository language bytes; not a proficiency score.</text>')
    svg_parts.append('</svg>')
    out_svg.write_text("\n".join(svg_parts), encoding="utf-8")


def render_mission_control_frame(i: int, n_frames: int, data: dict) -> Image.Image:
    t = i / float(n_frames)
    img = Image.new("RGBA", (WIDTH, HEIGHT), (*DEEP_CHARCOAL, 255))
    d = ImageDraw.Draw(img)

    # Background grid
    for x in range(0, WIDTH, 32):
        d.line([(x, 0), (x, HEIGHT)], fill=(20, 22, 36, 95), width=1)
    for y in range(0, HEIGHT, 32):
        d.line([(0, y), (WIDTH, y)], fill=(20, 22, 36, 95), width=1)

    d.rounded_rectangle([12, 10, WIDTH - 12, HEIGHT - 10], radius=10, fill=(*PANEL_DARK, 235), outline=(*ELECTRIC_PURPLE, 180), width=2)

    # Header
    d.text((32, 22), "GITHUB MISSION CONTROL", font=FONT_H1, fill=(*SOFT_WHITE, 255))
    d.text((32, 58), "Every contribution builds the future.", font=FONT_SUB, fill=(*EMERALD, 240))
    upd = data.get("fetched_at_utc", "unavailable")
    status = data.get("status", "unavailable").upper()
    d.text((920, 28), f"STATUS: {status}  |  UPDATED: {upd}", font=FONT_MONO_SM, fill=(*WARM_AMBER, 235))

    # Scanning header line
    sx = 32 + int(t * (WIDTH - 96))
    d.line([(32, 82), (WIDTH - 32, 82)], fill=(*ELECTRIC_PURPLE, 90), width=1)
    d.line([(sx, 82), (sx + 48, 82)], fill=(*EMERALD, 245), width=2)

    # Counter reveal factor (counts up in first 20 frames, holds steady 20..59)
    cnt_f = min(1.0, i / 18.0)

    def fmt_val(key: str, suffix: str = "") -> str:
        val = data.get(key)
        if val is None:
            return "N/A"
        return f"{int(round(val * cnt_f))}{suffix}"

    # 5 KPI Cards (y=98..184)
    kpis = [
        ("PUBLIC REPOS", fmt_val("public_repos"), ELECTRIC_PURPLE),
        ("365D CONTRIBUTIONS", fmt_val("total_contributions"), EMERALD),
        ("TOTAL STARS", fmt_val("total_stars"), WARM_AMBER),
        ("CURRENT STREAK", fmt_val("current_streak", "d"), EMERALD),
        ("LONGEST STREAK", fmt_val("longest_streak", "d"), ELECTRIC_PURPLE),
    ]
    card_w = 232
    for ki, (klabel, kval, kcol) in enumerate(kpis):
        kx = 32 + ki * (card_w + 14)
        d.rounded_rectangle([kx, 98, kx + card_w, 182], radius=8, fill=(*MIDNIGHT_PURPLE, 225), outline=(*kcol, 165))
        d.text((kx + 14, 110), klabel, font=FONT_MONO_SM, fill=(*SLATE_TEXT, 230))
        d.text((kx + 14, 134), kval, font=FONT_NUM, fill=(*kcol, 255))

    # Left Bottom: Weekly Contribution Activity Chart (x=32..680, y=198..452)
    d.rounded_rectangle([32, 198, 680, 452], radius=8, fill=(12, 14, 24, 240), outline=(*ELECTRIC_PURPLE, 130))
    d.text((48, 212), f"CONTRIBUTION ACTIVITY ({data.get('period', 'N/A')})", font=FONT_MONO_B, fill=(*SOFT_WHITE, 245))
    weeks = data.get("calendar_weeks", [])
    if weeks:
        weekly_totals = [sum(day["contributionCount"] for day in w["contributionDays"]) for w in weeks]
        max_w = max(1, max(weekly_totals))
        bar_w = max(4, (610 // max(1, len(weekly_totals))) - 2)
        active_w = int(t * len(weekly_totals)) % len(weekly_totals)
        for wi, wtot in enumerate(weekly_totals):
            bx = 48 + wi * (bar_w + 2)
            bh = int((wtot / max_w) * 165)
            col = WARM_AMBER if wi == active_w else (EMERALD if wtot > 0 else (38, 42, 62))
            d.rectangle([bx, 415 - bh, bx + bar_w, 415], fill=(*col, 235))
        d.text((48, 426), f"Peak week: {max_w} contributions  |  Followers: {data.get('followers', 'N/A')}", font=FONT_MONO_SM, fill=(*SLATE_TEXT, 220))
    else:
        d.text((48, 260), "Contribution calendar data unavailable.", font=FONT_MONO, fill=(*WARM_AMBER, 240))

    # Right Bottom: Top Languages & Recent Repo Activity (x=698..1248, y=198..452)
    d.rounded_rectangle([698, 198, 1248, 452], radius=8, fill=(*MIDNIGHT_PURPLE, 215), outline=(*EMERALD, 130))
    d.text((714, 212), "MEASURED LANGUAGE BYTES (TOP 5)", font=FONT_MONO_B, fill=(*EMERALD, 245))
    for li, lang in enumerate(data.get("languages", [])[:5]):
        ly = 240 + li * 26
        pct = lang["percentage"]
        bw = int(280 * (pct / 100.0) * cnt_f)
        col = hex_to_rgb(lang.get("color", "#A855F7"))
        d.text((714, ly), lang["name"][:12], font=FONT_MONO, fill=(*SOFT_WHITE, 235))
        d.rectangle([824, ly + 2, 1104, ly + 13], fill=(18, 20, 34, 255))
        if bw > 0:
            d.rectangle([824, ly + 2, 824 + bw, ly + 13], fill=(*col, 235))
        d.text((1114, ly), f"{pct:5.2f}%", font=FONT_MONO_SM, fill=(*SLATE_TEXT, 230))

    d.line([(714, 378), (1232, 378)], fill=(*ELECTRIC_PURPLE, 90), width=1)
    d.text((714, 388), "RECENT PUBLIC REPOS", font=FONT_MONO_B, fill=(*WARM_AMBER, 240))
    rec_names = ", ".join(r["name"] for r in data.get("recent_repos", [])[:4]) or "Unavailable"
    d.text((714, 410), rec_names[:68], font=FONT_MONO, fill=(*SOFT_WHITE, 230))

    return img.convert("RGB")


def main() -> None:
    ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))

    generate_language_svg(data, ANALYTICS_DIR / "language-distribution.svg")
    print("Generated language-distribution.svg")

    out_gif = ANALYTICS_DIR / "mission-control.gif"
    out_png = ANALYTICS_DIR / "mission-control.png"
    out_mp4 = ANALYTICS_DIR / "preview.mp4"

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for i in range(N_FRAMES):
            rgb = render_mission_control_frame(i, N_FRAMES, data)
            rgb.save(tmp_path / f"frame_{i:04d}.png", optimize=False)
            if i == 30:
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

    print(f"Built mission-control.gif: {out_gif.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
