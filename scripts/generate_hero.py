"""
Generate the cinematic animated GitHub profile hero banner for Aryan Kumar.

Outputs:
  - assets/hero/hero-banner.gif  (1280x420, seamless loop, <4 MB)
  - assets/hero/hero-banner.png  (1280x420 static keyframe)
  - assets/hero/preview.mp4      (1280x420 H.264 local preview)
"""

from __future__ import annotations

import math
import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

# ---------------------------------------------------------------------------
# Configuration & Palette
# ---------------------------------------------------------------------------
WIDTH = 1280
HEIGHT = 420
FPS = 16
NUM_FRAMES = 144  # 9.0 seconds at 16 FPS -> exact periodic loop

DEEP_CHARCOAL = (11, 13, 20)      # #0B0D14
MIDNIGHT_PURPLE = (24, 19, 43)    # #18132B
ELECTRIC_PURPLE = (168, 85, 247)  # #A855F7
WARM_AMBER = (245, 158, 11)       # #F59E0B
EMERALD = (52, 211, 153)          # #34D399
SOFT_WHITE = (241, 245, 249)
SLATE_TEXT = (203, 213, 225)

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets" / "hero"
BG_BASE_PATH = ASSETS_DIR / "bg_base.png"
OUT_GIF = ASSETS_DIR / "hero-banner.gif"
OUT_PNG = ASSETS_DIR / "hero-banner.png"
OUT_MP4 = ASSETS_DIR / "preview.mp4"


def load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        Path("C:/Windows/Fonts") / name,
        Path("C:/Windows/Fonts/segoeui.ttf"),
        Path("C:/Windows/Fonts/arial.ttf"),
    ]
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


FONT_NAME = load_font("bahnschrift.ttf", 48)
FONT_SUBTITLE = load_font("segoeuib.ttf", 14)
FONT_TAGLINE = load_font("segoeui.ttf", 14)
FONT_CODE = load_font("consola.ttf", 9)
FONT_CODE_SM = load_font("consola.ttf", 8)
FONT_BOOK = load_font("consolab.ttf", 8)


# ---------------------------------------------------------------------------
# Layer 1: Background & Window Mask
# ---------------------------------------------------------------------------
def build_background_and_window_mask() -> tuple[Image.Image, Image.Image]:
    """Load bg_base.png, clean foreground chair overlap, and build window glass mask."""
    bg = Image.open(BG_BASE_PATH).convert("RGBA")
    if bg.size != (WIDTH, HEIGHT):
        bg = bg.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)

    # Darken/blend out the empty background chair top at x=275..410, y=352..420
    # so our centered developer + chair sits naturally at the workstation.
    patch = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    pd = ImageDraw.Draw(patch)
    pd.polygon(
        [(265, 365), (420, 355), (435, 420), (260, 420)],
        fill=(14, 16, 26, 235),
    )
    patch = patch.filter(ImageFilter.GaussianBlur(radius=6))
    bg = Image.alpha_composite(bg, patch)

    # Subtle dark gradient scrim on the upper-right wall for crisp typography contrast
    scrim = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scrim)
    for x in range(620, WIDTH):
        alpha = int(115 * min(1.0, (x - 620) / 140.0))
        sd.line([(x, 0), (x, 220)], fill=(11, 13, 20, alpha))
    scrim = scrim.filter(ImageFilter.GaussianBlur(radius=10))
    bg = Image.alpha_composite(bg, scrim)

    # Window glass mask (left window panes, excluding mullions)
    win_mask = Image.new("L", (WIDTH, HEIGHT), 0)
    wd = ImageDraw.Draw(win_mask)
    # Leftmost narrow pane
    wd.polygon([(0, 0), (114, 0), (114, 344), (0, 362)], fill=255)
    # Center large upper pane
    wd.polygon([(130, 0), (410, 26), (410, 96), (130, 28)], fill=255)
    # Center large lower pane
    wd.polygon([(130, 38), (410, 108), (410, 306), (130, 342)], fill=255)
    # Right angled upper pane
    wd.polygon([(424, 32), (532, 76), (532, 132), (424, 100)], fill=255)
    # Right angled lower pane
    wd.polygon([(424, 112), (532, 144), (532, 272), (424, 302)], fill=255)

    return bg, win_mask


# ---------------------------------------------------------------------------
# Precomputed Deterministic Particles, City Lights & Rain
# ---------------------------------------------------------------------------
RNG = random.Random(20261225)

CITY_WINDOWS = [
    (
        RNG.randint(15, 515),
        RNG.randint(115, 315),
        RNG.choice([WARM_AMBER, ELECTRIC_PURPLE, EMERALD, (140, 180, 255)]),
        RNG.uniform(0, 2 * math.pi),
        RNG.randint(1, 3),
    )
    for _ in range(75)
]

CITY_TRAFFIC = [
    # (y, speed_px_per_cycle, length, color, phase_x)
    (210, 1, 22, WARM_AMBER, 0.15),
    (238, -1, 18, ELECTRIC_PURPLE, 0.62),
    (265, 2, 26, EMERALD, 0.38),
]

RAIN_DROPS = [
    (
        RNG.randint(0, 560),
        RNG.randint(0, 380),
        RNG.randint(10, 22),
        RNG.uniform(0.7, 1.3),
        RNG.randint(85, 165),
    )
    for _ in range(115)
]

DATA_PARTICLES = [
    (
        RNG.randint(160, 1180),
        RNG.randint(40, 380),
        RNG.choice([ELECTRIC_PURPLE, EMERALD, WARM_AMBER]),
        RNG.uniform(0, 2 * math.pi),
        RNG.randint(1, 2),
        RNG.choice([-1, 1]),
    )
    for _ in range(30)
]


# ---------------------------------------------------------------------------
# Layer 2: Outside City Lights & Rain
# ---------------------------------------------------------------------------
def render_city_and_rain(t: float, win_mask: Image.Image) -> Image.Image:
    """Render twinkling city lights, moving traffic trails, and rain clipped to window."""
    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # Distant city twinkling windows
    for wx, wy, col, phase, freq in CITY_WINDOWS:
        pulse = 0.5 + 0.5 * math.sin(2 * math.pi * (t * freq) + phase)
        alpha = int(45 + 150 * (pulse ** 2))
        d.rectangle([wx, wy, wx + 2, wy + 2], fill=(*col, alpha))

    # Moving distant city traffic light streaks
    for ty, cycles, length, col, x0 in CITY_TRAFFIC:
        frac = (x0 + t * cycles) % 1.0
        cx = int(frac * 550)
        for seg in range(length):
            sx = (cx - seg * (1 if cycles > 0 else -1)) % 550
            a = int(170 * (1.0 - seg / length))
            d.point((sx, ty), fill=(*col, a))
            d.point((sx, ty + 1), fill=(*col, a // 2))

    # Subtle distant hologram pulse around x=350, y=185
    holo_a = int(28 + 22 * math.sin(2 * math.pi * t * 2))
    d.ellipse([334, 165, 376, 215], fill=(*ELECTRIC_PURPLE, holo_a))

    # Diagonal rain streaks outside the glass (exact periodic wrap)
    for rx0, ry0, length, speed_mult, alpha in RAIN_DROPS:
        # Use integer cycle count for exact wrap
        cycles_y = 2 if speed_mult > 1.0 else 1
        ry = (ry0 + t * 380 * cycles_y) % 380
        rx = (rx0 - t * 90 * cycles_y) % 560
        x1, y1 = int(rx), int(ry)
        x2, y2 = int(rx - length * 0.24), int(ry + length)
        d.line([(x1, y1), (x2, y2)], fill=(175, 200, 245, alpha), width=1)

    # Clip strictly to window glass mask
    r, g, b, a = layer.split()
    a = ImageChops.multiply(a, win_mask)
    return Image.merge("RGBA", (r, g, b, a))


# ---------------------------------------------------------------------------
# Layer 3: Static Desk Props (Shadows, Books, Components, Monitors, PC Tower)
# ---------------------------------------------------------------------------
def build_desk_props_layer() -> Image.Image:
    """Create static desk hardware: shadows, books, PCB, monitor frames, keyboard base, PC tower."""
    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # Contact shadows on the desk
    shadows = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadows)
    sd.ellipse([160, 368, 285, 392], fill=(0, 0, 0, 140))  # books shadow
    sd.ellipse([390, 336, 465, 360], fill=(0, 0, 0, 140))  # robotic arm shadow
    sd.ellipse([515, 335, 645, 355], fill=(0, 0, 0, 150))  # keyboard shadow
    sd.ellipse([668, 356, 742, 376], fill=(0, 0, 0, 130))  # PCB shadow
    sd.ellipse([735, 336, 800, 360], fill=(0, 0, 0, 145))  # AI robot shadow
    sd.ellipse([808, 332, 916, 360], fill=(0, 0, 0, 165))  # PC tower shadow
    shadows = shadows.filter(ImageFilter.GaussianBlur(radius=5))
    layer = Image.alpha_composite(layer, shadows)
    d = ImageDraw.Draw(layer)

    # --- Books stack on left desk (x=172..268, y=332..382) ---
    books = [
        (174, 366, 266, 381, (36, 28, 62), ELECTRIC_PURPLE, "SYSTEMS ARCH"),
        (178, 351, 262, 366, (26, 42, 48), EMERALD, "DEEP LEARNING"),
        (184, 337, 256, 351, (48, 34, 24), WARM_AMBER, "ROBOTICS"),
    ]
    for x1, y1, x2, y2, fill_c, stripe_c, title in books:
        d.rectangle([x1, y1, x2, y2], fill=(*fill_c, 255), outline=(65, 70, 95, 255))
        d.rectangle([x1 + 3, y1 + 3, x1 + 9, y2 - 3], fill=(*stripe_c, 230))
        d.text((x1 + 14, y1 + 3), title, font=FONT_BOOK, fill=(215, 222, 235, 230))

    # --- Electronic components / Breadboard PCB (x=672..736, y=342..368) ---
    d.polygon([(674, 344), (732, 344), (738, 366), (670, 366)], fill=(18, 52, 42, 255), outline=(52, 211, 153, 180))
    # IC microcontroller chip
    d.rectangle([692, 349, 712, 359], fill=(20, 22, 30, 255), outline=(130, 140, 160, 255))
    # Jumper wires
    d.line([(682, 352), (686, 342), (695, 349)], fill=(*WARM_AMBER, 230), width=1)
    d.line([(712, 353), (722, 345), (726, 356)], fill=(*ELECTRIC_PURPLE, 230), width=1)
    d.line([(680, 360), (694, 362)], fill=(*EMERALD, 230), width=1)

    # --- Monitor Stand & 3 Monitors ---
    # Central stand pillar & base
    d.rectangle([572, 286, 588, 314], fill=(24, 27, 38, 255), outline=(55, 60, 82, 255))
    d.polygon([(545, 314), (615, 314), (625, 320), (535, 320)], fill=(20, 23, 33, 255), outline=(70, 75, 100, 255))
    # Support arms to left & right monitors
    d.line([(572, 245), (450, 240)], fill=(28, 32, 46, 255), width=5)
    d.line([(588, 245), (710, 240)], fill=(28, 32, 46, 255), width=5)

    # Left angled monitor frame
    d.polygon([(386, 176), (496, 184), (496, 284), (386, 280)], fill=(16, 18, 28, 255), outline=(168, 85, 247, 170))
    # Center main monitor frame
    d.rectangle([502, 168, 658, 288], fill=(14, 16, 25, 255), outline=(168, 85, 247, 210))
    # Right angled monitor frame
    d.polygon([(664, 184), (774, 176), (774, 280), (664, 284)], fill=(16, 18, 28, 255), outline=(52, 211, 153, 170))

    # --- Mechanical Keyboard Base (x=522..638, y=300..320) ---
    d.polygon([(526, 300), (634, 300), (642, 320), (518, 320)], fill=(18, 20, 30, 255), outline=(80, 88, 120, 255))

    # --- Illuminated Desktop PC Tower (x=814..906, y=182..346) ---
    # Main chassis
    d.rectangle([814, 182, 906, 346], fill=(16, 18, 28, 255), outline=(68, 74, 98, 255))
    # Front bevel panel
    d.rectangle([886, 184, 905, 344], fill=(22, 25, 38, 255))
    # Tempered glass side window
    d.rectangle([820, 192, 880, 332], fill=(10, 12, 20, 255), outline=(168, 85, 247, 160))
    # Internal components: GPU, AIO cooler, RAM
    d.rectangle([824, 266, 874, 280], fill=(28, 32, 46, 255), outline=(168, 85, 247, 190))  # GPU
    d.rectangle([842, 222, 858, 238], fill=(24, 28, 42, 255), outline=(52, 211, 153, 210))   # AIO pump
    for rx in (862, 866, 870):
        d.line([(rx, 218), (rx, 244)], fill=(*ELECTRIC_PURPLE, 220), width=2)  # RAM sticks
    # Tower feet
    d.rectangle([818, 346, 834, 350], fill=(30, 34, 48, 255))
    d.rectangle([886, 346, 902, 350], fill=(30, 34, 48, 255))

    return layer


# ---------------------------------------------------------------------------
# Layer 4: Animated Monitors, Mechanical Keyboard RGB & PC Indicators
# ---------------------------------------------------------------------------
CODE_LINES = [
    ("def train_agent(env, epochs=128):", ELECTRIC_PURPLE),
    ("    model = NeuralPolicy(dim=512)", SOFT_WHITE),
    ("    opt = AdamW(model.params(), lr=3e-4)", SLATE_TEXT),
    ("    for step in range(epochs):", WARM_AMBER),
    ("        state = env.observe_sensors()", EMERALD),
    ("        action = model.forward(state)", SOFT_WHITE),
    ("        reward, next_s = env.step(action)", SLATE_TEXT),
    ("        loss = compute_ppo_loss(reward)", ELECTRIC_PURPLE),
    ("        opt.zero_grad(); loss.backward()", SOFT_WHITE),
    ("        if step % 16 == 0:", WARM_AMBER),
    ("            log_metrics(step, loss)", EMERALD),
    ("    return model.export_onnx()", ELECTRIC_PURPLE),
]


def render_monitors_and_tech(t: float, frame_idx: int) -> Image.Image:
    """Render scrolling code, blinking cursors, neural graphs, keyboard RGB, PC fans/LEDs."""
    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # --- Center Monitor Screen (507, 173, 653, 283) ---
    d.rectangle([507, 173, 653, 283], fill=(10, 12, 22, 255))
    # Top editor tab bar
    d.rectangle([507, 173, 653, 183], fill=(22, 20, 40, 255))
    d.rectangle([510, 175, 558, 183], fill=(34, 28, 62, 255))
    d.text((514, 174), "agent.py", font=FONT_CODE_SM, fill=(*EMERALD, 255))

    # Scrolling code lines (seamless wrap every 144 frames: 1 full cycle of 12 lines)
    scroll_px = int((t * len(CODE_LINES) * 10)) % (len(CODE_LINES) * 10)
    code_area_top = 185
    code_area_bot = 256
    for row in range(-1, 8):
        idx = (row + scroll_px // 10) % len(CODE_LINES)
        y = code_area_top + row * 10 - (scroll_px % 10)
        if code_area_top - 4 <= y <= code_area_bot - 8:
            text, col = CODE_LINES[idx]
            d.text((512, y), text[:27], font=FONT_CODE_SM, fill=(*col, 240))

    # Bottom terminal pane on center monitor
    d.rectangle([507, 258, 653, 283], fill=(8, 10, 16, 255))
    d.line([(507, 258), (653, 258)], fill=(168, 85, 247, 140), width=1)
    d.text((512, 261), "$ python train.py --gpu", font=FONT_CODE_SM, fill=(*EMERALD, 240))
    d.text((512, 271), "> epoch 128/128 [OK]", font=FONT_CODE_SM, fill=(*SLATE_TEXT, 220))
    # Blinking terminal cursor (12 cycles in 144 frames -> exact)
    if (frame_idx // 6) % 2 == 0:
        d.rectangle([606, 272, 611, 279], fill=(*EMERALD, 255))

    # --- Left Monitor Screen (391..491, 182..277) ---
    d.polygon([(391, 182), (491, 189), (491, 277), (391, 274)], fill=(11, 14, 26, 255))
    # Neural network nodes + animated data pulses
    nodes_l = [(410, 204), (410, 224), (410, 244)]
    nodes_m = [(442, 198), (442, 218), (442, 238), (442, 254)]
    nodes_r = [(472, 214), (472, 238)]
    for x1, y1 in nodes_l:
        for x2, y2 in nodes_m:
            d.line([(x1, y1), (x2, y2)], fill=(168, 85, 247, 90), width=1)
    for x1, y1 in nodes_m:
        for x2, y2 in nodes_r:
            d.line([(x1, y1), (x2, y2)], fill=(52, 211, 153, 90), width=1)
    # Travelling pulse dot along edges
    p_frac = (t * 4) % 1.0
    for idx, ((x1, y1), (x2, y2)) in enumerate(zip(nodes_l, nodes_m)):
        px = int(x1 + (x2 - x1) * p_frac)
        py = int(y1 + (y2 - y1) * p_frac)
        d.ellipse([px - 1, py - 1, px + 1, py + 1], fill=(*WARM_AMBER, 240))
    for nx, ny in nodes_l + nodes_m + nodes_r:
        d.ellipse([nx - 3, ny - 3, nx + 3, ny + 3], fill=(*ELECTRIC_PURPLE, 240), outline=(*SOFT_WHITE, 200))
    d.text((396, 261), "NET: 99.2%", font=FONT_CODE_SM, fill=(*EMERALD, 235))

    # --- Right Monitor Screen (669..769, 189..277) ---
    d.polygon([(669, 189), (769, 182), (769, 274), (669, 277)], fill=(11, 14, 26, 255))
    # Moving kinematics / signal waveform
    pts = []
    for dx in range(0, 92, 3):
        wx = 673 + dx
        wy = int(218 + 14 * math.sin(dx * 0.14 - 2 * math.pi * t * 3) * math.cos(dx * 0.05 + 2 * math.pi * t))
        pts.append((wx, wy))
    d.line(pts, fill=(*EMERALD, 240), width=2)
    # Scrolling status lines + blinking cursor
    d.text((674, 244), "ARM_IK: READY", font=FONT_CODE_SM, fill=(*WARM_AMBER, 230))
    d.text((674, 255), "VISION: ACTIVE", font=FONT_CODE_SM, fill=(*ELECTRIC_PURPLE, 230))
    if (frame_idx // 8) % 2 == 0:
        d.rectangle([742, 256, 747, 263], fill=(*WARM_AMBER, 255))

    # --- Mechanical Keyboard RGB Keycaps ---
    for row_i, ky in enumerate((303, 308, 313)):
        for col_i in range(14):
            kx = 530 + col_i * 7 - row_i * 1
            wave = 0.5 + 0.5 * math.sin(2 * math.pi * (t * 2 - col_i / 14.0))
            col = ELECTRIC_PURPLE if wave > 0.5 else EMERALD
            if row_i == 2 and 4 <= col_i <= 9:
                # Spacebar
                if col_i == 4:
                    d.rectangle([kx, ky, kx + 38, ky + 3], fill=(*WARM_AMBER, 210))
                continue
            d.rectangle([kx, ky, kx + 5, ky + 3], fill=(*col, int(140 + 100 * wave)))

    # --- PC Tower Animated Fans & Front Panel Indicators ---
    fan_angle = 2 * math.pi * t * 6
    for fy in (212, 242, 304):
        fx = 830 if fy < 260 else 862
        r = 10
        glow = int(130 + 90 * (0.5 + 0.5 * math.sin(2 * math.pi * t * 2)))
        d.ellipse([fx - r, fy - r, fx + r, fy + r], outline=(*ELECTRIC_PURPLE, glow), width=2)
        for blade in range(3):
            a = fan_angle + blade * (2 * math.pi / 3)
            d.line(
                [(fx, fy), (int(fx + (r - 2) * math.cos(a)), int(fy + (r - 2) * math.sin(a)))],
                fill=(*EMERALD, 210),
                width=1,
            )
    # Front-panel animated LED bars
    for i in range(4):
        active = ((frame_idx // 4 + i) % 4) == 0
        c = EMERALD if active else ELECTRIC_PURPLE
        a = 245 if active else 95
        d.rectangle([892, 200 + i * 10, 899, 204 + i * 10], fill=(*c, a))

    # --- Breadboard PCB Blinking LEDs ---
    if (frame_idx // 5) % 2 == 0:
        d.ellipse([678, 348, 683, 353], fill=(*EMERALD, 255))
    if (frame_idx // 9) % 2 == 1:
        d.ellipse([722, 350, 727, 355], fill=(*WARM_AMBER, 255))

    return layer


# ---------------------------------------------------------------------------
# Layer 5: Animated Robotic Arm & Small AI Robot
# ---------------------------------------------------------------------------
def render_robotics(t: float, frame_idx: int) -> Image.Image:
    """Render articulated robotic arm and small AI companion robot with animated eyes."""
    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # --- Articulated Robotic Arm on Left-Center Desk (base ~398, 342) ---
    bx, by = 398, 342
    # Base turret
    d.polygon([(bx - 18, by + 6), (bx + 18, by + 6), (bx + 12, by - 6), (bx - 12, by - 6)], fill=(30, 34, 48, 255), outline=(85, 92, 120, 255))

    theta1 = -1.25 + 0.25 * math.sin(2 * math.pi * t * 1)
    theta2 = 0.85 + 0.35 * math.sin(2 * math.pi * t * 2 + 0.6)
    l1, l2 = 42, 34

    jx = int(bx + l1 * math.cos(theta1))
    jy = int((by - 6) + l1 * math.sin(theta1))
    ex = int(jx + l2 * math.cos(theta1 + theta2))
    ey = int(jy + l2 * math.sin(theta1 + theta2))

    # Arm segments
    d.line([(bx, by - 6), (jx, jy)], fill=(45, 50, 70, 255), width=7)
    d.line([(bx, by - 6), (jx, jy)], fill=(75, 82, 110, 255), width=2)
    d.line([(jx, jy), (ex, ey)], fill=(38, 42, 60, 255), width=5)
    d.line([(jx, jy), (ex, ey)], fill=(168, 85, 247, 180), width=1)

    # Joint servos with warm amber LEDs
    for px, py, rad in [(bx, by - 6, 5), (jx, jy, 4), (ex, ey, 3)]:
        d.ellipse([px - rad, py - rad, px + rad, py + rad], fill=(22, 24, 34, 255), outline=(*WARM_AMBER, 240))
        d.point((px, py), fill=(*WARM_AMBER, 255))

    # Gripper claws opening/closing subtly
    claw_open = 4 + int(3 * (0.5 + 0.5 * math.sin(2 * math.pi * t * 2)))
    d.line([(ex, ey), (ex + 8, ey - claw_open)], fill=(200, 210, 230, 255), width=2)
    d.line([(ex, ey), (ex + 8, ey + claw_open)], fill=(200, 210, 230, 255), width=2)
    d.point((ex + 8, ey), fill=(*EMERALD, 255))

    # --- Small AI-Powered Robot (x=744..790, y=288..346) ---
    rx, ry = 767, 316
    # Subtle hover/idle bob (1px)
    bob = int(round(1.2 * math.sin(2 * math.pi * t * 2)))
    ry += bob

    # Antenna
    d.line([(rx, ry - 26), (rx, ry - 36)], fill=(140, 150, 180, 255), width=2)
    ant_a = int(140 + 115 * (0.5 + 0.5 * math.sin(2 * math.pi * t * 3)))
    d.ellipse([rx - 3, ry - 39, rx + 3, ry - 33], fill=(*EMERALD, ant_a))

    # Rounded head
    d.rounded_rectangle([rx - 18, ry - 26, rx + 18, ry - 2], radius=6, fill=(28, 32, 48, 255), outline=(168, 85, 247, 210))
    # Visor screen
    d.rounded_rectangle([rx - 14, ry - 22, rx + 14, ry - 6], radius=4, fill=(10, 12, 20, 255))

    # Animated expressive eyes (blink + look left/right)
    eye_dx = int(round(2.0 * math.sin(2 * math.pi * t * 1)))
    is_blink = (frame_idx % 48) in (45, 46)
    if is_blink:
        d.line([(rx - 10 + eye_dx, ry - 14), (rx - 4 + eye_dx, ry - 14)], fill=(*EMERALD, 255), width=2)
        d.line([(rx + 4 + eye_dx, ry - 14), (rx + 10 + eye_dx, ry - 14)], fill=(*EMERALD, 255), width=2)
    else:
        d.rounded_rectangle([rx - 10 + eye_dx, ry - 17, rx - 4 + eye_dx, ry - 11], radius=2, fill=(*EMERALD, 255))
        d.rounded_rectangle([rx + 4 + eye_dx, ry - 17, rx + 10 + eye_dx, ry - 11], radius=2, fill=(*EMERALD, 255))

    # Torso & chest core LED
    d.rounded_rectangle([rx - 14, ry, rx + 14, ry + 24], radius=4, fill=(24, 28, 42, 255), outline=(75, 82, 110, 255))
    d.ellipse([rx - 4, ry + 7, rx + 4, ry + 15], fill=(*ELECTRIC_PURPLE, ant_a), outline=(*SOFT_WHITE, 180))
    # Little side arms
    d.rounded_rectangle([rx - 19, ry + 3, rx - 14, ry + 18], radius=2, fill=(38, 42, 62, 255))
    d.rounded_rectangle([rx + 14, ry + 3, rx + 19, ry + 18], radius=2, fill=(38, 42, 62, 255))

    return layer


# ---------------------------------------------------------------------------
# Layer 6: Male Developer in Black Hoodie (Viewed from Behind) + Typing Hands
# ---------------------------------------------------------------------------
def render_developer(t: float, frame_idx: int) -> Image.Image:
    """Render male developer in black hoodie from behind with typing hand motion."""
    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # Ergonomic chair back behind/around lower torso
    d.rounded_rectangle([534, 336, 626, 420], radius=14, fill=(18, 20, 30, 255), outline=(45, 50, 72, 255))

    # Subtle breathing/posture sway (1px)
    sway = int(round(1.0 * math.sin(2 * math.pi * t * 1)))

    # Typing hand offsets (alternating left/right micro-motion)
    l_hand_dy = -2 if (frame_idx // 3) % 2 == 0 else 0
    r_hand_dy = -2 if ((frame_idx + 2) // 3) % 2 == 0 else 0
    l_hand_dx = int(round(2.5 * math.sin(2 * math.pi * t * 4)))
    r_hand_dx = int(round(2.5 * math.cos(2 * math.pi * t * 4)))

    # Left & Right Forearms / Hoodie Sleeves reaching forward onto mechanical keyboard (y~308..318)
    d.polygon(
        [(508, 368 + sway), (530, 356 + sway), (558 + l_hand_dx, 308 + l_hand_dy), (544 + l_hand_dx, 316 + l_hand_dy)],
        fill=(14, 15, 22, 255),
        outline=(48, 52, 74, 255),
    )
    d.polygon(
        [(652, 368 + sway), (630, 356 + sway), (602 + r_hand_dx, 308 + r_hand_dy), (616 + r_hand_dx, 316 + r_hand_dy)],
        fill=(14, 15, 22, 255),
        outline=(48, 52, 74, 255),
    )
    # Hands on keyboard
    d.ellipse([546 + l_hand_dx, 306 + l_hand_dy, 560 + l_hand_dx, 316 + l_hand_dy], fill=(168, 130, 108, 255))
    d.ellipse([600 + r_hand_dx, 306 + r_hand_dy, 614 + r_hand_dx, 316 + r_hand_dy], fill=(168, 130, 108, 255))

    # Black hoodie torso & shoulders
    d.polygon(
        [
            (504, 420),
            (510, 364 + sway),
            (532, 342 + sway),
            (628, 342 + sway),
            (650, 364 + sway),
            (656, 420),
        ],
        fill=(13, 14, 21, 255),
        outline=(38, 40, 56, 255),
    )
    # Subtle hoodie seam & fold shading
    d.line([(538, 348 + sway), (546, 405)], fill=(24, 26, 38, 255), width=2)
    d.line([(622, 348 + sway), (614, 405)], fill=(24, 26, 38, 255), width=2)
    d.line([(580, 354 + sway), (580, 418)], fill=(20, 22, 32, 255), width=1)

    # Hoodie hood resting around shoulders/neck
    d.polygon(
        [(544, 344 + sway), (580, 332 + sway), (616, 344 + sway), (602, 358 + sway), (558, 358 + sway)],
        fill=(18, 20, 30, 255),
        outline=(55, 58, 80, 255),
    )

    # Head & dark hair (viewed from behind)
    d.ellipse([558, 292 + sway, 602, 338 + sway], fill=(16, 17, 24, 255), outline=(45, 48, 68, 255))
    # Subtle purple/emerald rim light from monitors on top/sides of hair & shoulders
    d.arc([558, 292 + sway, 602, 338 + sway], start=195, end=345, fill=(*ELECTRIC_PURPLE, 170), width=2)
    d.line([(511, 363 + sway), (532, 342 + sway)], fill=(*WARM_AMBER, 110), width=2)
    d.line([(628, 342 + sway), (649, 363 + sway)], fill=(*EMERALD, 110), width=2)

    return layer


# ---------------------------------------------------------------------------
# Layer 7: Atmospheric Lighting, Breathing Neon & Floating Data Particles
# ---------------------------------------------------------------------------
def render_lighting_and_particles(t: float) -> Image.Image:
    """Render breathing neon illumination, monitor glow, and floating data particles."""
    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    breath = 0.5 + 0.5 * math.sin(2 * math.pi * t * 2)

    # Soft breathing neon glow around monitors & PC tower
    glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([470, 155, 690, 305], fill=(*ELECTRIC_PURPLE, int(20 + 18 * breath)))
    gd.ellipse([800, 185, 920, 345], fill=(*EMERALD, int(14 + 14 * breath)))
    gd.ellipse([270, 195, 420, 310], fill=(*WARM_AMBER, int(14 + 10 * breath)))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=24))
    layer = Image.alpha_composite(layer, glow)
    d = ImageDraw.Draw(layer)

    # Floating data particles (exact periodic vertical & horizontal wrap)
    for px0, py0, col, phase, size, dir_x in DATA_PARTICLES:
        py = (py0 - t * 340) % HEIGHT
        px = (px0 + dir_x * math.sin(2 * math.pi * t * 2 + phase) * 14) % WIDTH
        alpha = int(110 + 110 * (0.5 + 0.5 * math.sin(2 * math.pi * t * 3 + phase)))
        d.ellipse([int(px), int(py), int(px) + size, int(py) + size], fill=(*col, alpha))

    return layer


# ---------------------------------------------------------------------------
# Layer 8: Cinematic Name Reveal & Typography
# ---------------------------------------------------------------------------
def render_typography(t: float, frame_idx: int) -> Image.Image:
    """Render prominent name, subtitle, tagline with cinematic reveal & seamless loop."""
    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))

    # Text anchor on the upper-right dark architectural wall
    x0 = 675
    y_name = 46
    y_sub = 104
    y_tag = 130

    # Build static crisp text plate first
    txt_plate = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    td = ImageDraw.Draw(txt_plate)

    # Subtle glow behind ARYAN KUMAR
    glow_txt = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gtd = ImageDraw.Draw(glow_txt)
    breath = 0.5 + 0.5 * math.sin(2 * math.pi * t * 2)
    gtd.text((x0, y_name), "ARYAN KUMAR", font=FONT_NAME, fill=(*ELECTRIC_PURPLE, int(110 + 70 * breath)))
    glow_txt = glow_txt.filter(ImageFilter.GaussianBlur(radius=6))
    txt_plate = Image.alpha_composite(txt_plate, glow_txt)
    td = ImageDraw.Draw(txt_plate)

    td.text((x0, y_name), "ARYAN KUMAR", font=FONT_NAME, fill=(*SOFT_WHITE, 255))
    td.text(
        (x0 + 2, y_sub),
        "AI  •  SOFTWARE ENGINEERING  •  INTELLIGENT SYSTEMS",
        font=FONT_SUBTITLE,
        fill=(*EMERALD, 245),
    )
    td.text(
        (x0 + 2, y_tag),
        "Building technology that matters.",
        font=FONT_TAGLINE,
        fill=(*WARM_AMBER, 235),
    )

    # Cinematic reveal sweep in frames 0..18, full crisp hold 19..133, smooth reset sweep 134..143
    if frame_idx <= 18:
        progress = frame_idx / 18.0
        reveal_x = int(x0 + progress * 540)
        mask = Image.new("L", (WIDTH, HEIGHT), 0)
        md = ImageDraw.Draw(mask)
        md.rectangle([0, 0, reveal_x, HEIGHT], fill=255)
        r, g, b, a = txt_plate.split()
        a = ImageChops.multiply(a, mask)
        txt_plate = Image.merge("RGBA", (r, g, b, a))

        # Bright vertical light-bar leading edge during reveal
        ld = ImageDraw.Draw(layer)
        ld.line([(reveal_x, y_name - 4), (reveal_x, y_tag + 22)], fill=(*ELECTRIC_PURPLE, 220), width=3)
        ld.line([(reveal_x, y_name - 4), (reveal_x, y_tag + 22)], fill=(*SOFT_WHITE, 240), width=1)

    layer = Image.alpha_composite(layer, txt_plate)

    # Animated accent underline bar under ARYAN KUMAR
    ld = ImageDraw.Draw(layer)
    bar_w = 340 if frame_idx > 18 else int(340 * (frame_idx / 18.0))
    ld.rectangle([x0 + 2, y_name + 52, x0 + 2 + bar_w, y_name + 54], fill=(*ELECTRIC_PURPLE, 210))
    # Travelling highlight pulse along the underline
    pulse_x = x0 + 2 + int(((t * 2) % 1.0) * max(1, bar_w - 28))
    if bar_w > 30:
        ld.rectangle([pulse_x, y_name + 52, pulse_x + 28, y_name + 54], fill=(*SOFT_WHITE, 240))

    return layer


# ---------------------------------------------------------------------------
# Main Composition & Export Pipeline
# ---------------------------------------------------------------------------
def compose_frame(
    frame_idx: int,
    bg_base: Image.Image,
    win_mask: Image.Image,
    desk_props: Image.Image,
) -> Image.Image:
    t = frame_idx / float(NUM_FRAMES)
    frame = bg_base.copy()
    frame = Image.alpha_composite(frame, render_city_and_rain(t, win_mask))
    frame = Image.alpha_composite(frame, desk_props)
    frame = Image.alpha_composite(frame, render_monitors_and_tech(t, frame_idx))
    frame = Image.alpha_composite(frame, render_robotics(t, frame_idx))
    frame = Image.alpha_composite(frame, render_developer(t, frame_idx))
    frame = Image.alpha_composite(frame, render_lighting_and_particles(t))
    frame = Image.alpha_composite(frame, render_typography(t, frame_idx))
    return frame.convert("RGB")


def export_media(frames_dir: Path) -> None:
    """Encode preview.mp4 and optimized hero-banner.gif using FFmpeg."""
    input_pattern = str(frames_dir / "frame_%04d.png")

    # 1. Local MP4 preview (H.264)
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

    # 2. Optimized GIF (< 4 MB target)
    palette_path = frames_dir / "palette.png"
    for max_colors in (256, 192, 144, 112):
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
            "-lavfi", "paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle",
            "-loop", "0",
            str(OUT_GIF),
        ]
        subprocess.run(cmd_gif, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

        size_mb = OUT_GIF.stat().st_size / (1024 * 1024)
        print(f"GIF encoded with max_colors={max_colors}: {size_mb:.2f} MB")
        if size_mb <= 3.95:
            break


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    if not BG_BASE_PATH.exists():
        print(f"Error: missing base background at {BG_BASE_PATH}", file=sys.stderr)
        sys.exit(1)

    print("Building static layers...")
    bg_base, win_mask = build_background_and_window_mask()
    desk_props = build_desk_props_layer()

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        print(f"Rendering {NUM_FRAMES} frames at {WIDTH}x{HEIGHT} ({FPS} FPS)...")
        for i in range(NUM_FRAMES):
            rgb = compose_frame(i, bg_base, win_mask, desk_props)
            rgb.save(tmp_path / f"frame_{i:04d}.png", optimize=False)
            if i == 45:
                rgb.save(OUT_PNG, optimize=True)

        print("Encoding MP4 and optimized GIF via FFmpeg...")
        export_media(tmp_path)

    print("Done:")
    print(f"  PNG: {OUT_PNG} ({OUT_PNG.stat().st_size / 1024:.1f} KB)")
    print(f"  GIF: {OUT_GIF} ({OUT_GIF.stat().st_size / (1024 * 1024):.2f} MB)")
    print(f"  MP4: {OUT_MP4} ({OUT_MP4.stat().st_size / (1024 * 1024):.2f} MB)")


if __name__ == "__main__":
    main()
