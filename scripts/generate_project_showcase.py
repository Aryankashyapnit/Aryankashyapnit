"""
Generate the Animated Engineering Project Showcase (Phase 4).

Outputs:
  - assets/projects/section-header.gif  (1280x120)
  - assets/projects/repairlens.gif/.png (1280x380 flagship)
  - assets/projects/aura-robotics.gif/.png (620x320)
  - assets/projects/ecosort-ai.gif/.png    (620x320)
  - assets/projects/schemesaathi.gif/.png  (620x320)
  - assets/projects/consulto.gif/.png      (620x320)
  - assets/projects/my-portfolio.gif/.png  (620x320, uses real screenshots)
  - assets/projects/preview/*.mp4          (local previews)
"""

from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# Palette & Fonts
# ---------------------------------------------------------------------------
FPS = 12
DEEP_CHARCOAL = (11, 13, 20)      # #0B0D14
MIDNIGHT_PURPLE = (24, 19, 43)    # #18132B
PANEL_DARK = (15, 17, 29)
ELECTRIC_PURPLE = (168, 85, 247)  # #A855F7
WARM_AMBER = (245, 158, 11)       # #F59E0B
EMERALD = (52, 211, 153)          # #34D399
SOFT_WHITE = (241, 245, 249)
SLATE_TEXT = (190, 202, 222)

ROOT_DIR = Path(__file__).resolve().parent.parent
PROJ_DIR = ROOT_DIR / "assets" / "projects"
SOURCES_DIR = PROJ_DIR / "sources"
PREVIEW_DIR = PROJ_DIR / "preview"


def load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    for path in (
        Path("C:/Windows/Fonts") / name,
        Path("C:/Windows/Fonts/segoeui.ttf"),
        Path("C:/Windows/Fonts/consola.ttf"),
    ):
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


FONT_H1 = load_font("bahnschrift.ttf", 30)
FONT_H2 = load_font("bahnschrift.ttf", 22)
FONT_H3 = load_font("bahnschrift.ttf", 18)
FONT_SUB = load_font("segoeui.ttf", 13)
FONT_MONO = load_font("consola.ttf", 11)
FONT_MONO_B = load_font("consolab.ttf", 11)
FONT_MONO_SM = load_font("consola.ttf", 10)


def encode_gif_and_mp4(
    frames_dir: Path,
    fps: int,
    out_gif: Path,
    out_mp4: Path,
    max_mb: float,
) -> None:
    pattern = str(frames_dir / "frame_%04d.png")
    subprocess.run(
        [
            "ffmpeg", "-y", "-framerate", str(fps), "-i", pattern,
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", str(out_mp4),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    pal = frames_dir / "palette.png"
    for max_colors in (144, 112, 84, 64):
        subprocess.run(
            [
                "ffmpeg", "-y", "-framerate", str(fps), "-i", pattern,
                "-vf", f"palettegen=max_colors={max_colors}:stats_mode=diff", str(pal),
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-framerate", str(fps), "-i", pattern, "-i", str(pal),
                "-lavfi", "paletteuse=dither=none:diff_mode=rectangle", "-loop", "0", str(out_gif),
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        if out_gif.stat().st_size / (1024 * 1024) <= max_mb:
            break


def draw_grid_bg(w: int, h: int) -> Image.Image:
    img = Image.new("RGBA", (w, h), (*DEEP_CHARCOAL, 255))
    d = ImageDraw.Draw(img)
    for x in range(0, w, 32):
        d.line([(x, 0), (x, h)], fill=(20, 22, 36, 95), width=1)
    for y in range(0, h, 32):
        d.line([(0, y), (w, y)], fill=(20, 22, 36, 95), width=1)
    return img


# ---------------------------------------------------------------------------
# 1. Section Header (1280 x 120)
# ---------------------------------------------------------------------------
def render_section_header(i: int, n_frames: int) -> Image.Image:
    w, h = 1280, 120
    t = i / float(n_frames)
    img = draw_grid_bg(w, h)
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([12, 8, w - 12, h - 8], radius=8, fill=(*MIDNIGHT_PURPLE, 210), outline=(*ELECTRIC_PURPLE, 160))
    # Circuit traces on left & right
    for y in (36, 60, 84):
        d.line([(28, y), (190, y)], fill=(*ELECTRIC_PURPLE, 80), width=1)
        d.line([(w - 190, y), (w - 28, y)], fill=(*ELECTRIC_PURPLE, 80), width=1)
        px_l = 28 + int(((t * 2 + y * 0.01) % 1.0) * 160)
        px_r = w - 28 - int(((t * 2 + y * 0.01) % 1.0) * 160)
        d.ellipse([px_l - 2, y - 2, px_l + 2, y + 2], fill=(*EMERALD, 240))
        d.ellipse([px_r - 2, y - 2, px_r + 2, y + 2], fill=(*WARM_AMBER, 240))

    title = "SELECTED ENGINEERING PROJECTS"
    sub = "From ideas to working systems."
    tw = d.textlength(title, font=FONT_H1)
    sw = d.textlength(sub, font=FONT_SUB)
    d.text(((w - tw) / 2, 26), title, font=FONT_H1, fill=(*SOFT_WHITE, 255))
    d.text(((w - sw) / 2, 66), sub, font=FONT_SUB, fill=(*EMERALD, 240))

    # Scanning underline bar
    bar_x0 = int((w - 380) / 2)
    d.line([(bar_x0, 92), (bar_x0 + 380, 92)], fill=(*ELECTRIC_PURPLE, 110), width=2)
    sx = bar_x0 + int(t * 340)
    d.line([(sx, 92), (sx + 40, 92)], fill=(*SOFT_WHITE, 240), width=2)
    return img.convert("RGB")


# ---------------------------------------------------------------------------
# 2. Flagship: RepairLens (1280 x 380)
# ---------------------------------------------------------------------------
def render_repairlens(i: int, n_frames: int) -> Image.Image:
    w, h = 1280, 380
    t = i / float(n_frames)
    img = draw_grid_bg(w, h)
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([12, 10, w - 12, h - 10], radius=10, fill=(*PANEL_DARK, 235), outline=(*ELECTRIC_PURPLE, 180), width=2)
    # Header bar
    d.text((34, 24), "REPAIRLENS", font=FONT_H2, fill=(*SOFT_WHITE, 255))
    d.text((178, 29), "// FLAGSHIP UNIVERSAL DEVICE DIAGNOSTICS", font=FONT_MONO_B, fill=(*ELECTRIC_PURPLE, 240))
    # Clear conceptual label
    d.rounded_rectangle([948, 22, 1244, 46], radius=4, fill=(*MIDNIGHT_PURPLE, 240), outline=(*WARM_AMBER, 180))
    d.text((960, 28), "CONCEPTUAL DIAGNOSTIC VISUALIZATION", font=FONT_MONO_SM, fill=(*WARM_AMBER, 245))

    # --- Left: Animated Smartphone Mockup scanning a PCB ---
    px, py, pw, ph = 52, 72, 176, 276
    d.rounded_rectangle([px, py, px + pw, py + ph], radius=18, fill=(18, 20, 34, 255), outline=(*ELECTRIC_PURPLE, 210), width=2)
    d.rounded_rectangle([px + 10, py + 16, px + pw - 10, py + ph - 16], radius=10, fill=(10, 14, 22, 255))
    # PCB inside phone viewport
    bx1, by1, bx2, by2 = px + 22, py + 44, px + pw - 22, py + 196
    d.rectangle([bx1, by1, bx2, by2], fill=(16, 48, 38, 255), outline=(*EMERALD, 160))
    # PCB traces & components
    d.rectangle([bx1 + 36, by1 + 44, bx1 + 76, by1 + 84], fill=(22, 24, 34, 255), outline=(*SLATE_TEXT, 200))
    d.rectangle([bx1 + 14, by1 + 18, bx1 + 34, by1 + 34], fill=(34, 36, 52, 255), outline=(*WARM_AMBER, 220))
    d.ellipse([bx1 + 86, by1 + 98, bx1 + 106, by1 + 118], fill=(28, 32, 46, 255), outline=(*ELECTRIC_PURPLE, 220))
    d.line([(bx1 + 24, by1 + 34), (bx1 + 44, by1 + 44)], fill=(*EMERALD, 200), width=1)
    d.line([(bx1 + 76, by1 + 64), (bx1 + 96, by1 + 98)], fill=(*EMERALD, 200), width=1)
    # Moving scan line
    scan_y = by1 + int((0.5 + 0.5 * math.sin(2 * math.pi * t * 2)) * (by2 - by1))
    d.line([(bx1, scan_y), (bx2, scan_y)], fill=(*EMERALD, 245), width=2)
    # Detection tag
    d.rectangle([bx1 + 12, by1 + 16, bx1 + 36, by1 + 36], outline=(*WARM_AMBER, 255), width=1)
    d.text((px + 22, py + 208), "SCAN: VRM_IC_04", font=FONT_MONO_SM, fill=(*EMERALD, 240))
    d.text((px + 22, py + 224), "MODE: MULTIMODAL", font=FONT_MONO_SM, fill=(*SLATE_TEXT, 220))

    # --- Center: Architecture Pipeline (Vision -> C++17 Engine -> Safety) ---
    stages = [
        (290, 120, "1. VISION INPUT", "Multimodal Frame", ELECTRIC_PURPLE),
        (515, 120, "2. C++17 ENGINE", "Fault Graph & Rules", EMERALD),
        (740, 120, "3. SAFETY LAYER", "Hazard Isolation", WARM_AMBER),
    ]
    active_stage = int(t * 3) % 3
    for idx, (sx, sy, stitle, ssub, scol) in enumerate(stages):
        is_act = idx == active_stage
        d.rounded_rectangle([sx, sy, sx + 175, sy + 78], radius=8, fill=(*MIDNIGHT_PURPLE, 240), outline=(*scol, 250 if is_act else 120), width=2 if is_act else 1)
        d.text((sx + 14, sy + 16), stitle, font=FONT_MONO_B, fill=(*scol, 255))
        d.text((sx + 14, sy + 40), ssub, font=FONT_MONO_SM, fill=(*SOFT_WHITE, 230))
        if idx < 2:
            nx = sx + 175
            d.line([(nx, sy + 39), (nx + 50, sy + 39)], fill=(*ELECTRIC_PURPLE, 150), width=2)
            pkt_x = nx + int(((t * 3) % 1.0) * 50)
            d.ellipse([pkt_x - 3, sy + 36, pkt_x + 3, sy + 42], fill=(*EMERALD, 255))

    # Connection from Phone -> Stage 1
    d.line([(px + pw, 159), (290, 159)], fill=(*EMERALD, 150), width=2)

    # Safety classification & C++ engine status panel
    d.rounded_rectangle([290, 224, 915, 340], radius=8, fill=(12, 14, 24, 245), outline=(*ELECTRIC_PURPLE, 120))
    d.text((308, 236), "DIAGNOSTIC & SAFETY PIPELINE", font=FONT_MONO_B, fill=(*ELECTRIC_PURPLE, 240))
    checks = [
        ("HIGH VOLTAGE CHECK", "ISOLATE MAINS FIRST", WARM_AMBER, 0),
        ("C++17 GRAPH SOLVER", "SHORT-CIRCUIT TRACE", EMERALD, 1),
        ("THERMAL / CAPACITOR", "DISCHARGE VERIFIED", EMERALD, 2),
    ]
    for ci, (cname, cval, ccol, _) in enumerate(checks):
        cy_row = 262 + ci * 24
        dot_a = 255 if ((i // 4 + ci) % 3 == 0) else 120
        d.ellipse([310, cy_row + 3, 318, cy_row + 11], fill=(*ccol, dot_a))
        d.text((328, cy_row), cname, font=FONT_MONO_B, fill=(*SOFT_WHITE, 235))
        d.text((530, cy_row), f"[{cval}]", font=FONT_MONO, fill=(*ccol, 235))

    # --- Right: Stack & Summary ---
    d.rounded_rectangle([948, 72, 1244, 340], radius=8, fill=(*MIDNIGHT_PURPLE, 210), outline=(*EMERALD, 130))
    d.text((966, 88), "VERIFIED STACK", font=FONT_MONO_B, fill=(*EMERALD, 245))
    stack_lines = [
        "• Flutter / Dart (Mobile)",
        "• Python / FastAPI (API)",
        "• C++17 / CMake (Engine)",
        "• Gemini API (Vision)",
        "• PostgreSQL / Docker",
    ]
    for si, line in enumerate(stack_lines):
        d.text((966, 118 + si * 24), line, font=FONT_MONO, fill=(*SLATE_TEXT, 240))
    d.text((966, 265), "Repository: 267 files", font=FONT_MONO_SM, fill=(*WARM_AMBER, 230))
    d.text((966, 286), "Status: Active Architecture", font=FONT_MONO_SM, fill=(*EMERALD, 230))

    return img.convert("RGB")


# ---------------------------------------------------------------------------
# 3. AURA Robotics (620 x 320)
# ---------------------------------------------------------------------------
def render_aura_robotics(i: int, n_frames: int) -> Image.Image:
    w, h = 620, 320
    t = i / float(n_frames)
    img = draw_grid_bg(w, h)
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([8, 8, w - 8, h - 8], radius=8, fill=(*PANEL_DARK, 235), outline=(*ELECTRIC_PURPLE, 170))
    d.text((22, 18), "AURA ROBOTICS", font=FONT_H3, fill=(*SOFT_WHITE, 255))
    d.text((168, 22), "35-DOF KINEMATICS", font=FONT_MONO_SM, fill=(*EMERALD, 235))
    d.text((445, 22), "CONCEPTUAL VISUAL", font=FONT_MONO_SM, fill=(*WARM_AMBER, 210))

    # 3D-projected rotating humanoid upper-body wireframe on left
    cx, cy = 165, 168
    yaw = 2 * math.pi * t
    arm_wave = 0.45 * math.sin(2 * math.pi * t * 2)

    def proj(x3: float, y3: float, z3: float) -> tuple[int, int]:
        rx = x3 * math.cos(yaw) - z3 * math.sin(yaw)
        return int(cx + rx), int(cy + y3)

    head = proj(0, -72, 0)
    neck = proj(0, -52, 0)
    pelvis = proj(0, 18, 0)
    sh_l = proj(-38, -46, 0)
    sh_r = proj(38, -46, 0)
    el_l = proj(-58, -10 + 14 * arm_wave, 12)
    el_r = proj(58, -10 - 14 * arm_wave, -12)
    ha_l = proj(-64, 24 + 20 * arm_wave, 22)
    ha_r = proj(64, 24 - 20 * arm_wave, -22)

    bones = [
        (head, neck), (neck, pelvis), (sh_l, sh_r),
        (sh_l, el_l), (el_l, ha_l), (sh_r, el_r), (el_r, ha_r),
    ]
    for p1, p2 in bones:
        d.line([p1, p2], fill=(*ELECTRIC_PURPLE, 220), width=3)
    for pt in (head, neck, pelvis, sh_l, sh_r, el_l, el_r, ha_l, ha_r):
        d.ellipse([pt[0] - 4, pt[1] - 4, pt[0] + 4, pt[1] + 4], fill=(*EMERALD, 255), outline=(*SOFT_WHITE, 200))

    # Inverse kinematics target reticle
    d.ellipse([ha_l[0] - 10, ha_l[1] - 10, ha_l[0] + 10, ha_l[1] + 10], outline=(*WARM_AMBER, 220), width=1)

    # Right telemetry & DLS IK wave
    d.rounded_rectangle([305, 56, 598, 294], radius=6, fill=(*MIDNIGHT_PURPLE, 210), outline=(*ELECTRIC_PURPLE, 110))
    d.text((320, 68), "DLS INVERSE KINEMATICS", font=FONT_MONO_B, fill=(*EMERALD, 240))
    pts = [(320 + dx, int(130 + 20 * math.sin(dx * 0.08 - 2 * math.pi * t * 3))) for dx in range(0, 255, 6)]
    d.line(pts, fill=(*EMERALD, 235), width=2)
    d.text((320, 185), "PHYSICS: Rapier 3D", font=FONT_MONO, fill=(*SOFT_WHITE, 230))
    d.text((320, 206), "BRIDGE : MuJoCo Sync", font=FONT_MONO, fill=(*SLATE_TEXT, 220))
    d.text((320, 227), "STACK  : TS, React, FastAPI", font=FONT_MONO, fill=(*WARM_AMBER, 230))
    d.text((320, 260), "AURA MK-03 WORKSTATION", font=FONT_MONO_SM, fill=(*ELECTRIC_PURPLE, 220))
    return img.convert("RGB")


# ---------------------------------------------------------------------------
# 4. EcoSort AI (620 x 320)
# ---------------------------------------------------------------------------
def render_ecosort_ai(i: int, n_frames: int) -> Image.Image:
    w, h = 620, 320
    t = i / float(n_frames)
    img = draw_grid_bg(w, h)
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([8, 8, w - 8, h - 8], radius=8, fill=(*PANEL_DARK, 235), outline=(*EMERALD, 170))
    d.text((22, 18), "ECOSORT AI", font=FONT_H3, fill=(*SOFT_WHITE, 255))
    d.text((142, 22), "WASTE SEGREGATION", font=FONT_MONO_SM, fill=(*EMERALD, 235))
    d.text((445, 22), "CONCEPTUAL VISUAL", font=FONT_MONO_SM, fill=(*WARM_AMBER, 210))

    # Left: Mobile scanner frame
    d.rounded_rectangle([28, 58, 220, 294], radius=12, fill=(14, 18, 28, 255), outline=(*EMERALD, 180), width=2)
    d.rectangle([42, 78, 206, 200], fill=(12, 28, 26, 255), outline=(*EMERALD, 140))
    scan_y = 82 + int((0.5 + 0.5 * math.sin(2 * math.pi * t * 2)) * 112)
    d.line([(44, scan_y), (204, scan_y)], fill=(*EMERALD, 250), width=2)
    # Item icon box
    d.rounded_rectangle([94, 112, 154, 168], radius=6, outline=(*WARM_AMBER, 230), width=2)
    d.text((54, 214), "CLASS: RECYCLABLE", font=FONT_MONO_B, fill=(*EMERALD, 245))
    d.text((54, 236), "LOG  : LOCAL + CLOUD", font=FONT_MONO_SM, fill=(*SLATE_TEXT, 220))
    d.text((54, 256), "GUIDE: CLEAN & DRY", font=FONT_MONO_SM, fill=(*WARM_AMBER, 220))

    # Right: Routing pipeline to bins
    bins = [
        ("RECYCLABLE", EMERALD, 74),
        ("ORGANIC", WARM_AMBER, 152),
        ("E-WASTE", ELECTRIC_PURPLE, 230),
    ]
    active_b = int(t * 3) % 3
    for bi, (bname, bcol, by) in enumerate(bins):
        is_act = bi == active_b
        d.line([(220, 140), (310, by + 24)], fill=(*bcol, 240 if is_act else 70), width=2 if is_act else 1)
        if is_act:
            pf = (t * 3) % 1.0
            px = int(220 + (310 - 220) * pf)
            py = int(140 + (by + 24 - 140) * pf)
            d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(*SOFT_WHITE, 255))
        d.rounded_rectangle([310, by, 594, by + 48], radius=6, fill=(*MIDNIGHT_PURPLE, 225), outline=(*bcol, 245 if is_act else 110), width=2 if is_act else 1)
        d.text((326, by + 16), bname, font=FONT_MONO_B, fill=(*bcol, 255))
        d.text((460, by + 17), "DISPOSAL GUIDE", font=FONT_MONO_SM, fill=(*SLATE_TEXT, 210))

    return img.convert("RGB")


# ---------------------------------------------------------------------------
# 5. SchemeSaathi (620 x 320)
# ---------------------------------------------------------------------------
def render_schemesaathi(i: int, n_frames: int) -> Image.Image:
    w, h = 620, 320
    t = i / float(n_frames)
    img = draw_grid_bg(w, h)
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([8, 8, w - 8, h - 8], radius=8, fill=(*PANEL_DARK, 235), outline=(*WARM_AMBER, 170))
    d.text((22, 18), "SCHEMESAATHI", font=FONT_H3, fill=(*SOFT_WHITE, 255))
    d.text((168, 22), "SCHEME NAVIGATOR", font=FONT_MONO_SM, fill=(*WARM_AMBER, 235))
    d.text((445, 22), "CONCEPTUAL VISUAL", font=FONT_MONO_SM, fill=(*WARM_AMBER, 210))

    # Left: Profile input -> Eligibility filter
    d.rounded_rectangle([24, 62, 198, 290], radius=8, fill=(*MIDNIGHT_PURPLE, 220), outline=(*ELECTRIC_PURPLE, 140))
    d.text((38, 76), "USER PROFILE", font=FONT_MONO_B, fill=(*ELECTRIC_PURPLE, 245))
    fields = ["STATE: VERIFIED", "CATEGORY: STUDENT", "INCOME: FILTERED"]
    for fi, fl in enumerate(fields):
        d.rounded_rectangle([36, 106 + fi * 44, 186, 138 + fi * 44], radius=4, fill=(14, 16, 28, 255), outline=(*EMERALD, 130))
        d.text((44, 116 + fi * 44), fl, font=FONT_MONO_SM, fill=(*SOFT_WHITE, 230))

    # Center pulse
    d.line([(198, 176), (264, 176)], fill=(*WARM_AMBER, 200), width=2)
    px = 198 + int(((t * 3) % 1.0) * 66)
    d.ellipse([px - 3, 173, px + 3, 179], fill=(*EMERALD, 255))

    # Right: Matched Schemes & Document Checklist
    d.rounded_rectangle([264, 62, 596, 170], radius=8, fill=(*MIDNIGHT_PURPLE, 220), outline=(*EMERALD, 150))
    d.text((280, 74), "MATCHED SCHEMES", font=FONT_MONO_B, fill=(*EMERALD, 245))
    d.text((280, 100), "> Post-Matric Scholarship", font=FONT_MONO, fill=(*SOFT_WHITE, 240))
    d.text((280, 122), "> National Means Merit", font=FONT_MONO, fill=(*SLATE_TEXT, 225))
    d.text((280, 144), "> Official Portal Linked", font=FONT_MONO_SM, fill=(*WARM_AMBER, 230))

    d.rounded_rectangle([264, 186, 596, 290], radius=8, fill=(12, 16, 28, 235), outline=(*WARM_AMBER, 150))
    d.text((280, 198), "DOCUMENT CHECKLIST", font=FONT_MONO_B, fill=(*WARM_AMBER, 245))
    docs = ["Aadhaar ID", "Income Certificate", "Bank Passbook"]
    active_d = int(t * 4) % 4
    for di, doc in enumerate(docs):
        checked = di < active_d or active_d == 3
        mark = "[OK]" if checked else "[  ]"
        col = EMERALD if checked else SLATE_TEXT
        d.text((280, 222 + di * 20), f"{mark} {doc}", font=FONT_MONO, fill=(*col, 240))

    return img.convert("RGB")


# ---------------------------------------------------------------------------
# 6. CONSULTO (620 x 320)
# ---------------------------------------------------------------------------
def render_consulto(i: int, n_frames: int) -> Image.Image:
    w, h = 620, 320
    t = i / float(n_frames)
    img = draw_grid_bg(w, h)
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([8, 8, w - 8, h - 8], radius=8, fill=(*PANEL_DARK, 235), outline=(*ELECTRIC_PURPLE, 170))
    d.text((22, 18), "CONSULTO", font=FONT_H3, fill=(*SOFT_WHITE, 255))
    d.text((130, 22), "CONSULTING ARENA", font=FONT_MONO_SM, fill=(*ELECTRIC_PURPLE, 235))
    d.text((445, 22), "CONCEPTUAL VISUAL", font=FONT_MONO_SM, fill=(*WARM_AMBER, 210))

    # Case progression bar
    stages = ["MARKET SIZING", "CASE STUDY", "STRATEGY"]
    cur_s = int(t * 3) % 3
    for si, sname in enumerate(stages):
        sx = 28 + si * 192
        col = EMERALD if si == cur_s else ELECTRIC_PURPLE
        d.rounded_rectangle([sx, 56, sx + 178, 84], radius=5, fill=(*MIDNIGHT_PURPLE, 230), outline=(*col, 240 if si == cur_s else 100))
        d.text((sx + 14, 64), sname, font=FONT_MONO_B, fill=(*col, 255))

    # Interactive Quiz card
    d.rounded_rectangle([28, 102, 392, 294], radius=8, fill=(*MIDNIGHT_PURPLE, 220), outline=(*ELECTRIC_PURPLE, 140))
    d.text((44, 114), "CASE SIMULATION // QUIZ", font=FONT_MONO_B, fill=(*WARM_AMBER, 245))
    d.text((44, 138), "Evaluate market entry lever:", font=FONT_MONO, fill=(*SOFT_WHITE, 235))
    # Smooth progress bar
    d.rectangle([44, 155, 376, 159], fill=(24, 28, 44, 255))
    prog_w = int(332 * t)
    d.rectangle([44, 155, 44 + prog_w, 159], fill=(*EMERALD, 235))
    opts = ["A) Unit Economics", "B) Distribution Channel", "C) Pricing Elasticity"]
    sel = int(t * 3) % 3
    for oi, opt in enumerate(opts):
        oy = 166 + oi * 38
        is_sel = oi == sel
        d.rounded_rectangle([44, oy, 376, oy + 28], radius=4, fill=(14, 18, 30, 255), outline=(*(EMERALD if is_sel else ELECTRIC_PURPLE), 245 if is_sel else 95))
        d.text((54, oy + 7), opt, font=FONT_MONO, fill=(*(EMERALD if is_sel else SLATE_TEXT), 245))

    # Right: Campus Leaderboard panel
    d.rounded_rectangle([408, 102, 594, 294], radius=8, fill=(12, 16, 28, 240), outline=(*EMERALD, 140))
    d.text((422, 114), "CAMPUS BOARD", font=FONT_MONO_B, fill=(*EMERALD, 245))
    for ri in range(4):
        ry = 144 + ri * 34
        d.rounded_rectangle([422, ry, 580, ry + 24], radius=4, fill=(*MIDNIGHT_PURPLE, 200), outline=(*ELECTRIC_PURPLE, 90))
        d.text((430, ry + 5), f"#0{ri + 1}  NIT-A TEAM", font=FONT_MONO_SM, fill=(*SOFT_WHITE, 230))

    return img.convert("RGB")


# ---------------------------------------------------------------------------
# 7. MY-Portfolio (620 x 320, Real Verified Screenshots!)
# ---------------------------------------------------------------------------
def render_portfolio(i: int, n_frames: int) -> Image.Image:
    w, h = 620, 320
    t = i / float(n_frames)
    img = draw_grid_bg(w, h)
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([8, 8, w - 8, h - 8], radius=8, fill=(*PANEL_DARK, 235), outline=(*ELECTRIC_PURPLE, 170))
    d.text((22, 18), "MY-PORTFOLIO V4", font=FONT_H3, fill=(*SOFT_WHITE, 255))
    d.text((196, 22), "3D ORBITAL WHEEL", font=FONT_MONO_SM, fill=(*ELECTRIC_PURPLE, 235))
    d.text((445, 22), "CONCEPTUAL VISUAL", font=FONT_MONO_SM, fill=(*WARM_AMBER, 210))

    # Left: 3D Orbital Selected Work Wheel
    cx, cy = 185, 176
    d.ellipse([cx - 115, cy - 58, cx + 115, cy + 58], outline=(*ELECTRIC_PURPLE, 90), width=1)
    d.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=(*MIDNIGHT_PURPLE, 240), outline=(*EMERALD, 210))
    d.text((cx - 10, cy - 6), "V4", font=FONT_MONO_B, fill=(*SOFT_WHITE, 255))

    cards = [("WORK 01", ELECTRIC_PURPLE), ("WORK 02", EMERALD), ("WORK 03", WARM_AMBER), ("WORK 04", ELECTRIC_PURPLE)]
    nodes = []
    for idx, (cname, ccol) in enumerate(cards):
        ang = (2 * math.pi * idx / len(cards)) + 2 * math.pi * t
        nx = cx + 115 * math.cos(ang)
        ny = cy + 58 * math.sin(ang)
        z = math.sin(ang)
        nodes.append((z, nx, ny, cname, ccol))
    nodes.sort(key=lambda x: x[0])
    for z, nx, ny, cname, ccol in nodes:
        sc = 0.78 + 0.24 * ((z + 1) / 2)
        cw, ch = int(68 * sc), int(38 * sc)
        ix, iy = int(nx), int(ny)
        d.rounded_rectangle([ix - cw // 2, iy - ch // 2, ix + cw // 2, iy + ch // 2], radius=5, fill=(*MIDNIGHT_PURPLE, 240), outline=(*ccol, 240 if z > 0 else 120), width=2 if z > 0 else 1)
        d.text((ix - cw // 2 + 8, iy - 6), cname, font=FONT_MONO_SM, fill=(*SOFT_WHITE, 240))

    # Right: Tactile Retro Cassette Player & Theme Toggle
    d.rounded_rectangle([345, 64, 594, 210], radius=8, fill=(*MIDNIGHT_PURPLE, 225), outline=(*WARM_AMBER, 160))
    d.text((362, 76), "RETRO CASSETTE PLAYER", font=FONT_MONO_B, fill=(*WARM_AMBER, 245))
    d.rounded_rectangle([365, 102, 574, 174], radius=6, fill=(14, 16, 26, 255), outline=(*ELECTRIC_PURPLE, 140))
    for rx in (418, 520):
        d.ellipse([rx - 18, 120, rx + 18, 156], outline=(*EMERALD, 220), width=2)
        for sp in range(3):
            a = 2 * math.pi * t * 3 + sp * (2 * math.pi / 3)
            d.line([(rx, 138), (int(rx + 14 * math.cos(a)), int(138 + 14 * math.sin(a)))], fill=(*SOFT_WHITE, 220), width=1)
    d.text((365, 184), "CASE OVERLAY: ACTIVE", font=FONT_MONO_SM, fill=(*EMERALD, 230))

    d.rounded_rectangle([345, 224, 594, 294], radius=8, fill=(12, 16, 28, 235), outline=(*ELECTRIC_PURPLE, 130))
    d.text((362, 236), "THEME: DAY / NIGHT", font=FONT_MONO_B, fill=(*SOFT_WHITE, 235))
    d.text((362, 260), "STACK: JS, HTML5, CSS3", font=FONT_MONO_SM, fill=(*SLATE_TEXT, 225))
    return img.convert("RGB")


# ---------------------------------------------------------------------------
# Main Runner
# ---------------------------------------------------------------------------
def build_asset(
    slug: str,
    n_frames: int,
    max_mb: float,
    render_fn,
    save_png: bool = True,
) -> None:
    out_gif = PROJ_DIR / f"{slug}.gif"
    out_png = PROJ_DIR / f"{slug}.png"
    out_mp4 = PREVIEW_DIR / f"{slug}.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for i in range(n_frames):
            rgb = render_fn(i, n_frames)
            rgb.save(tmp_path / f"frame_{i:04d}.png", optimize=False)
            if save_png and i == 15 % n_frames:
                rgb.save(out_png, optimize=True)
        encode_gif_and_mp4(tmp_path, FPS, out_gif, out_mp4, max_mb=max_mb)
    print(f"Built {slug}.gif: {out_gif.stat().st_size / 1024:.1f} KB")


def main() -> None:
    PROJ_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    build_asset("section-header", 48, 0.14, render_section_header, save_png=False)
    build_asset("repairlens", 72, 0.55, render_repairlens, save_png=True)
    build_asset("aura-robotics", 60, 0.34, render_aura_robotics, save_png=True)
    build_asset("ecosort-ai", 60, 0.32, render_ecosort_ai, save_png=True)
    build_asset("schemesaathi", 60, 0.30, render_schemesaathi, save_png=True)
    build_asset("consulto", 60, 0.30, render_consulto, save_png=True)
    build_asset("my-portfolio", 60, 0.38, render_portfolio, save_png=True)


if __name__ == "__main__":
    main()
