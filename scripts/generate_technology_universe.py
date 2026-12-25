"""
Generate the Animated Technology Universe and Categorized Technology Panels.

Outputs:
  - assets/technologies/technology-universe.gif  (1280x520, 10.0s @ 12 FPS, <1.5 MB)
  - assets/technologies/technology-universe.png  (1280x520 static keyframe)
  - assets/technologies/preview.mp4                (1280x520 H.264 local preview)
  - assets/technologies/categories/*.gif           (7 compact animated category panels)
"""

from __future__ import annotations

import json
import math
import random
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------------------------------------------------------------------------
# Configuration & Palette
# ---------------------------------------------------------------------------
WIDTH = 1280
HEIGHT = 520
FPS = 12
UNIVERSE_FRAMES = 72  # 6.0s @ 12 FPS -> seamless loop, optimized <1.4 MB

CAT_W = 620
CAT_H = 126
CAT_FRAMES = 72  # 6.0s @ 12 FPS -> seamless loop

DEEP_CHARCOAL = (11, 13, 20)      # #0B0D14
MIDNIGHT_PURPLE = (24, 19, 43)    # #18132B
ELECTRIC_PURPLE = (168, 85, 247)  # #A855F7
WARM_AMBER = (245, 158, 11)       # #F59E0B
EMERALD = (52, 211, 153)          # #34D399
SOFT_WHITE = (241, 245, 249)
SLATE_TEXT = (195, 206, 224)

ROOT_DIR = Path(__file__).resolve().parent.parent
TECH_DIR = ROOT_DIR / "assets" / "technologies"
ICONS_DIR = TECH_DIR / "icons"
CAT_DIR = TECH_DIR / "categories"
META_PATH = TECH_DIR / "technologies.json"

OUT_GIF = TECH_DIR / "technology-universe.gif"
OUT_PNG = TECH_DIR / "technology-universe.png"
OUT_MP4 = TECH_DIR / "preview.mp4"


def load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    for path in (
        Path("C:/Windows/Fonts") / name,
        Path("C:/Windows/Fonts/segoeui.ttf"),
        Path("C:/Windows/Fonts/consola.ttf"),
    ):
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


FONT_TITLE = load_font("bahnschrift.ttf", 34)
FONT_SUB = load_font("segoeui.ttf", 14)
FONT_LABEL = load_font("consolab.ttf", 11)
FONT_LABEL_SM = load_font("consolab.ttf", 10)
FONT_CAT_TITLE = load_font("bahnschrift.ttf", 16)


# ---------------------------------------------------------------------------
# Load Verified Technology Metadata & Pre-scaled Icons
# ---------------------------------------------------------------------------
def load_technologies() -> tuple[list[dict], dict[str, Image.Image]]:
    meta = json.loads(META_PATH.read_text(encoding="utf-8"))["technologies"]
    icons: dict[str, Image.Image] = {}
    for item in meta:
        tid = item["id"]
        icons[tid] = Image.open(ROOT_DIR / item["icon"]).convert("RGBA")
    return meta, icons


# ---------------------------------------------------------------------------
# Main Universe Static Background & Particle Field
# ---------------------------------------------------------------------------
RNG = random.Random(20260303)
STAR_PARTICLES = [
    (
        RNG.randint(20, WIDTH - 20),
        RNG.randint(20, HEIGHT - 20),
        RNG.choice([ELECTRIC_PURPLE, EMERALD, WARM_AMBER, (140, 175, 240)]),
        RNG.uniform(0, 2 * math.pi),
        RNG.choice([1, 2]),
    )
    for _ in range(55)
]


def build_universe_static() -> Image.Image:
    bg = Image.new("RGBA", (WIDTH, HEIGHT), (*DEEP_CHARCOAL, 255))
    d = ImageDraw.Draw(bg)

    # Subtle radial cyber grid
    for x in range(0, WIDTH, 40):
        d.line([(x, 0), (x, HEIGHT)], fill=(20, 22, 36, 90), width=1)
    for y in range(0, HEIGHT, 40):
        d.line([(0, y), (WIDTH, y)], fill=(20, 22, 36, 90), width=1)

    # Ambient nebula glow behind central processor
    glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([360, 120, 920, 460], fill=(*MIDNIGHT_PURPLE, 185))
    gd.ellipse([480, 185, 800, 395], fill=(*ELECTRIC_PURPLE, 42))
    gd.ellipse([540, 225, 740, 355], fill=(*EMERALD, 28))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=34))
    bg = Image.alpha_composite(bg, glow)
    d = ImageDraw.Draw(bg)

    # Title & Subtitle (top-center)
    title = "MY TECHNOLOGY UNIVERSE"
    sub = "The tools behind what I build."
    tw = d.textlength(title, font=FONT_TITLE)
    sw = d.textlength(sub, font=FONT_SUB)
    d.text(((WIDTH - tw) / 2, 16), title, font=FONT_TITLE, fill=(*SOFT_WHITE, 255))
    d.text(((WIDTH - sw) / 2, 54), sub, font=FONT_SUB, fill=(*EMERALD, 240))
    d.line([((WIDTH - 240) / 2, 76), ((WIDTH + 240) / 2, 76)], fill=(*ELECTRIC_PURPLE, 150), width=2)

    return bg


# Orbit layout: (rx, ry, speed_dir, [tech_ids])
ORBITS = [
    (195, 64, 1, ["python", "fastapi", "gemini", "flutter", "react", "typescript"]),
    (365, 130, -1, ["cpp", "c", "dart", "kotlin", "nodejs", "postgresql", "supabase", "docker"]),
    (535, 194, 1, ["javascript", "html", "css", "express", "firebase", "mongodb", "git", "github", "cmake"]),
]


def draw_central_processor(layer: Image.Image, t: float) -> None:
    """Draw detailed futuristic AI microchip processor at (640, 282)."""
    d = ImageDraw.Draw(layer)
    cx, cy = 640, 282
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t * 3)

    # Rotating holographic rings around processor
    for rad, cycles, col, segs, span in [
        (78, 2, ELECTRIC_PURPLE, 6, 36),
        (62, -3, EMERALD, 4, 52),
    ]:
        base = (t * 360 * cycles) % 360
        bbox = [cx - rad, cy - rad, cx + rad, cy + rad]
        for s in range(segs):
            a0 = base + s * (360 / segs)
            d.arc(bbox, start=a0, end=a0 + span, fill=(*col, 175), width=2)

    # Radiating circuit traces & moving data packets
    for k in range(8):
        ang = k * (math.pi / 4)
        x1 = int(cx + 36 * math.cos(ang))
        y1 = int(cy + 36 * math.sin(ang))
        x2 = int(cx + 88 * math.cos(ang))
        y2 = int(cy + 88 * math.sin(ang))
        d.line([(x1, y1), (x2, y2)], fill=(*ELECTRIC_PURPLE, 110), width=1)
        pkt_f = (t * 4 + k * 0.125) % 1.0
        px = int(x1 + (x2 - x1) * pkt_f)
        py = int(y1 + (y2 - y1) * pkt_f)
        d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=(*WARM_AMBER, 240))

    # Microchip substrate & gold/amber pins
    pkg = 34
    for offset in range(-22, 23, 8):
        d.line([(cx + offset, cy - pkg - 6), (cx + offset, cy - pkg)], fill=(*WARM_AMBER, 220), width=2)
        d.line([(cx + offset, cy + pkg), (cx + offset, cy + pkg + 6)], fill=(*WARM_AMBER, 220), width=2)
        d.line([(cx - pkg - 6, cy + offset), (cx - pkg, cy + offset)], fill=(*WARM_AMBER, 220), width=2)
        d.line([(cx + pkg, cy + offset), (cx + pkg + 6, cy + offset)], fill=(*WARM_AMBER, 220), width=2)

    d.rounded_rectangle(
        [cx - pkg, cy - pkg, cx + pkg, cy + pkg],
        radius=6,
        fill=(18, 16, 36, 255),
        outline=(*ELECTRIC_PURPLE, int(180 + 70 * pulse)),
        width=2,
    )
    # Inner die & pulsing core
    d.rounded_rectangle([cx - 20, cy - 20, cx + 20, cy + 20], radius=4, fill=(11, 13, 22, 255), outline=(*EMERALD, 220))
    core_r = 9 + int(round(2 * pulse))
    d.ellipse([cx - core_r, cy - core_r, cx + core_r, cy + core_r], fill=(*EMERALD, int(160 + 95 * pulse)))
    d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=(*SOFT_WHITE, 245))


def compose_universe_frame(
    frame_idx: int,
    static_bg: Image.Image,
    tech_map: dict[str, dict],
    icons: dict[str, Image.Image],
) -> Image.Image:
    t = frame_idx / float(UNIVERSE_FRAMES)
    frame = static_bg.copy()
    d = ImageDraw.Draw(frame)

    cx, cy = 640, 282

    # Atmospheric data particles (twinkling in-place to keep GIF LZW compact)
    for px0, py0, col, phase, size in STAR_PARTICLES:
        alpha = int(75 + 115 * (0.5 + 0.5 * math.sin(2 * math.pi * t * 2 + phase)))
        d.ellipse([px0, py0, px0 + size, py0 + size], fill=(*col, alpha))

    # Orbital ellipse paths
    for rx, ry, _, _ in ORBITS:
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=(*ELECTRIC_PURPLE, 55), width=1)

    # Compute 3D orbital positions for all technologies
    nodes = []
    for orbit_i, (rx, ry, direction, tech_ids) in enumerate(ORBITS):
        n = len(tech_ids)
        for idx, tid in enumerate(tech_ids):
            angle = (2 * math.pi * idx / n) + direction * (2 * math.pi * t) + orbit_i * 0.45
            x = cx + rx * math.cos(angle)
            y = cy + ry * math.sin(angle)
            z = math.sin(angle)  # -1 (back) to +1 (front)
            scale = 0.72 + 0.30 * ((z + 1.0) / 2.0)
            nodes.append((z, x, y, scale, tid))

    # Depth sort (back to front)
    nodes.sort(key=lambda item: item[0])

    def draw_node(z: float, x: float, y: float, scale: float, tid: str) -> None:
        ix, iy = int(round(x)), int(round(y))
        icon_sz = max(20, int(round(32 * scale)))
        halo_r = icon_sz // 2 + 7
        alpha = int(165 + 90 * ((z + 1.0) / 2.0))

        # Neural link pulse to core for front/highlighted items
        if z > 0.35:
            d.line([(cx, cy), (ix, iy)], fill=(*EMERALD, int(35 * z)), width=1)

        d.ellipse(
            [ix - halo_r, iy - halo_r, ix + halo_r, iy + halo_r],
            fill=(*MIDNIGHT_PURPLE, min(245, alpha)),
            outline=(*(EMERALD if z > 0.2 else ELECTRIC_PURPLE), alpha),
            width=1,
        )

        ic = icons[tid].resize((icon_sz, icon_sz), Image.Resampling.LANCZOS)
        if alpha < 250:
            r, g, b, a = ic.split()
            a = a.point(lambda p: int(p * (alpha / 255.0)))
            ic = Image.merge("RGBA", (r, g, b, a))
        frame.paste(ic, (ix - icon_sz // 2, iy - icon_sz // 2), ic)

        label = tech_map[tid]["name"]
        lw = d.textlength(label, font=FONT_LABEL)
        lx = int(ix - lw / 2)
        ly = iy + halo_r + 3
        d.rectangle([lx - 3, ly - 1, lx + int(lw) + 3, ly + 12], fill=(*DEEP_CHARCOAL, 200))
        d.text((lx, ly), label, font=FONT_LABEL, fill=(*SOFT_WHITE, alpha))

    # Draw back-half orbiters
    for z, x, y, scale, tid in nodes:
        if z < 0:
            draw_node(z, x, y, scale, tid)

    # Draw central processor
    draw_central_processor(frame, t)

    # Draw front-half orbiters
    for z, x, y, scale, tid in nodes:
        if z >= 0:
            draw_node(z, x, y, scale, tid)

    return frame.convert("RGB")


# ---------------------------------------------------------------------------
# Categorized Technology Animated Panels
# ---------------------------------------------------------------------------
CATEGORIES = [
    ("programming-languages", "Programming Languages", ["python", "cpp", "c", "typescript", "javascript", "dart", "kotlin"]),
    ("frontend-engineering", "Frontend Engineering", ["react", "html", "css"]),
    ("mobile-development", "Mobile Development", ["flutter", "dart", "kotlin"]),
    ("backend-engineering", "Backend Engineering", ["fastapi", "nodejs", "express"]),
    ("artificial-intelligence", "Artificial Intelligence", ["gemini", "python"]),
    ("databases-and-cloud", "Databases and Cloud", ["postgresql", "supabase", "firebase", "mongodb"]),
    ("developer-tools", "Developer Tools", ["git", "github", "docker", "cmake"]),
]


def render_category_frame(
    frame_idx: int,
    cat_title: str,
    tech_ids: list[str],
    tech_map: dict[str, dict],
    icons: dict[str, Image.Image],
) -> Image.Image:
    t = frame_idx / float(CAT_FRAMES)
    img = Image.new("RGBA", (CAT_W, CAT_H), (*DEEP_CHARCOAL, 255))
    d = ImageDraw.Draw(img)

    # Panel container
    d.rounded_rectangle([4, 4, CAT_W - 5, CAT_H - 5], radius=8, fill=(*MIDNIGHT_PURPLE, 225), outline=(*ELECTRIC_PURPLE, 160))
    d.line([(16, 32), (CAT_W - 16, 32)], fill=(*ELECTRIC_PURPLE, 90), width=1)
    d.text((16, 10), cat_title.upper(), font=FONT_CAT_TITLE, fill=(*SOFT_WHITE, 255))

    # Moving circuit pulse along top border
    pulse_x = 16 + int(t * (CAT_W - 64))
    d.line([(pulse_x, 32), (pulse_x + 32, 32)], fill=(*EMERALD, 240), width=2)

    # Sequential illumination index
    active_idx = int(t * len(tech_ids)) % len(tech_ids)
    # Center icons evenly
    n = len(tech_ids)
    spacing = min(82, (CAT_W - 60) // max(1, n))
    start_x = (CAT_W - (n - 1) * spacing) // 2

    # Connecting trace line behind icons
    if n > 1:
        d.line([(start_x, 70), (start_x + (n - 1) * spacing, 70)], fill=(*ELECTRIC_PURPLE, 80), width=1)
        pkt_x = start_x + int(t * (n - 1) * spacing)
        d.ellipse([pkt_x - 2, 68, pkt_x + 2, 72], fill=(*WARM_AMBER, 240))

    for i, tid in enumerate(tech_ids):
        cx = start_x + i * spacing
        float_y = int(round(2.0 * math.sin(2 * math.pi * t + i * 0.9)))
        cy = 68 + float_y
        is_active = (i == active_idx)
        rim_col = EMERALD if is_active else ELECTRIC_PURPLE
        rim_a = 250 if is_active else 115

        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(12, 14, 24, 245), outline=(*rim_col, rim_a), width=2 if is_active else 1)
        ic = icons[tid].resize((28, 28), Image.Resampling.LANCZOS)
        img.paste(ic, (cx - 14, cy - 14), ic)

        name = tech_map[tid]["name"]
        nw = d.textlength(name, font=FONT_LABEL_SM)
        d.text((int(cx - nw / 2), 98), name, font=FONT_LABEL_SM, fill=(*(SOFT_WHITE if is_active else SLATE_TEXT), 245))

    return img.convert("RGB")


# ---------------------------------------------------------------------------
# FFmpeg Export Helper
# ---------------------------------------------------------------------------
def encode_gif(frames_dir: Path, fps: int, out_gif: Path, max_mb: float, dither: str = "bayer:bayer_scale=2") -> None:
    pattern = str(frames_dir / "frame_%04d.png")
    pal = frames_dir / "palette.png"
    for max_colors in (160, 128, 96, 64):
        subprocess.run(
            ["ffmpeg", "-y", "-framerate", str(fps), "-i", pattern, "-vf", f"palettegen=max_colors={max_colors}:stats_mode=diff", str(pal)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        subprocess.run(
            ["ffmpeg", "-y", "-framerate", str(fps), "-i", pattern, "-i", str(pal), "-lavfi", f"paletteuse=dither={dither}:diff_mode=rectangle", "-loop", "0", str(out_gif)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        if out_gif.stat().st_size / (1024 * 1024) <= max_mb:
            break


def main() -> None:
    TECH_DIR.mkdir(parents=True, exist_ok=True)
    CAT_DIR.mkdir(parents=True, exist_ok=True)
    meta, icons = load_technologies()
    tech_map = {item["id"]: item for item in meta}

    # 1. Main Technology Universe
    print("Rendering Main Technology Universe (120 frames @ 12 FPS)...")
    static_bg = build_universe_static()
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for i in range(UNIVERSE_FRAMES):
            rgb = compose_universe_frame(i, static_bg, tech_map, icons)
            rgb.save(tmp_path / f"frame_{i:04d}.png", optimize=False)
            if i == 0:
                rgb.save(OUT_PNG, optimize=True)

        subprocess.run(
            ["ffmpeg", "-y", "-framerate", str(FPS), "-i", str(tmp_path / "frame_%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", str(OUT_MP4)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        encode_gif(tmp_path, FPS, OUT_GIF, max_mb=1.45, dither="none")

    print(f"Universe GIF: {OUT_GIF.stat().st_size / (1024 * 1024):.2f} MB")

    # 2. Categorized Panels
    total_cat_bytes = 0
    for slug, title, tids in CATEGORIES:
        out_cat = CAT_DIR / f"{slug}.gif"
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            for i in range(CAT_FRAMES):
                rgb = render_category_frame(i, title, tids, tech_map, icons)
                rgb.save(tmp_path / f"frame_{i:04d}.png", optimize=False)
            encode_gif(tmp_path, FPS, out_cat, max_mb=0.14)
        sz = out_cat.stat().st_size
        total_cat_bytes += sz
        print(f"  Category {slug}.gif: {sz / 1024:.1f} KB")

    total_mb = (OUT_GIF.stat().st_size + total_cat_bytes) / (1024 * 1024)
    print(f"Combined Technology Section GIFs: {total_mb:.2f} MB")


if __name__ == "__main__":
    main()
