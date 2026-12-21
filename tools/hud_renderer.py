#!/usr/bin/env python3
"""
hud_renderer.py — Crisp 2x-supersampled Pillow HUD, badges, callouts, PiP overlays,
title cards, and real-time telemetry ribbons for GuardCompile showcase videos.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SANS_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_MONO_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
FONT_CJK_BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"

PALETTE = {
    "bg_dark": (11, 17, 32),
    "surface": (17, 24, 39, 224),
    "surface_soft": (15, 23, 42, 195),
    "border": (255, 255, 255, 48),
    "white": (248, 250, 252, 255),
    "muted": (203, 213, 225, 245),
    "blue": (59, 130, 246, 255),
    "cobalt": (36, 95, 160, 255),
    "green": (34, 197, 94, 255),
    "emerald": (16, 185, 129, 255),
    "amber": (245, 158, 11, 255),
    "orange": (234, 88, 12, 255),
    "red": (239, 68, 68, 255),
    "violet": (168, 85, 247, 255),
    "teal": (20, 184, 166, 255),
    "slate": (148, 163, 184, 255),
}


@lru_cache(maxsize=64)
def get_font(style: str, size: int) -> ImageFont.FreeTypeFont:
    path_map = {
        "bold": FONT_SANS_BOLD,
        "reg": FONT_SANS_REG,
        "mono": FONT_MONO_BOLD,
        "cjk": FONT_CJK_BOLD,
    }
    p = path_map.get(style, FONT_SANS_BOLD)
    if Path(p).exists():
        return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def format_mmss(seconds: float) -> str:
    s = max(0, int(round(seconds)))
    return f"{s // 60:02d}:{s % 60:02d}"


def draw_pill(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    *,
    font_style: str = "bold",
    font_size: int = 18,
    bg: tuple[int, int, int, int] = PALETTE["surface"],
    fg: tuple[int, int, int, int] = PALETTE["white"],
    dot_color: tuple[int, int, int, int] | None = None,
    border_color: tuple[int, int, int, int] = PALETTE["border"],
    pad_x: int = 14,
    pad_y: int = 7,
    radius: int = 12,
    align_right: bool = False,
) -> tuple[int, int, int, int]:
    font = get_font(font_style, font_size)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    dot_w = (font_size // 2 + 10) if dot_color else 0
    w = tw + pad_x * 2 + dot_w
    h = th + pad_y * 2 + 2
    x0 = (x - w) if align_right else x
    y0 = y
    draw.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=radius, fill=bg, outline=border_color, width=1)
    tx = x0 + pad_x
    if dot_color:
        r = max(4, font_size // 4)
        cy = y0 + h // 2
        draw.ellipse([tx, cy - r, tx + 2 * r, cy + r], fill=dot_color)
        tx += dot_w
    draw.text((tx, y0 + pad_y - bbox[1] + 1), text, font=font, fill=fg)
    return (x0, y0, x0 + w, y0 + h)


@lru_cache(maxsize=8)
def make_bottom_scrim(width: int, height: int, scrim_h: int = 155, max_alpha: int = 215) -> Image.Image:
    arr = np.zeros((height, width, 4), dtype=np.uint8)
    y_start = max(0, height - scrim_h)
    ramp = np.linspace(0.0, 1.0, height - y_start, dtype=np.float32) ** 1.5
    alpha = (ramp * max_alpha).astype(np.uint8)[:, None]
    arr[y_start:, :, 0] = 8
    arr[y_start:, :, 1] = 13
    arr[y_start:, :, 2] = 24
    arr[y_start:, :, 3] = alpha
    return Image.fromarray(arr, mode="RGBA")


def draw_subtitle_block(
    canvas: Image.Image,
    title: str,
    desc: str = "",
    *,
    progress: float | None = None,
    accent: tuple[int, int, int, int] = PALETTE["blue"],
) -> None:
    w, h = canvas.size
    scrim = make_bottom_scrim(w, h, scrim_h=150, max_alpha=215)
    canvas.alpha_composite(scrim)
    draw = ImageDraw.Draw(canvas)

    f_title = get_font("bold", 25)
    f_desc = get_font("reg", 17)

    # Vertical accent bar + crisp two-line typography
    x0 = 32
    y_title = h - 78 if desc else h - 54
    draw.rounded_rectangle([x0, y_title - 2, x0 + 5, h - 24], radius=3, fill=accent)
    draw.text((x0 + 18, y_title - 4), title, font=f_title, fill=PALETTE["white"])
    if desc:
        draw.text((x0 + 18, y_title + 28), desc, font=f_desc, fill=PALETTE["muted"])

    if progress is not None:
        bar_y = h - 6
        draw.rectangle([0, bar_y, w, h], fill=(255, 255, 255, 35))
        draw.rectangle([0, bar_y, int(w * max(0.0, min(1.0, progress))), h], fill=accent)


def paste_pip_card(
    canvas: Image.Image,
    img_path: str | Path,
    x: int,
    y: int,
    w: int,
    h: int,
    label: str,
    accent: tuple[int, int, int, int] = PALETTE["blue"],
) -> None:
    p = Path(img_path)
    if not p.exists():
        return
    src = Image.open(p).convert("RGB")
    # Center-crop to target aspect ratio
    target_ar = w / h
    src_ar = src.width / src.height
    if src_ar > target_ar:
        nw = int(src.height * target_ar)
        left = (src.width - nw) // 2
        src = src.crop((left, 0, left + nw, src.height))
    else:
        nh = int(src.width / target_ar)
        top = (src.height - nh) // 2
        src = src.crop((0, top, src.width, top + nh))
    src = src.resize((w, h), Image.LANCZOS).convert("RGBA")

    # Rounded mask
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([0, 0, w - 1, h - 1], radius=12, fill=255)

    # Subtle shadow + frame
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle([x - 3, y - 3, x + w + 3, y + h + 3], radius=14, fill=(6, 10, 20, 210), outline=accent, width=2)
    canvas.paste(src, (x, y), mask)
    draw_pill(
        draw, x + 8, y + 8, label,
        font_style="mono", font_size=13,
        bg=(11, 17, 32, 220), fg=PALETTE["white"], dot_color=accent,
        pad_x=9, pad_y=4, radius=8,
    )


def draw_callout_box(
    canvas: Image.Image,
    box_norm: list[float],
    label: str,
    color_name: str = "amber",
) -> None:
    w, h = canvas.size
    color = PALETTE.get(color_name, PALETTE["amber"])
    x1, y1, x2, y2 = int(box_norm[0] * w), int(box_norm[1] * h), int(box_norm[2] * w), int(box_norm[3] * h)
    # Render onto a dedicated transparent RGBA layer so semi-transparent fill blends properly
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    glow = (color[0], color[1], color[2], 34)
    odraw.rounded_rectangle([x1, y1, x2, y2], radius=14, fill=glow, outline=color, width=4)
    # Subtle corner brackets for crisp robotics HUD feel
    clen = 18
    for cx, cy, dx, dy in [(x1, y1, 1, 1), (x2, y1, -1, 1), (x1, y2, 1, -1), (x2, y2, -1, -1)]:
        odraw.line([(cx, cy), (cx + dx * clen, cy)], fill=(255, 255, 255, 230), width=4)
        odraw.line([(cx, cy), (cx, cy + dy * clen)], fill=(255, 255, 255, 230), width=4)
    canvas.alpha_composite(overlay)

    draw = ImageDraw.Draw(canvas)
    ly = max(72, y1 - 46)
    lx = min(w - 460, max(24, x1 - 40))
    draw_pill(
        draw, lx, ly, label,
        font_style="bold", font_size=16,
        bg=(11, 17, 32, 240), fg=PALETTE["white"], dot_color=color,
        border_color=color, pad_x=14, pad_y=7, radius=10,
    )
    draw.line([(lx + 26, ly + 34), ((x1 + x2) // 2, y1)], fill=color, width=3)


def make_title_card(
    width: int,
    height: int,
    kicker: str,
    title: str,
    subtitle: str = "",
    pills: list[tuple[str, str]] | None = None,
    accent_name: str = "blue",
) -> np.ndarray:
    """Create a sleek dark-slate editorial title/chapter card as RGB numpy array."""
    # Render at 2x then downsample for razor-sharp anti-aliasing
    W, H = width * 2, height * 2
    img = Image.new("RGBA", (W, H), (*PALETTE["bg_dark"], 255))
    draw = ImageDraw.Draw(img)

    # Subtle engineering dot grid
    step = 48
    for gx in range(step, W, step):
        for gy in range(step, H, step):
            draw.ellipse([gx - 2, gy - 2, gx + 2, gy + 2], fill=(148, 163, 184, 28))

    accent = PALETTE.get(accent_name, PALETTE["blue"])
    # Top accent hairline
    draw.rectangle([0, 0, W, 10], fill=accent)

    # Kicker pill
    if kicker:
        fk = get_font("mono", 30)
        kb = draw.textbbox((0, 0), kicker, font=fk)
        kw = kb[2] - kb[0] + 56
        kh = kb[3] - kb[1] + 26
        kx = (W - kw) // 2
        ky = H // 2 - 210
        draw.rounded_rectangle([kx, ky, kx + kw, ky + kh], radius=24, fill=(30, 41, 59, 220), outline=accent, width=3)
        draw.text((kx + 28, ky + 12 - kb[1]), kicker, font=fk, fill=accent)

    # Main title (multi-line supported via \n; auto-fit font so long titles never clip)
    lines = title.split("\n")
    t_size = 78
    ft = get_font("bold", t_size)
    while t_size > 46 and any((draw.textbbox((0, 0), ln, font=ft)[2] - draw.textbbox((0, 0), ln, font=ft)[0]) > (W - 140) for ln in lines):
        t_size -= 4
        ft = get_font("bold", t_size)
    ty = H // 2 - 110 if len(lines) == 1 else H // 2 - 145
    for line in lines:
        tb = draw.textbbox((0, 0), line, font=ft)
        tw = tb[2] - tb[0]
        draw.text(((W - tw) // 2, ty), line, font=ft, fill=PALETTE["white"])
        ty += int(t_size * 1.26)

    # Divider accent
    draw.rounded_rectangle([W // 2 - 90, ty + 14, W // 2 + 90, ty + 22], radius=4, fill=accent)

    # Subtitle (auto-fit font so lines never clip)
    if subtitle:
        slines = subtitle.split("\n")
        s_size = 36
        fs = get_font("reg", s_size)
        while s_size > 24 and any((draw.textbbox((0, 0), ln, font=fs)[2] - draw.textbbox((0, 0), ln, font=fs)[0]) > (W - 140) for ln in slines):
            s_size -= 2
            fs = get_font("reg", s_size)
        sub_y = ty + 48
        for sline in slines:
            sb = draw.textbbox((0, 0), sline, font=fs)
            sw = sb[2] - sb[0]
            draw.text(((W - sw) // 2, sub_y), sline, font=fs, fill=PALETTE["muted"])
            sub_y += int(s_size * 1.38)
        ty = sub_y
    else:
        ty += 48

    # Bottom stat pills
    if pills:
        fp = get_font("bold", 28)
        widths = []
        for ptxt, _ in pills:
            pb = draw.textbbox((0, 0), ptxt, font=fp)
            widths.append(pb[2] - pb[0] + 64)
        gap = 28
        total_w = sum(widths) + gap * (len(widths) - 1)
        px = (W - total_w) // 2
        py = min(H - 170, ty + 38)
        for (ptxt, pcol), pw in zip(pills, widths):
            col = PALETTE.get(pcol, PALETTE["blue"])
            draw.rounded_rectangle([px, py, px + pw, py + 68], radius=18, fill=(15, 23, 42, 235), outline=col, width=3)
            draw.ellipse([px + 20, py + 26, px + 36, py + 42], fill=col)
            pb = draw.textbbox((0, 0), ptxt, font=fp)
            draw.text((px + 48, py + 17 - pb[1]), ptxt, font=fp, fill=PALETTE["white"])
            px += pw + gap

    out = img.resize((width, height), Image.LANCZOS).convert("RGB")
    return np.asarray(out)


def draw_stamp(
    canvas: Image.Image,
    x: int,
    y: int,
    text: str,
    success: bool = True,
    align_right: bool = False,
    font_size: int = 20,
    center: bool = False,
    max_width: int | None = None,
) -> None:
    draw = ImageDraw.Draw(canvas)
    bg = (20, 83, 45, 240) if success else (127, 29, 29, 240)
    border = PALETTE["green"] if success else PALETTE["red"]
    dot = PALETTE["green"] if success else PALETTE["red"]
    prefix = "[PASS] " if success else "[FAIL] "
    full_txt = prefix + text
    fs = font_size
    pad_x = 16
    if max_width is not None:
        while fs > 13:
            font = get_font("bold", fs)
            tw = draw.textbbox((0, 0), full_txt, font=font)[2]
            dot_w = fs // 2 + 10
            if tw + pad_x * 2 + dot_w <= max_width:
                break
            fs -= 1
    if center:
        font = get_font("bold", fs)
        tw = draw.textbbox((0, 0), full_txt, font=font)[2]
        dot_w = fs // 2 + 10
        pill_w = tw + pad_x * 2 + dot_w
        x = int(x - pill_w // 2)
        align_right = False
    draw_pill(
        draw, x, y, full_txt,
        font_style="bold", font_size=fs,
        bg=bg, fg=PALETTE["white"], dot_color=dot, border_color=border,
        pad_x=pad_x, pad_y=9, radius=11, align_right=align_right,
    )
