"""
Generate the ARYAN OS animated engineering terminal introduction.

Outputs:
  - assets/terminal/terminal-intro.gif  (1280x440, 15.0s @ 12 FPS, <2 MB)
  - assets/terminal/terminal-intro.png  (1280x440 static keyframe)
  - assets/terminal/preview.mp4         (1280x440 H.264 local preview)
"""

from __future__ import annotations

import math
import random
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------------------------------------------------------------------------
# Configuration & Design Tokens (Shared with Phase 1)
# ---------------------------------------------------------------------------
WIDTH = 1280
HEIGHT = 440
FPS = 12
NUM_FRAMES = 180  # 15.0 seconds at 12 FPS -> exact periodic loop

DEEP_CHARCOAL = (11, 13, 20)      # #0B0D14
MIDNIGHT_PURPLE = (24, 19, 43)    # #18132B
PANEL_DARK = (15, 16, 28)
ELECTRIC_PURPLE = (168, 85, 247)  # #A855F7
WARM_AMBER = (245, 158, 11)       # #F59E0B
EMERALD = (52, 211, 153)          # #34D399
SOFT_WHITE = (241, 245, 249)
SLATE_TEXT = (180, 192, 212)
DIM_GRID = (36, 32, 62)

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets" / "terminal"
OUT_GIF = ASSETS_DIR / "terminal-intro.gif"
OUT_PNG = ASSETS_DIR / "terminal-intro.png"
OUT_MP4 = ASSETS_DIR / "preview.mp4"


def load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        Path("C:/Windows/Fonts") / name,
        Path("C:/Windows/Fonts/consola.ttf"),
        Path("C:/Windows/Fonts/segoeui.ttf"),
    ]
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


FONT_HEADER = load_font("bahnschrift.ttf", 16)
FONT_MONO = load_font("consola.ttf", 14)
FONT_MONO_B = load_font("consolab.ttf", 14)
FONT_MONO_SM = load_font("consola.ttf", 11)
FONT_MONO_SM_B = load_font("consolab.ttf", 11)


# ---------------------------------------------------------------------------
# Deterministic Circuit Traces & Data Particles
# ---------------------------------------------------------------------------
RNG = random.Random(20260202)

PARTICLES = [
    (
        RNG.randint(20, WIDTH - 20),
        RNG.randint(46, HEIGHT - 20),
        RNG.choice([ELECTRIC_PURPLE, EMERALD, WARM_AMBER]),
        RNG.uniform(0, 2 * math.pi),
        RNG.choice([1, 2]),
        RNG.choice([-1, 1]),
    )
    for _ in range(36)
]

CIRCUIT_TRACES = [
    [(772, 110), (795, 110), (812, 127), (855, 127)],
    [(772, 185), (805, 185), (820, 170), (848, 170)],
    [(772, 265), (800, 265), (818, 283), (852, 283)],
    [(772, 340), (798, 340), (815, 325), (845, 325)],
    [(1215, 125), (1240, 125), (1254, 139), (1254, 195)],
    [(1215, 315), (1242, 315), (1254, 303), (1254, 245)],
]

NEURAL_NODES = [
    (935, 145), (935, 225), (935, 305),
    (1028, 118), (1028, 180), (1028, 270), (1028, 332),
    (1122, 145), (1122, 225), (1122, 305),
]


# ---------------------------------------------------------------------------
# Layer 1: Static OS Frame, Holographic Grid & Panels
# ---------------------------------------------------------------------------
def build_static_frame() -> Image.Image:
    """Build the static ARYAN OS shell, holographic grid, and panel borders."""
    img = Image.new("RGBA", (WIDTH, HEIGHT), (*DEEP_CHARCOAL, 255))
    d = ImageDraw.Draw(img)

    # Subtle holographic grid across canvas
    for x in range(0, WIDTH, 32):
        d.line([(x, 0), (x, HEIGHT)], fill=(20, 22, 36, 120), width=1)
    for y in range(0, HEIGHT, 32):
        d.line([(0, y), (WIDTH, y)], fill=(20, 22, 36, 120), width=1)

    # Ambient purple radial glow behind AI Core
    glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([855, 55, 1205, 395], fill=(*ELECTRIC_PURPLE, 26))
    gd.ellipse([930, 130, 1130, 320], fill=(*EMERALD, 16))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=30))
    img = Image.alpha_composite(img, glow)
    d = ImageDraw.Draw(img)

    # Top OS Header Bar (y=10..42)
    d.rounded_rectangle([18, 10, WIDTH - 18, 42], radius=6, fill=(*MIDNIGHT_PURPLE, 235), outline=(*ELECTRIC_PURPLE, 150))
    d.text((34, 18), "ARYAN OS", font=FONT_HEADER, fill=(*SOFT_WHITE, 255))
    d.text((120, 20), "// ENGINEERING SHELL", font=FONT_MONO_SM, fill=(*ELECTRIC_PURPLE, 230))

    # Decorative header status tags (no fake CPU/skill metrics)
    d.text((925, 20), "LOC: NIT AGARTALA", font=FONT_MONO_SM, fill=(*SLATE_TEXT, 220))
    d.text((1085, 20), "MODE: INTERACTIVE", font=FONT_MONO_SM, fill=(*EMERALD, 235))

    # Main Terminal Panel (left: x=18..772, y=54..422)
    d.rounded_rectangle([18, 54, 772, 422], radius=8, fill=(*PANEL_DARK, 240), outline=(*ELECTRIC_PURPLE, 175))
    # Terminal title bar
    d.rounded_rectangle([18, 54, 772, 82], radius=8, fill=(*MIDNIGHT_PURPLE, 255))
    d.rectangle([18, 72, 772, 82], fill=(*MIDNIGHT_PURPLE, 255))
    d.line([(18, 82), (772, 82)], fill=(*ELECTRIC_PURPLE, 130), width=1)
    # Window dots
    d.ellipse([32, 64, 40, 72], fill=(*WARM_AMBER, 230))
    d.ellipse([46, 64, 54, 72], fill=(*ELECTRIC_PURPLE, 230))
    d.ellipse([60, 64, 68, 72], fill=(*EMERALD, 230))
    d.text((84, 62), "aryan@nit-agartala:~/core", font=FONT_MONO_SM_B, fill=(*SLATE_TEXT, 230))

    # Right AI Core Panel (x=845..1262, y=54..352)
    d.rounded_rectangle([845, 54, 1262, 352], radius=8, fill=(13, 15, 26, 225), outline=(*ELECTRIC_PURPLE, 145))
    d.text((862, 64), "AI CORE // NEURAL MATRIX", font=FONT_MONO_SM_B, fill=(*ELECTRIC_PURPLE, 235))
    d.line([(845, 84), (1262, 84)], fill=(*ELECTRIC_PURPLE, 90), width=1)

    # Bottom-Right Compact System Status Panel (x=845..1262, y=364..422)
    d.rounded_rectangle([845, 364, 1262, 422], radius=8, fill=(*MIDNIGHT_PURPLE, 225), outline=(*EMERALD, 140))
    d.text((862, 373), "SYSTEM MODULES", font=FONT_MONO_SM_B, fill=(*WARM_AMBER, 240))
    d.text((862, 394), "AI_ENGINE: READY", font=FONT_MONO_SM, fill=(*EMERALD, 235))
    d.text((1008, 394), "ROBOTICS: ACTIVE", font=FONT_MONO_SM, fill=(*EMERALD, 235))
    d.text((1148, 394), "SHELL: OK", font=FONT_MONO_SM, fill=(*SOFT_WHITE, 235))

    # Static circuit trace bases
    for trace in CIRCUIT_TRACES:
        d.line(trace, fill=(52, 44, 88, 180), width=2)
        d.ellipse([trace[0][0] - 2, trace[0][1] - 2, trace[0][0] + 2, trace[0][1] + 2], fill=(*ELECTRIC_PURPLE, 200))
        d.ellipse([trace[-1][0] - 2, trace[-1][1] - 2, trace[-1][0] + 2, trace[-1][1] + 2], fill=(*EMERALD, 200))

    return img


# ---------------------------------------------------------------------------
# Layer 2: Animated AI Core, Circuits, Particles & Scanlines
# ---------------------------------------------------------------------------
def render_ai_core_and_fx(t: float, frame_idx: int) -> Image.Image:
    """Render rotating AI core rings, pulsing processor, neural pulses, and particles."""
    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    cx, cy = 1028, 225

    # Neural network connections inside AI Core panel
    for i in range(3):
        for j in range(3, 7):
            d.line([NEURAL_NODES[i], NEURAL_NODES[j]], fill=(168, 85, 247, 55), width=1)
    for j in range(3, 7):
        for k in range(7, 10):
            d.line([NEURAL_NODES[j], NEURAL_NODES[k]], fill=(52, 211, 153, 55), width=1)

    # Travelling neural data pulses
    p_frac = (t * 6) % 1.0
    for idx in range(3):
        x1, y1 = NEURAL_NODES[idx]
        x2, y2 = NEURAL_NODES[3 + idx]
        px = int(x1 + (x2 - x1) * p_frac)
        py = int(y1 + (y2 - y1) * p_frac)
        d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=(*WARM_AMBER, 235))

        x3, y3 = NEURAL_NODES[7 + idx]
        px2 = int(x2 + (x3 - x2) * p_frac)
        py2 = int(y2 + (y3 - y2) * p_frac)
        d.ellipse([px2 - 2, py2 - 2, px2 + 2, py2 + 2], fill=(*EMERALD, 235))

    for nx, ny in NEURAL_NODES:
        d.ellipse([nx - 3, ny - 3, nx + 3, ny + 3], fill=(*MIDNIGHT_PURPLE, 255), outline=(*ELECTRIC_PURPLE, 210))

    # Rotating concentric segmented rings
    ring_specs = [
        (88, 2, 1, ELECTRIC_PURPLE, 6, 36),
        (68, -3, 1, EMERALD, 4, 52),
        (50, 4, 1, WARM_AMBER, 3, 60),
    ]
    for radius, cycles, width, col, segs, span_deg in ring_specs:
        base_deg = (t * 360 * cycles) % 360
        bbox = [cx - radius, cy - radius, cx + radius, cy + radius]
        for s in range(segs):
            start = base_deg + s * (360 / segs)
            d.arc(bbox, start=start, end=start + span_deg, fill=(*col, 200), width=2)

    # Pulsing central processor (hexagon + inner die)
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t * 3)
    hex_r = 26 + int(round(2 * pulse))
    hex_pts = [
        (cx + int(hex_r * math.cos(math.radians(60 * k + 30))),
         cy + int(hex_r * math.sin(math.radians(60 * k + 30))))
        for k in range(6)
    ]
    d.polygon(hex_pts, fill=(20, 18, 40, 245), outline=(*ELECTRIC_PURPLE, int(170 + 80 * pulse)))
    inner_r = 12
    d.rectangle([cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r], fill=(12, 16, 28, 255), outline=(*EMERALD, 230))
    d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(*EMERALD, int(160 + 95 * pulse)))

    # Scanning light line across AI Core panel
    scan_y = 88 + int(((t * 3) % 1.0) * 256)
    d.line([(850, scan_y), (1256, scan_y)], fill=(*EMERALD, 85), width=2)

    # Animated pulses along circuit traces
    trace_frac = (t * 5) % 1.0
    for trace in CIRCUIT_TRACES:
        # Interpolate along polyline segments
        total_segs = len(trace) - 1
        pos = trace_frac * total_segs
        seg_i = min(total_segs - 1, int(pos))
        local_f = pos - seg_i
        x1, y1 = trace[seg_i]
        x2, y2 = trace[seg_i + 1]
        tx = int(x1 + (x2 - x1) * local_f)
        ty = int(y1 + (y2 - y1) * local_f)
        d.ellipse([tx - 2, ty - 2, tx + 2, ty + 2], fill=(*EMERALD, 240))

    # Flowing data particles
    for px0, py0, col, phase, size, dir_x in PARTICLES:
        py = (py0 - t * 380) % HEIGHT
        px = (px0 + dir_x * math.sin(2 * math.pi * t * 2 + phase) * 10) % WIDTH
        alpha = int(85 + 110 * (0.5 + 0.5 * math.sin(2 * math.pi * t * 3 + phase)))
        d.ellipse([int(px), int(py), int(px) + size, int(py) + size], fill=(*col, alpha))

    # Animated status indicator dot in OS header & module panel
    if (frame_idx // 6) % 2 == 0:
        d.ellipse([1072, 22, 1078, 28], fill=(*EMERALD, 255))
    d.ellipse([1236, 375, 1244, 383], fill=(*EMERALD, int(130 + 120 * pulse)))

    return layer


# ---------------------------------------------------------------------------
# Layer 3: Boot Sequence & Developer Introduction Terminal Script
# ---------------------------------------------------------------------------
INTRO_ENTRIES = [
    # (start_frame, cmd, [response_lines])
    (32, "whoami", ["Aryan Kumar"]),
    (44, "education", [
        "B.Tech Computer Science and Engineering",
        "National Institute of Technology Agartala",
    ]),
    (60, "role", ["Technical Lead — Consulting Club"]),
    (72, "interests", [
        "Artificial Intelligence",
        "Software Engineering",
        "Mobile Development",
        "Robotics and Intelligent Systems",
    ]),
    (92, "mission", ["Building technology that matters."]),
    (104, "status", ["Learning. Building. Innovating."]),
]


def render_terminal_text(frame_idx: int) -> Image.Image:
    """Render boot animation (frames 0..31) and developer intro (frames 32..179)."""
    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    x_left = 36
    y_top = 96
    line_h = 16

    # --- Phase A: Boot Animation (frames 0..31) ---
    if frame_idx < 32:
        d.text((x_left, y_top), "INITIALIZING ARYAN OS...", font=FONT_MONO_B, fill=(*WARM_AMBER, 255))

        # Progress bar
        prog = min(1.0, frame_idx / 24.0)
        bar_len = int(28 * prog)
        bar_str = "[" + "#" * bar_len + "-" * (28 - bar_len) + f"] {int(prog * 100):3d}%"
        d.text((x_left, y_top + 22), bar_str, font=FONT_MONO, fill=(*ELECTRIC_PURPLE, 240))

        boot_msgs = [
            (7, "Engineering modules loaded"),
            (14, "AI systems initialized"),
            (21, "Developer environment ready"),
        ]
        cy = y_top + 54
        for threshold, msg in boot_msgs:
            if frame_idx >= threshold:
                d.text((x_left, cy), "[ OK ]", font=FONT_MONO_B, fill=(*EMERALD, 255))
                d.text((x_left + 58, cy), msg, font=FONT_MONO, fill=(*SOFT_WHITE, 240))
                cy += 22

        # Blinking cursor
        if (frame_idx // 4) % 2 == 0:
            d.rectangle([x_left, cy + 8, x_left + 8, cy + 21], fill=(*EMERALD, 255))
        return layer

    # --- Phase B: Developer Introduction (frames 32..179) ---
    # Smooth fade-out in final 8 frames (172..179) for clean loop transition
    alpha_scale = 1.0
    if frame_idx >= 172:
        alpha_scale = max(0.0, (179 - frame_idx) / 8.0)

    def scaled_color(rgb: tuple[int, int, int], base_a: int = 255) -> tuple[int, int, int, int]:
        return (*rgb, int(base_a * alpha_scale))

    cy = y_top
    cursor_pos = (x_left, cy)

    for start_f, cmd, responses in INTRO_ENTRIES:
        if frame_idx < start_f:
            break

        # Typing animation: ~2 chars per frame
        elapsed = frame_idx - start_f
        chars_typed = min(len(cmd), max(1, elapsed * 2))
        typed_cmd = cmd[:chars_typed]

        d.text((x_left, cy), "$", font=FONT_MONO_B, fill=scaled_color(WARM_AMBER))
        d.text((x_left + 16, cy), typed_cmd, font=FONT_MONO_B, fill=scaled_color(SOFT_WHITE))
        cursor_pos = (x_left + 18 + len(typed_cmd) * 8, cy)
        cy += line_h

        type_done_f = start_f + math.ceil(len(cmd) / 2.0) + 1
        if frame_idx >= type_done_f:
            for r_idx, resp in enumerate(responses):
                if frame_idx >= type_done_f + r_idx:
                    d.text((x_left + 16, cy), resp, font=FONT_MONO, fill=scaled_color(EMERALD, 245))
                    cursor_pos = (x_left + 18 + len(resp) * 8, cy)
                cy += line_h
            cy += 6  # spacing between sections

    # Final prompt line after all entries are revealed
    if frame_idx >= 112:
        d.text((x_left, cy), "$", font=FONT_MONO_B, fill=scaled_color(WARM_AMBER))
        cursor_pos = (x_left + 16, cy)

    # Blinking cursor
    if (frame_idx // 5) % 2 == 0 and alpha_scale > 0.2:
        cx_cur, cy_cur = cursor_pos
        d.rectangle([cx_cur, cy_cur + 1, cx_cur + 8, cy_cur + 14], fill=scaled_color(EMERALD))

    return layer


# ---------------------------------------------------------------------------
# Composition & Export
# ---------------------------------------------------------------------------
def compose_frame(frame_idx: int, static_bg: Image.Image) -> Image.Image:
    t = frame_idx / float(NUM_FRAMES)
    frame = static_bg.copy()
    frame = Image.alpha_composite(frame, render_ai_core_and_fx(t, frame_idx))
    frame = Image.alpha_composite(frame, render_terminal_text(frame_idx))
    return frame.convert("RGB")


def export_media(frames_dir: Path) -> None:
    input_pattern = str(frames_dir / "frame_%04d.png")

    cmd_mp4 = [
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", input_pattern,
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "18",
        str(OUT_MP4),
    ]
    subprocess.run(cmd_mp4, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    palette_path = frames_dir / "palette.png"
    for max_colors in (256, 160, 112, 80):
        cmd_pal = [
            "ffmpeg", "-y",
            "-framerate", str(FPS),
            "-i", input_pattern,
            "-vf", f"palettegen=max_colors={max_colors}:stats_mode=diff",
            str(palette_path),
        ]
        subprocess.run(cmd_pal, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

        cmd_gif = [
            "ffmpeg", "-y",
            "-framerate", str(FPS),
            "-i", input_pattern,
            "-i", str(palette_path),
            "-lavfi", "paletteuse=dither=bayer:bayer_scale=2:diff_mode=rectangle",
            "-loop", "0",
            str(OUT_GIF),
        ]
        subprocess.run(cmd_gif, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

        size_mb = OUT_GIF.stat().st_size / (1024 * 1024)
        print(f"GIF encoded with max_colors={max_colors}: {size_mb:.2f} MB")
        if size_mb <= 1.95:
            break


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    print("Building static ARYAN OS frame...")
    static_bg = build_static_frame()

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        print(f"Rendering {NUM_FRAMES} frames at {WIDTH}x{HEIGHT} ({FPS} FPS)...")
        for i in range(NUM_FRAMES):
            rgb = compose_frame(i, static_bg)
            rgb.save(tmp_path / f"frame_{i:04d}.png", optimize=False)
            if i == 140:
                rgb.save(OUT_PNG, optimize=True)

        print("Encoding MP4 and optimized GIF via FFmpeg...")
        export_media(tmp_path)

    print("Done:")
    print(f"  PNG: {OUT_PNG} ({OUT_PNG.stat().st_size / 1024:.1f} KB)")
    print(f"  GIF: {OUT_GIF} ({OUT_GIF.stat().st_size / (1024 * 1024):.2f} MB)")
    print(f"  MP4: {OUT_MP4} ({OUT_MP4.stat().st_size / (1024 * 1024):.2f} MB)")


if __name__ == "__main__":
    main()
