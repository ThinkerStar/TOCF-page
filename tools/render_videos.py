#!/usr/bin/env python3
"""
render_videos.py — Reproducible CPU-only video editing, color-grading, HUD composition,
web-optimized H.264 (+faststart) encoding, and original BGM muxing for the TOCF website.

Strictly CPU-only (-c:v libx264, nice -n 10, capped threads) so GPUs stay 100% free
for background simulation runs.

Usage:
  python3 tools/render_videos.py                  # render all clips + teaser + overview
  python3 tools/render_videos.py --only real_r1_race_F_vs_B
  python3 tools/render_videos.py --group base     # render individual showcase clips only
  python3 tools/render_videos.py --group reels    # render hero_teaser + overview_full
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_bgm import mux_bgm_into_mp4
from hud_renderer import (
    PALETTE,
    draw_callout_box,
    draw_pill,
    draw_stamp,
    draw_subtitle_block,
    format_mmss,
    get_font,
    make_title_card,
    paste_pip_card,
)

SITE_ROOT = Path(__file__).resolve().parent.parent
GZH_ROOT = Path("/home/user/gzh")
EXT_CAM = GZH_ROOT / "external camera"
ALGO_EXP = Path("/data/gzh backup/algosim_experiments")
ENH_DIR = GZH_ROOT / "paper picture/assets/real_enhanced"

OUT_VID = SITE_ROOT / "media/videos"
OUT_POSTER = SITE_ROOT / "media/posters"
OUT_EXPORT = SITE_ROOT / "exports"

W, H, FPS = 1280, 720, 30


def color_grade_bgr(frame: np.ndarray) -> np.ndarray:
    """Subtle bright studio color-grade matching paper enhanced photos."""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.10, 0, 255)
    hsv[:, :, 2] = np.clip(hsv[:, :, 2] * 1.07 + 6.0, 0, 255)
    out = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
    # Gentle contrast + unsharp
    out = cv2.convertScaleAbs(out, alpha=1.04, beta=2)
    return out


def fit_cover(frame_bgr: np.ndarray, tw: int, th: int) -> np.ndarray:
    fh, fw = frame_bgr.shape[:2]
    scale = max(tw / fw, th / fh)
    nw, nh = int(round(fw * scale)), int(round(fh * scale))
    resized = cv2.resize(frame_bgr, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)
    x0 = max(0, (nw - tw) // 2)
    y0 = max(0, (nh - th) // 2)
    return resized[y0 : y0 + th, x0 : x0 + tw]


def bgr_to_rgba(frame_bgr: np.ndarray) -> Image.Image:
    rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    return Image.fromarray(rgb).convert("RGBA")


class VideoEncoder:
    """Streams raw RGB24 frames into CPU libx264 MP4 with +faststart."""

    def __init__(self, out_path: Path, width: int = W, height: int = H, fps: int = FPS, crf: int = 23, maxrate: str | None = None, threads: int = 4):
        self.out_path = out_path
        self.out_path.parent.mkdir(parents=True, exist_ok=True)
        self.width = width
        self.height = height
        cmd = [
            "nice", "-n", "10",
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{width}x{height}", "-r", str(fps),
            "-i", "pipe:0",
            "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
            "-profile:v", "high", "-level", "4.1",
            "-pix_fmt", "yuv420p",
            "-threads", str(threads),
            "-movflags", "+faststart",
            "-an",
        ]
        if maxrate:
            cmd += ["-maxrate", maxrate, "-bufsize", maxrate]
        cmd.append(str(out_path))
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        self.poster_frame: np.ndarray | None = None
        self.frame_count = 0

    def write_rgb(self, rgb: np.ndarray, is_poster: bool = False) -> None:
        if rgb.shape[1] != self.width or rgb.shape[0] != self.height:
            rgb = cv2.resize(rgb, (self.width, self.height), interpolation=cv2.INTER_AREA)
        assert self.proc.stdin is not None
        self.proc.stdin.write(rgb.tobytes())
        if is_poster or (self.poster_frame is None and self.frame_count == 15):
            self.poster_frame = rgb.copy()
        self.frame_count += 1

    def write_pil(self, img: Image.Image, is_poster: bool = False) -> None:
        self.write_rgb(np.asarray(img.convert("RGB")), is_poster=is_poster)

    def close(self, poster_path: Path | None = None) -> float:
        assert self.proc.stdin is not None
        self.proc.stdin.close()
        rc = self.proc.wait()
        if rc != 0:
            raise RuntimeError(f"ffmpeg failed (rc={rc}) for {self.out_path}")
        if poster_path and self.poster_frame is not None:
            poster_path.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(self.poster_frame).save(poster_path, "JPEG", quality=86, optimize=True)
        return self.out_path.stat().st_size / (1024 * 1024)


def read_video_frame_at(cap: cv2.VideoCapture, sec: float, src_fps: float, total_frames: int) -> np.ndarray | None:
    idx = min(max(0, int(round(sec * src_fps))), max(0, total_frames - 1))
    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
    ok, frame = cap.read()
    return frame if ok else None


class FastSequentialReader:
    """Sequential OpenCV reader with zero seeking jitter for speed-up playback."""

    def __init__(self, path: Path):
        self.path = path
        self.cap = cv2.VideoCapture(str(path), cv2.CAP_FFMPEG)
        if not self.cap.isOpened():
            raise FileNotFoundError(f"Cannot open video: {path}")
        self.fps = float(self.cap.get(cv2.CAP_PROP_FPS) or 30.0)
        self.nframes = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        self.duration = self.nframes / max(self.fps, 1.0)
        self.cur_idx = -1
        self.last_frame: np.ndarray | None = None

    def get_at_sec(self, sec: float) -> np.ndarray:
        target = min(max(0, int(sec * self.fps)), max(0, self.nframes - 1))
        if target < self.cur_idx or target - self.cur_idx > 90:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, target)
            ok, fr = self.cap.read()
            if ok:
                self.cur_idx = target
                self.last_frame = fr
        else:
            while self.cur_idx < target:
                ok, fr = self.cap.read()
                if not ok:
                    break
                self.cur_idx += 1
                self.last_frame = fr
        if self.last_frame is None:
            ok, fr = self.cap.read()
            self.last_frame = fr if ok else np.zeros((720, 1280, 3), dtype=np.uint8)
            self.cur_idx = 0
        return self.last_frame

    def close(self) -> None:
        self.cap.release()


def render_single_spotlight(spec: dict[str, Any]) -> tuple[str, float]:
    vid_id = spec["id"]
    src = Path(spec["source"])
    reader = FastSequentialReader(src)
    t_start = float(spec.get("trim_start", 1.0))
    t_end = float(spec.get("trim_end", max(t_start + 5.0, reader.duration - 1.0)))
    t_end = min(t_end, reader.duration - 0.1)
    speed = float(spec.get("speed", 6.0))
    out_dur = (t_end - t_start) / speed
    out_frames = max(30, int(round(out_dur * FPS)))
    color_grade = bool(spec.get("color_grade", True))

    badge_text = spec["badge_text"]
    badge_color = PALETTE.get(spec.get("badge_color", "green"), PALETTE["green"])
    guard_ms = spec.get("guard_ms", "0.59 ms")
    llm_total = int(spec.get("llm_calls", 2))
    rule_strip = spec.get("rule_strip", "")
    subtitles = spec.get("subtitles", [])
    freeze_cfg = spec.get("freeze")
    pip_cfg = spec.get("pip")
    outcome_ok = spec.get("outcome_ok", True)
    outcome_text = spec.get("outcome_text", "SUCCESS · 0 HUMAN INTERVENTIONS")

    enc = VideoEncoder(OUT_VID / f"{vid_id}.mp4", crf=int(spec.get("crf", 23)))
    poster_idx = int(out_frames * float(spec.get("poster_frac", 0.45)))

    freeze_done = False
    for fi in range(out_frames):
        out_t = fi / FPS
        real_t = t_start + out_t * speed
        elapsed_real = real_t - t_start
        prog = fi / max(1, out_frames - 1)

        raw = reader.get_at_sec(real_t)
        if color_grade:
            raw = color_grade_bgr(raw)
        frame = fit_cover(raw, W, H)

        def compose(base_bgr: np.ndarray, is_freeze: bool = False) -> Image.Image:
            canvas = bgr_to_rgba(base_bgr)
            draw = ImageDraw.Draw(canvas)

            # Top-left method pill
            draw_pill(draw, 24, 20, badge_text, font_size=18, dot_color=badge_color, border_color=badge_color)
            if rule_strip:
                draw_pill(
                    draw, 24, 64, rule_strip,
                    font_style="mono", font_size=14,
                    bg=(15, 23, 42, 215), fg=PALETTE["white"],
                    pad_x=12, pad_y=6, radius=9,
                )

            # Top-right telemetry strip
            rx = W - 24
            b1 = draw_pill(draw, rx, 20, f"{speed:g}×", font_style="mono", font_size=16, bg=(30, 41, 59, 230), align_right=True)
            b2 = draw_pill(draw, b1[0] - 8, 20, f"REAL {format_mmss(elapsed_real)}", font_style="mono", font_size=16, align_right=True)
            cur_llm = min(llm_total, int(round(prog * llm_total)))
            llm_col = PALETTE["red"] if cur_llm >= 10 else (PALETTE["amber"] if cur_llm > 0 else PALETTE["green"])
            b3 = draw_pill(draw, b2[0] - 8, 20, f"VLM: {cur_llm}", font_style="mono", font_size=16, dot_color=llm_col, align_right=True)
            if guard_ms:
                draw_pill(draw, b3[0] - 8, 20, f"GUARD {guard_ms}", font_style="mono", font_size=15, dot_color=PALETTE["amber"], align_right=True)

            # Optional dual-wrist PiP cards during active window
            if pip_cfg:
                pw0, pw1 = pip_cfg.get("window_frac", [0.25, 0.85])
                if pw0 <= prog <= pw1 or is_freeze:
                    px = W - 252
                    if pip_cfg.get("left"):
                        paste_pip_card(canvas, pip_cfg["left"], px, 84, 228, 134, "L-WRIST D405", PALETTE["blue"])
                    if pip_cfg.get("right"):
                        paste_pip_card(canvas, pip_cfg["right"], px, 230, 228, 134, "R-WRIST D405", PALETTE["emerald"])

            # Optional freeze callout
            if is_freeze and freeze_cfg:
                draw_callout_box(canvas, freeze_cfg["box_norm"], freeze_cfg["label"], freeze_cfg.get("color", "amber"))

            # Active subtitle
            sub_t, sub_d = "", ""
            for s in subtitles:
                if s["frac"][0] <= prog <= s["frac"][1]:
                    sub_t, sub_d = s["title"], s.get("desc", "")
                    break
            if sub_t:
                draw_subtitle_block(canvas, sub_t, sub_d, progress=prog, accent=badge_color)

            return canvas

        # Trigger freeze-frame callout once
        if freeze_cfg and not freeze_done and prog >= float(freeze_cfg.get("at_frac", 0.5)):
            freeze_done = True
            f_img = compose(frame, is_freeze=True)
            f_rgb = np.asarray(f_img.convert("RGB"))
            for k in range(int(round(float(freeze_cfg.get("dur_s", 1.1)) * FPS))):
                enc.write_rgb(f_rgb, is_poster=(k == 0 and spec.get("poster_on_freeze", False)))

        img = compose(frame, is_freeze=False)
        enc.write_pil(img, is_poster=(fi == poster_idx and not spec.get("poster_on_freeze", False)))

    # Hold final outcome stamp for 1.4 s
    end_raw = reader.get_at_sec(t_end)
    if color_grade:
        end_raw = color_grade_bgr(end_raw)
    end_frame = fit_cover(end_raw, W, H)
    end_canvas = bgr_to_rgba(end_frame)
    draw = ImageDraw.Draw(end_canvas)
    draw_pill(draw, 24, 20, badge_text, font_size=18, dot_color=badge_color, border_color=badge_color)
    draw_pill(draw, W - 24, 20, f"REAL {format_mmss(t_end - t_start)} · VLM: {llm_total}", font_style="mono", font_size=16, align_right=True)
    draw_stamp(end_canvas, W // 2, H // 2 - 30, outcome_text, success=outcome_ok, font_size=22, center=True, max_width=W - 100)
    if subtitles:
        draw_subtitle_block(end_canvas, subtitles[-1]["title"], subtitles[-1].get("desc", ""), progress=1.0, accent=badge_color)
    end_rgb = np.asarray(end_canvas.convert("RGB"))
    for _ in range(int(1.4 * FPS)):
        enc.write_rgb(end_rgb)

    reader.close()
    mb = enc.close(OUT_POSTER / f"{vid_id}.jpg")
    return vid_id, mb


def render_side_by_side_race(spec: dict[str, Any]) -> tuple[str, float]:
    """Signature split-screen speed race (e.g. GuardCompile 80s vs Always-Teacher 809s)."""
    vid_id = spec["id"]
    left_r = FastSequentialReader(Path(spec["left"]["source"]))
    right_r = FastSequentialReader(Path(spec["right"]["source"]))

    l_dur = float(spec["left"].get("real_dur", left_r.duration))
    r_dur = float(spec["right"].get("real_dur", right_r.duration))
    l_calls = int(spec["left"].get("llm_calls", 2))
    r_calls = int(spec["right"].get("llm_calls", 52))
    is_sim = bool(spec.get("is_sim", False))
    color_grade = bool(spec.get("color_grade", not is_sim))

    # Map right (longer) episode into target video duration (e.g. 16 s) at matched speed
    target_s = float(spec.get("target_s", 16.0))
    max_real = max(l_dur, r_dur)
    speed = max_real / target_s
    out_frames = int(round(target_s * FPS))

    header_h = 84
    footer_h = 90
    panel_h = H - header_h - footer_h
    panel_w = (W - 28) // 2  # 626 px each

    enc = VideoEncoder(OUT_VID / f"{vid_id}.mp4", crf=int(spec.get("crf", 23)))
    poster_idx = int(out_frames * 0.45)

    for fi in range(out_frames):
        sim_t = (fi / max(1, out_frames - 1)) * max_real
        prog = fi / max(1, out_frames - 1)

        l_t = min(sim_t, l_dur)
        r_t = min(sim_t, r_dur)
        l_done = sim_t >= l_dur
        r_done = sim_t >= r_dur

        l_raw = left_r.get_at_sec(min(l_t, left_r.duration - 0.08))
        r_raw = right_r.get_at_sec(min(r_t, right_r.duration - 0.08))
        if is_sim:
            # Crop Head camera (left 1/3 of 1920x360)
            l_raw = l_raw[:, : l_raw.shape[1] // 3]
            r_raw = r_raw[:, : r_raw.shape[1] // 3]
        if color_grade:
            l_raw = color_grade_bgr(l_raw)
            r_raw = color_grade_bgr(r_raw)

        l_fit = fit_cover(l_raw, panel_w, panel_h)
        r_fit = fit_cover(r_raw, panel_w, panel_h)

        # Compose full 1280x720 dark editorial frame
        canvas = Image.new("RGBA", (W, H), (*PALETTE["bg_dark"], 255))
        canvas.paste(bgr_to_rgba(l_fit), (10, header_h))
        canvas.paste(bgr_to_rgba(r_fit), (18 + panel_w, header_h))
        draw = ImageDraw.Draw(canvas)

        # Borders around panels
        l_col = PALETTE["green"] if l_done else PALETTE["blue"]
        r_col = PALETTE["green"] if (r_done and spec["right"].get("success", True)) else PALETTE["red"]
        draw.rectangle([10, header_h, 10 + panel_w, header_h + panel_h], outline=l_col, width=3)
        draw.rectangle([18 + panel_w, header_h, 18 + 2 * panel_w, header_h + panel_h], outline=r_col, width=3)

        # Header titles & live clocks (flush-left, dead-center, flush-right so zero overlap)
        draw_pill(draw, 14, 20, spec["left"]["label"], font_size=16, dot_color=PALETTE["green"], border_color=PALETTE["green"], pad_x=12, pad_y=6)
        draw_pill(draw, W - 14, 20, spec["right"]["label"], font_size=16, dot_color=PALETTE["red"], border_color=PALETTE["red"], pad_x=12, pad_y=6, align_right=True)

        # Center speedup / comparison pill
        center_txt = spec.get("center_badge", f"{r_dur / max(l_dur, 1):.1f}× FASTER")
        fc = get_font("mono", 14)
        cb = draw.textbbox((0, 0), center_txt, font=fc)
        cw = cb[2] - cb[0] + 24
        draw.rounded_rectangle([(W - cw) // 2, 22, (W + cw) // 2, 54], radius=11, fill=(30, 41, 59, 240), outline=PALETTE["amber"], width=2)
        draw.text(((W - (cb[2] - cb[0])) // 2, 30), center_txt, font=fc, fill=PALETTE["amber"])

        # Per-panel live HUD counters inside top of each frame
        l_cur_calls = l_calls if l_done else min(l_calls, int(round((l_t / max(l_dur, 1)) * l_calls)))
        r_cur_calls = r_calls if r_done else min(r_calls, int(round((r_t / max(r_dur, 1)) * r_calls)))
        draw_pill(draw, 22, header_h + 14, f"TIME {format_mmss(l_t)}  |  VLM CALLS: {l_cur_calls}", font_style="mono", font_size=16, dot_color=PALETTE["green"])
        draw_pill(draw, 30 + panel_w, header_h + 14, f"TIME {format_mmss(r_t)}  |  VLM CALLS: {r_cur_calls}", font_style="mono", font_size=16, dot_color=PALETTE["red"])

        # Outcome overlays
        if l_done:
            # Subtle green tint veil on finished left panel
            veil = Image.new("RGBA", (panel_w, panel_h), (16, 185, 129, 32))
            canvas.alpha_composite(veil, (10, header_h))
            draw_stamp(canvas, 10 + panel_w // 2, header_h + panel_h // 2 - 26, spec["left"].get("done_text", f"DONE IN {format_mmss(l_dur)} · {l_calls} CALLS"), success=True, font_size=19, center=True, max_width=panel_w - 32)
        if not r_done and l_done:
            draw_pill(
                draw, 30 + panel_w, header_h + panel_h - 54,
                spec["right"].get("waiting_text", f"STILL WAITING ON PER-CHUNK VLM API (#{r_cur_calls}/{r_calls})..."),
                font_style="mono", font_size=14,
                bg=(153, 27, 27, 230), fg=PALETTE["white"], border_color=PALETTE["red"],
            )
        elif r_done:
            r_ok = bool(spec["right"].get("success", True))
            draw_stamp(canvas, 18 + panel_w + panel_w // 2, header_h + panel_h // 2 - 26, spec["right"].get("done_text", f"DONE IN {format_mmss(r_dur)} · {r_calls} CALLS"), success=r_ok, font_size=19, center=True, max_width=panel_w - 32)

        # Footer progress bars (auto-offset bx0 so label text never overlaps bars)
        fy = H - footer_h + 16
        f_lbl = get_font("bold", 15)
        draw.text((20, fy), spec["left"]["short"], font=f_lbl, fill=PALETTE["green"])
        draw.text((20, fy + 32), spec["right"]["short"], font=f_lbl, fill=PALETTE["red"])
        lw_lbl = draw.textbbox((0, 0), spec["left"]["short"], font=f_lbl)[2]
        rw_lbl = draw.textbbox((0, 0), spec["right"]["short"], font=f_lbl)[2]
        bx0, bx1 = max(230, int(max(lw_lbl, rw_lbl)) + 40), W - 24
        bw = bx1 - bx0
        # Left bar (scaled to max_real!)
        draw.rounded_rectangle([bx0, fy + 2, bx1, fy + 20], radius=6, fill=(30, 41, 59, 255))
        l_bar_w = int(bw * min(l_t, l_dur) / max_real)
        draw.rounded_rectangle([bx0, fy + 2, bx0 + max(8, l_bar_w), fy + 20], radius=6, fill=PALETTE["green"])
        # Right bar
        draw.rounded_rectangle([bx0, fy + 34, bx1, fy + 52], radius=6, fill=(30, 41, 59, 255))
        r_bar_w = int(bw * min(r_t, r_dur) / max_real)
        draw.rounded_rectangle([bx0, fy + 34, bx0 + max(8, r_bar_w), fy + 52], radius=6, fill=PALETTE["red"])

        enc.write_pil(canvas, is_poster=(fi == poster_idx))

    # Hold end frame 1.6 s
    end_rgb = np.asarray(canvas.convert("RGB"))
    for _ in range(int(1.6 * FPS)):
        enc.write_rgb(end_rgb)

    left_r.close()
    right_r.close()
    mb = enc.close(OUT_POSTER / f"{vid_id}.jpg")
    return vid_id, mb


def render_quad_paired(spec: dict[str, Any]) -> tuple[str, float]:
    """2x2 synchronized paired comparison (A, G, E, F) on the exact same layout."""
    vid_id = spec["id"]
    panels = spec["panels"]  # 4 items: A, G, E, F
    readers = [FastSequentialReader(Path(p["source"])) for p in panels]
    durs = [float(p.get("real_dur", r.duration)) for p, r in zip(panels, readers)]
    max_real = max(durs)
    speed = float(spec.get("speed", 6.5))
    out_dur = min(16.0, max(10.0, max_real / speed))
    speed = max_real / out_dur
    out_frames = int(round(out_dur * FPS))

    top_h = 52
    gap = 8
    pw = (W - gap * 3) // 2   # 628
    ph = (H - top_h - gap * 3) // 2  # 322
    coords = [
        (gap, top_h + gap),
        (gap * 2 + pw, top_h + gap),
        (gap, top_h + gap * 2 + ph),
        (gap * 2 + pw, top_h + gap * 2 + ph),
    ]

    enc = VideoEncoder(OUT_VID / f"{vid_id}.mp4", crf=23)
    poster_idx = int(out_frames * 0.72)

    for fi in range(out_frames):
        sim_t = (fi / max(1, out_frames - 1)) * max_real
        canvas = Image.new("RGBA", (W, H), (*PALETTE["bg_dark"], 255))
        draw = ImageDraw.Draw(canvas)

        # Header
        ft = get_font("bold", 19)
        draw.text((16, 14), spec["header"], font=ft, fill=PALETTE["white"])
        draw_pill(draw, W - 16, 10, f"{speed:.1f}× SYNCED  |  CLOCK {format_mmss(sim_t)}", font_style="mono", font_size=15, align_right=True)

        for idx, (p, reader, dur, (x, y)) in enumerate(zip(panels, readers, durs, coords)):
            t_cur = min(sim_t, dur)
            done = sim_t >= dur - 0.15
            fr = color_grade_bgr(reader.get_at_sec(min(t_cur, reader.duration - 0.08)))
            fit = fit_cover(fr, pw, ph)
            canvas.paste(bgr_to_rgba(fit), (x, y))

            is_ours = bool(p.get("ours", False))
            ok = bool(p.get("success", False))
            col = PALETTE["green"] if is_ours else PALETTE.get(p.get("color", "slate"), PALETTE["slate"])
            draw.rectangle([x, y, x + pw, y + ph], outline=col, width=4 if is_ours else 2)

            draw_pill(draw, x + 10, y + 10, p["label"], font_size=15, dot_color=col, border_color=col, pad_x=11, pad_y=5)
            calls_now = int(p["calls"]) if done else int(round((t_cur / max(dur, 1)) * int(p["calls"])))
            draw_pill(draw, x + pw - 10, y + 10, f"{format_mmss(t_cur)} · VLM {calls_now}", font_style="mono", font_size=14, align_right=True, pad_x=10, pad_y=5)

            if p.get("skill_note") and t_cur >= dur * 0.45 and not done:
                draw_pill(draw, x + 10, y + ph - 40, p["skill_note"], font_style="mono", font_size=13, bg=(36, 95, 160, 232), dot_color=PALETTE["amber"], pad_x=10, pad_y=5)

            if done:
                veil = Image.new("RGBA", (pw, ph), (22, 163, 74, 28) if ok else (220, 38, 38, 36))
                canvas.alpha_composite(veil, (x, y))
                draw_stamp(canvas, x + pw // 2 - 115, y + ph // 2 - 22, p.get("done_text", "SUCCESS" if ok else "FAILED"), success=ok, font_size=18)

        enc.write_pil(canvas, is_poster=(fi == poster_idx))

    end_rgb = np.asarray(canvas.convert("RGB"))
    for _ in range(int(1.6 * FPS)):
        enc.write_rgb(end_rgb)

    for r in readers:
        r.close()
    mb = enc.close(OUT_POSTER / f"{vid_id}.jpg")
    return vid_id, mb


def render_sim_recompose(spec: dict[str, Any]) -> tuple[str, float]:
    """Recompose 1920x360 RoboDojo 3-view sensors.mp4 into 1280x720 with real records.jsonl HUD."""
    vid_id = spec["id"]
    ep_dir = Path(spec["ep_dir"])
    mp4 = Path(spec["mp4_override"]) if spec.get("mp4_override") else (ep_dir / "robodojo_native/sensors.mp4")
    rp = ep_dir / "records.jsonl"
    reader = FastSequentialReader(mp4)
    recs = [json.loads(l) for l in open(rp, encoding="utf-8") if l.strip()] if rp.exists() else []
    n_segs = max(1, len(recs))
    guard_ms_lbl = spec.get("guard_ms_lbl", "1.38 ms")

    # Pre-classify segments for the live ribbon
    seg_info = []
    llm_cum = 0
    sk_cum = 0
    for idx, r in enumerate(recs):
        trig = r.get("trigger") or {}
        fd = r.get("final_decision") or {}
        sk = fd.get("skill_id")
        called = bool(trig.get("teacher_called"))
        mode = str(fd.get("mode", "student"))
        if called:
            llm_cum += 1
        if sk:
            sk_cum += 1
        if sk:
            tier, tcol = "tier2", PALETTE["blue"]
            sk_short = sk if len(sk) <= 34 else (sk[:33] + "…")
            status = f"TIER-2 SKILL: {sk_short} (0 LLM)"
        elif called and mode in ("edit", "eef"):
            tier, tcol = "tier3_edit", PALETTE["red"]
            status = f"SYSTEM 2 TIER-3 VLM: bounded {mode} ({fd.get('steps', 1)} steps)"
        elif called:
            tier, tcol = "tier3_ok", PALETTE["amber"]
            status = "SYSTEM 2 HEARTBEAT / CHECK: nominal (approved)"
        else:
            tier, tcol = "fast", PALETTE["green"]
            status = f"SYSTEM 0 GUARD PASS ({guard_ms_lbl}) · FAST PATH (0 LLM)"
        seg_info.append({"idx": idx, "tier": tier, "color": tcol, "status": status, "llm": llm_cum, "skills": sk_cum})

    speed = float(spec.get("speed", 3.2))
    out_dur = min(15.0, max(9.0, reader.duration / speed))
    speed = reader.duration / out_dur
    out_frames = int(round(out_dur * FPS))

    enc = VideoEncoder(OUT_VID / f"{vid_id}.mp4", crf=23)
    poster_idx = int(out_frames * 0.5)

    for fi in range(out_frames):
        prog = fi / max(1, out_frames - 1)
        t_src = min(prog * reader.duration, reader.duration - 0.05)
        raw = reader.get_at_sec(t_src)  # 1920 x 360 -> 3 x 640x360
        cw = raw.shape[1] // 3
        head_bgr = raw[:, :cw]
        lw_bgr = raw[:, cw : 2 * cw]
        rw_bgr = raw[:, 2 * cw :]

        canvas = Image.new("RGBA", (W, H), (*PALETTE["bg_dark"], 255))
        draw = ImageDraw.Draw(canvas)

        # Top header bar (64 px)
        draw_pill(draw, 20, 14, spec["title"], font_size=17, dot_color=PALETTE["blue"], border_color=PALETTE["blue"])
        si = seg_info[min(n_segs - 1, int(prog * n_segs))] if seg_info else {"idx": 0, "color": PALETTE["green"], "status": "Fast Path", "llm": 0, "skills": 0}
        b1 = draw_pill(draw, W - 20, 14, f"{speed:.1f}×", font_style="mono", font_size=15, bg=(30, 41, 59, 230), align_right=True)
        b2 = draw_pill(draw, b1[0] - 8, 14, f"SKILLS: {si['skills']}", font_style="mono", font_size=15, dot_color=PALETTE["blue"], align_right=True)
        b3 = draw_pill(draw, b2[0] - 8, 14, f"LLM: {si['llm']}", font_style="mono", font_size=15, dot_color=PALETTE["amber"], align_right=True)
        draw_pill(draw, b3[0] - 8, 14, f"LOGIC {guard_ms_lbl} · 0 GT", font_style="mono", font_size=14, dot_color=PALETTE["green"], align_right=True)

        # Main Head View (856 x 482)
        hx, hy, hw, hh = 20, 70, 856, 482
        head_fit = fit_cover(head_bgr, hw, hh)
        canvas.paste(bgr_to_rgba(head_fit), (hx, hy))
        draw.rectangle([hx, hy, hx + hw, hy + hh], outline=si["color"], width=3)
        draw_pill(draw, hx + 12, hy + 12, "HEAD CAMERA (ARX-X5 · 14-DoF)", font_style="mono", font_size=13)

        # Dual Wrist Stack on Right (376 x 235 each)
        wx, ww, wh = 888, 372, 235
        lw_fit = fit_cover(lw_bgr, ww, wh)
        rw_fit = fit_cover(rw_bgr, ww, wh)
        canvas.paste(bgr_to_rgba(lw_fit), (wx, 70))
        canvas.paste(bgr_to_rgba(rw_fit), (wx, 70 + wh + 12))
        draw.rectangle([wx, 70, wx + ww, 70 + wh], outline=(71, 85, 105, 255), width=2)
        draw.rectangle([wx, 70 + wh + 12, wx + ww, 70 + 2 * wh + 12], outline=(71, 85, 105, 255), width=2)
        draw_pill(draw, wx + 10, 80, "LEFT WRIST", font_style="mono", font_size=13, dot_color=PALETTE["blue"])
        draw_pill(draw, wx + 10, 70 + wh + 22, "RIGHT WRIST", font_style="mono", font_size=13, dot_color=PALETTE["emerald"])

        # Bottom Live Telemetry Dock (y = 564 .. 706)
        dy = 564
        draw.rounded_rectangle([20, dy, W - 20, H - 14], radius=12, fill=(15, 23, 42, 255), outline=(51, 65, 85, 255), width=2)
        draw_pill(
            draw, 34, dy + 12,
            f"SEG {si['idx']:02d}/{n_segs:02d}  ·  {si['status']}",
            font_style="mono", font_size=15,
            bg=(30, 41, 59, 255), dot_color=si["color"], border_color=si["color"],
            pad_x=12, pad_y=6, radius=9,
        )
        # Color-coded legend flush-right inside dock (zero overlap with status pill)
        f_leg = get_font("reg", 13)
        leg_items = [
            (PALETTE["green"], "Fast"),
            (PALETTE["blue"], "Tier-2 Skill"),
            (PALETTE["amber"], "Heartbeat"),
            (PALETTE["red"], "Tier-3 Edit"),
        ]
        lx = W - 36
        for lcol, ltxt in reversed(leg_items):
            tw = draw.textbbox((0, 0), ltxt, font=f_leg)[2]
            lx -= tw
            draw.text((lx, dy + 19), ltxt, font=f_leg, fill=PALETTE["muted"])
            lx -= 15
            draw.rounded_rectangle([lx, dy + 22, lx + 10, dy + 32], radius=2, fill=lcol)
            lx -= 16

        # Per-segment colored ribbon
        rx0, rx1, ry0, ry1 = 36, W - 36, dy + 62, dy + 94
        rw_tot = rx1 - rx0
        seg_w = rw_tot / max(1, n_segs)
        for s_item in seg_info:
            sx0 = int(rx0 + s_item["idx"] * seg_w)
            sx1 = max(sx0 + 2, int(rx0 + (s_item["idx"] + 1) * seg_w) - 2)
            draw.rounded_rectangle([sx0, ry0, sx1, ry1], radius=3, fill=s_item["color"])
        # Playhead marker
        px = int(rx0 + prog * rw_tot)
        draw.rectangle([px - 2, ry0 - 5, px + 2, ry1 + 5], fill=PALETTE["white"])

        # Bottom caption note
        draw.text((36, dy + 106), spec.get("caption", ""), font=get_font("reg", 15), fill=PALETTE["muted"])

        enc.write_pil(canvas, is_poster=(fi == poster_idx))

    # Final stamp hold (centered inside Head Camera view)
    draw_stamp(canvas, 20 + 856 // 2, 70 + 482 // 2 - 22, spec.get("done_text", "NATIVE SUCCESS (100%)"), success=True, font_size=21, center=True, max_width=810)
    end_rgb = np.asarray(canvas.convert("RGB"))
    for _ in range(int(1.4 * FPS)):
        enc.write_rgb(end_rgb)

    reader.close()
    mb = enc.close(OUT_POSTER / f"{vid_id}.jpg")
    return vid_id, mb


def stream_clip_frames(mp4_path: Path, t0: float, dur_s: float, speed: float = 1.0, fade_in: float = 0.0, fade_out: float = 0.0) -> list[np.ndarray]:
    """Read already-rendered 1280x720 clip slice into RGB frames for montage stitching."""
    r = FastSequentialReader(mp4_path)
    n = max(1, int(round(dur_s * FPS)))
    frames = []
    for i in range(n):
        t = min(t0 + (i / FPS) * speed, max(0.0, r.duration - 0.05))
        bgr = r.get_at_sec(t)
        rgb = cv2.cvtColor(fit_cover(bgr, W, H), cv2.COLOR_BGR2RGB)
        frames.append(rgb)
    r.close()
    return frames


def write_crossfaded_segments(enc: VideoEncoder, segments: list[list[np.ndarray]], xfade_frames: int = 10, poster_seg_idx: int = 1) -> None:
    """Write a list of frame sequences with silky linear crossfades."""
    if not segments:
        return
    prev = segments[0]
    for si, seg in enumerate(segments):
        if si == 0:
            for j, fr in enumerate(seg[:-xfade_frames] if len(segments) > 1 and len(seg) > xfade_frames else seg):
                enc.write_rgb(fr, is_poster=(si == poster_seg_idx and j == len(seg) // 2))
            prev = seg
        else:
            n_blend = min(xfade_frames, len(prev), len(seg))
            tail = prev[-n_blend:]
            head = seg[:n_blend]
            for b in range(n_blend):
                alpha = (b + 1) / (n_blend + 1)
                blended = cv2.addWeighted(tail[b], 1.0 - alpha, head[b], alpha, 0.0)
                enc.write_rgb(blended)
            body = seg[n_blend : (-xfade_frames if si < len(segments) - 1 and len(seg) > 2 * xfade_frames else len(seg))]
            for j, fr in enumerate(body):
                enc.write_rgb(fr, is_poster=(si == poster_seg_idx and j == len(body) // 2))
            prev = seg


def render_hero_teaser() -> tuple[str, float]:
    """22-second high-energy muted autoplay Hero Teaser reel (~3 MB)."""
    vid_id = "hero_teaser"
    segments: list[list[np.ndarray]] = []

    c1 = make_title_card(
        W, H,
        kicker="IEEE RA-L 2026  ·  TOCF (SYSTEM 2 · 1 · 0)",
        title="Teach Once, Compile Forever",
        subtitle="Compiling VLM Supervision of VLA Policies into Failure Detectors and Recovery Skills",
        pills=[("58.3% Sim (n=60)", "blue"), ("Real F 100/80% · C 90/67%", "green"), ("6.3x-16.1x Faster", "amber")],
        accent_name="blue",
    )
    segments.append([c1] * int(2.2 * FPS))
    segments.append(stream_clip_frames(OUT_VID / "real_r1_race_C_vs_B.mp4", 1.8, 3.8, speed=1.35))
    segments.append(stream_clip_frames(OUT_VID / "real_r1_spotlight_F.mp4", 4.5, 3.2, speed=1.15))
    segments.append(stream_clip_frames(OUT_VID / "real_r2_modeC.mp4", 3.0, 3.4, speed=1.15))
    segments.append(stream_clip_frames(OUT_VID / "sim_cover_blocks.mp4", 2.0, 3.2, speed=1.25))
    segments.append(stream_clip_frames(OUT_VID / "sim_general_pickup.mp4", 1.5, 3.0, speed=1.15))

    c_end = make_title_card(
        W, H,
        kicker="245 BLIND PHYSICAL TRIALS  ·  ZERO SIM MANUAL EDITS",
        title="System 0 Detectors (< 1.4 ms)  ->  Local Recovery",
        subtitle="4 RoboDojo Tasks (n=60, 11.8x Less Wait)  ·  0-VLM C: 90%/67% (16.1x/8.5x)  ·  F: 100%/80%",
        pills=[("+23.3 pp vs pi0.5", "blue"), ("0-VLM C: 28/35 (80%)", "teal"), ("F: 0 Paired Losses (4 Baselines)", "green")],
        accent_name="emerald",
    )
    segments.append([c_end] * int(2.2 * FPS))

    enc = VideoEncoder(OUT_VID / f"{vid_id}.mp4", crf=24, maxrate="2200k")
    write_crossfaded_segments(enc, segments, xfade_frames=10, poster_seg_idx=1)
    mb = enc.close(OUT_POSTER / f"{vid_id}.jpg")
    return vid_id, mb


def render_overview_full() -> tuple[str, float]:
    """~125-second complete paper story video (<=19 MB, also exported for IEEE RA-L submission)."""
    vid_id = "overview_full"
    segments: list[list[np.ndarray]] = []

    def card(kicker: str, title: str, subtitle: str, pills=None, accent="blue", sec: float = 2.6):
        fr = make_title_card(W, H, kicker, title, subtitle, pills, accent)
        segments.append([fr] * int(sec * FPS))

    card(
        "IEEE ROBOTICS AND AUTOMATION LETTERS (RA-L)",
        "Teach Once, Compile Forever",
        "TOCF: Compiling LLM Supervision of VLA Policies\ninto Local Python Guards and Bounded Skills",
        [("4 Sim Tasks (n=60)", "blue"), ("211 Real Trials", "emerald"), ("5-Gate L0->L5", "violet")],
        "blue", 3.2,
    )

    # Ch 1: Motivation & Speed Race
    card(
        "01  ·  MOTIVATION",
        "Per-Chunk VLM Review Is 100x Too Slow",
        "75.9% of continuous-review calls merely approve the frozen VLA,\nspending 17.7 min (sim) and up to 20.9 min (hardware) waiting on APIs.",
        [("pi0.5: 0.17 s/chunk", "green"), ("VLM: 14-20 s/call", "red")],
        "red", 3.0,
    )
    segments.append(stream_clip_frames(OUT_VID / "real_r1_race_F_vs_B.mp4", 0.0, 12.5, speed=1.2))

    # Ch 2: Architecture (updated Fig. 2 = fig3_system_architecture.webp)
    fig3_p = SITE_ROOT / "media/figures/fig3_system_architecture.webp"
    if fig3_p.exists():
        fig_im = Image.open(fig3_p).convert("RGB")
        bg = Image.new("RGBA", (W, H), (248, 250, 252, 255))
        scale = min((W - 60) / fig_im.width, (H - 130) / fig_im.height)
        nw, nh = int(fig_im.width * scale), int(fig_im.height * scale)
        bg.paste(fig_im.resize((nw, nh), Image.LANCZOS).convert("RGBA"), ((W - nw) // 2, 74 + (H - 130 - nh) // 2))
        d = ImageDraw.Draw(bg)
        draw_pill(d, 24, 18, "02 · OFFLINE FIVE-GATE COMPILER & SYSTEM 2/1/0 LOOP", font_size=17, dot_color=PALETTE["blue"])
        draw_pill(d, W - 24, 18, "L4: 11 pkgs · 3,829 LOC · 0 Sim Manual Edits", font_style="mono", font_size=14, align_right=True)
        segments.append([np.asarray(bg.convert("RGB"))] * int(4.5 * FPS))

    # Ch 3: 4-Task RoboDojo & Zero-Shot OOD
    card(
        "03  ·  FOUR-TASK ROBODOJO BENCHMARK (60 RUNS / METHOD)",
        "58.3% Success · Well Above All Active Baselines",
        "14.9x Less Wait & 85.5% Fewer Calls vs. Teacher B · Dropping Tier-2 Skills Cuts 20.0 pp",
        [("Bottles 100%", "green"), ("Cover 53% (vs 0% D)", "violet"), ("Pickup 53% (Listing 1)", "amber")],
        "blue", 3.2,
    )
    segments.append(stream_clip_frames(OUT_VID / "sim_cover_blocks.mp4", 0.0, 9.5, speed=1.25))
    segments.append(stream_clip_frames(OUT_VID / "sim_compare_cover_F_vs_D.mp4", 0.0, 9.5, speed=1.25))
    segments.append(stream_clip_frames(OUT_VID / "sim_general_pickup.mp4", 0.0, 8.5, speed=1.15))
    segments.append(stream_clip_frames(OUT_VID / "sim_ood_pack_box.mp4", 0.0, 9.0, speed=1.25))

    # Ch 4: Real Robot R1 (F + 0-LLM Mode C)
    card(
        "04  ·  PHYSICAL AGILEX PIPER X — TASK R1 (BIN-DROP)",
        "F: 100% (20/20)  ·  Zero-LLM Mode C: 90% (18/20)",
        "0.29 mm Calib. · 0.57-0.59 ms Guard Logic · C Runs 15.9x Faster at $0 (28 Local Repairs, 0.84% Steps)",
        [("0-LLM C: 90% (15.9x)", "teal"), ("3-Tier F: 100% (10.9x)", "green"), ("vs 50% Pure pi0.5", "slate")],
        "green", 2.8,
    )
    segments.append(stream_clip_frames(OUT_VID / "real_r1_modeC.mp4", 0.0, 9.5, speed=1.25))
    segments.append(stream_clip_frames(OUT_VID / "real_r1_quad_L3.mp4", 0.0, 9.5, speed=1.25))

    # Ch 5: Real Robot R2 (F + 0-LLM Mode C) & Zero-Shot S2R
    card(
        "05  ·  PHYSICAL AGILEX PIPER X — TASK R2 (3-RULE SORT)",
        "Closing the Semantic Blind Spot: C 66.7% · F 80.0%",
        "Zero-LLM C (Rules 5/2/3, 7.6x faster) Doubles G/E/S2R (33.3%, 0/5 Rule C) at $0.\n3-Tier F Reaches 80.0% (Rules 5/3/4, 98.5% Local) & Recovers Exploration in 3 Episodes.",
        [("0-LLM C: 66.7% (7.6x)", "teal"), ("3-Tier F: 80.0% (5.6x)", "amber"), ("vs 33.3% G/E/S2R", "slate")],
        "amber", 3.2,
    )
    segments.append(stream_clip_frames(OUT_VID / "real_r2_modeC.mp4", 0.0, 9.5, speed=1.25))
    segments.append(stream_clip_frames(OUT_VID / "real_r2_ruleB.mp4", 0.0, 9.0, speed=1.3))
    segments.append(stream_clip_frames(OUT_VID / "real_s2r_L0.mp4", 0.0, 6.0, speed=1.35))

    # Closing card
    card(
        "TOCF  ·  TEACH ONCE, COMPILE FOREVER",
        "Fast, Auditable, Decoupled System 2 / 1 / 0 Control",
        "58.3% Sim (n=60, 14.9x less wait) · 211 Real Trials: 0-LLM C 90%/67% (15.9x/7.6x) & F 100%/80%\nFull Compiled Libraries, Multi-View Traces & Audit Logs on Project Companion Page",
        [("L4: 11 pkgs / 3,829 LOC", "violet"), ("0-LLM C: 80% Pooled", "teal"), ("2-3 Ep Real Payback", "emerald")],
        "emerald", 3.5,
    )

    enc = VideoEncoder(OUT_VID / f"{vid_id}.mp4", crf=25, maxrate="1200k", threads=8)
    write_crossfaded_segments(enc, segments, xfade_frames=10, poster_seg_idx=0)
    mb = enc.close(OUT_POSTER / f"{vid_id}.jpg")

    OUT_EXPORT.mkdir(parents=True, exist_ok=True)
    import shutil
    shutil.copy2(OUT_VID / f"{vid_id}.mp4", OUT_EXPORT / "ral_supplementary_video.mp4")
    return vid_id, mb


def get_base_specs() -> list[tuple[str, dict[str, Any]]]:
    v12 = EXT_CAM / "video12"
    return [
        # 1. Signature 10.1x Speed Race (L0: Both Succeed!)
        ("race", {
            "id": "real_r1_race_F_vs_B",
            "left": {
                "source": str(EXT_CAM / "video9/L0/F.mp4"),
                "label": "TOCF (Ours · L_r3)",
                "short": "TOCF (1:20)",
                "real_dur": 80.1,
                "llm_calls": 2,
                "success": True,
                "done_text": "DONE IN 1:20 · 2 VLM CALLS",
            },
            "right": {
                "source": str(EXT_CAM / "video9/L0/B.mp4"),
                "label": "Always-On Teacher B (52 Calls)",
                "short": "Teacher B (13:29)",
                "real_dur": 809.3,
                "llm_calls": 52,
                "success": True,
                "done_text": "DONE IN 13:29 · 52 VLM CALLS",
                "waiting_text": "STILL WAITING ON PER-CHUNK VLM REVIEWS...",
            },
            "center_badge": "10.1× ON L0 · 11.0× MEAN SPEEDUP",
            "target_s": 16.5,
            "color_grade": True,
        }),

        # 1b. Zero-VLM Mode C 12.6x L0 (16.1x Mean) Speed Race vs Teacher B (Exact Same L0!)
        ("race", {
            "id": "real_r1_race_C_vs_B",
            "left": {
                "source": str(EXT_CAM / "video13/task2_c/T2/L0.mp4"),
                "label": "TOCF-Local C (0 VLM · L_r3)",
                "short": "Mode C 0-VLM (1:04)",
                "real_dur": 64.3,
                "llm_calls": 0,
                "success": True,
                "done_text": "DONE IN 1:04 · 0 VLM CALLS ($0)",
            },
            "right": {
                "source": str(EXT_CAM / "video9/L0/B.mp4"),
                "label": "Always-On Teacher B (52 Calls)",
                "short": "Teacher B (13:29)",
                "real_dur": 809.3,
                "llm_calls": 52,
                "success": True,
                "done_text": "DONE IN 13:29 · 52 VLM CALLS",
                "waiting_text": "STILL WAITING ON PER-CHUNK VLM REVIEWS...",
            },
            "center_badge": "12.6× ON L0 · 16.1× MEAN (0 VLM)",
            "target_s": 16.0,
            "color_grade": True,
        }),

        # 2a. Zero-VLM Real-Robot Mode C — Task R1 (T2/L1: 68.0 s, 0 VLM, 3 local skills!)
        ("single", {
            "id": "real_r1_modeC",
            "source": str(EXT_CAM / "video13/task2_c/T2/L1.mp4"),
            "trim_start": 0.8,
            "speed": 5.5,
            "badge_text": "TOCF-Local C (Real R1 · 0 VLM · L_r3)",
            "badge_color": "teal",
            "guard_ms": "0.57 ms",
            "llm_calls": 0,
            "outcome_ok": True,
            "outcome_text": "0-VLM MODE C: 90.0% (18/20) · 16.1× FASTER",
            "poster_on_freeze": True,
            "freeze": {
                "at_frac": 0.72,
                "dur_s": 1.2,
                "box_norm": [0.38, 0.30, 0.56, 0.65],
                "label": "0.57 ms GUARD -> sk_rim_clearance_lift_v2 (0 VLM · $0)",
                "color": "teal",
            },
            "pip": {
                "window_frac": [0.22, 0.90],
                "left": str(GZH_ROOT / "piper/logs/pipeline/real_bottles_into_bin_review_then_execute_20261224_100541/evidence/permit-abb37eadeb/before/cam_left_wrist.jpg"),
                "right": str(GZH_ROOT / "piper/logs/pipeline/real_bottles_into_bin_review_then_execute_20261224_100541/evidence/permit-2cd83b70c8/before/cam_right_wrist.jpg"),
            },
            "subtitles": [
                {"frac": [0.0, 0.38], "title": "Zero-VLM Standalone Execution of Compiled L_r3", "desc": "K=8 heartbeat disabled · Pure pi0.5 + 0.57 ms System 0 guards (0 API calls, $0.00)"},
                {"frac": [0.38, 0.74], "title": "3 Local Skills Fire Automatically (1 Nudge + 2 Rim Lifts)", "desc": "Coffee bottle nudged into bin; white bottle lifted cleanly over 16 cm rim"},
                {"frac": [0.74, 1.0], "title": "90.0% (18/20) Unattended SR in 78.8 s Mean (16.1x Faster)", "desc": "Beats Pure pi0.5 9-1 (p=0.0215) · 28 local repairs editing only 0.84% of steps"},
            ],
        }),

        # 2b. Zero-VLM Real-Robot Mode C — Task R2 Rule C (ruleC/L1: 90.4 s, 0 VLM, 7× local reroute!)
        ("single", {
            "id": "real_r2_modeC",
            "source": str(EXT_CAM / "video13/task1_c/ruleC/L1.mp4"),
            "trim_start": 0.8,
            "speed": 6.8,
            "badge_text": "TOCF-Local C (Real R2 · Rule C · 0 VLM)",
            "badge_color": "teal",
            "rule_strip": "RULE C (0 VLM): Carton->Blue  |  Bottle->Yellow  |  Block->Red",
            "guard_ms": "0.92 ms",
            "llm_calls": 0,
            "outcome_ok": True,
            "outcome_text": "0-VLM MODE C: 66.7% (2× G/E/S2R) · 8.5× FASTER",
            "poster_on_freeze": True,
            "freeze": {
                "at_frac": 0.88,
                "dur_s": 1.25,
                "box_norm": [0.34, 0.42, 0.50, 0.72],
                "label": "0.92 ms SEMANTIC GUARD -> 7x Local Reroute (0 VLM · $0)",
                "color": "emerald",
            },
            "pip": {
                "window_frac": [0.32, 0.92],
                "left": str(GZH_ROOT / "piper/logs/pipeline/real_classify_objects_review_then_execute_20261223_235844/evidence/permit-d79ed1bada/before/cam_right_wrist.jpg"),
                "right": str(GZH_ROOT / "piper/logs/pipeline/real_classify_objects_review_then_execute_20261223_235844/evidence/permit-4cb11f0577/before/cam_right_wrist.jpg"),
            },
            "subtitles": [
                {"frac": [0.0, 0.36], "title": "Zero-VLM Mode C on Hardest Permuted Rule C (0/5 All Baselines)", "desc": "Compiled L_c3 runs with 0 API calls at 0.92 ms guard logic latency"},
                {"frac": [0.36, 0.74], "title": "7x sk_r2_reroute_to_target_basket_v2 Override Rule-A Habit", "desc": "Red Block rerouted into Middle Red bin; Yakult Bottle rerouted into Left Yellow bin"},
                {"frac": [0.74, 1.0], "title": "66.7% Overall (Rules 5/2/3) · 8.5x Faster Than Teacher B", "desc": "Doubles G, E & S2R (33.3%) at $0 · 144 local fixes editing just 1.30% of steps"},
            ],
        }),

        # 2. Task R1 Spotlight (L3 with double sk_nudge_into_bin + wrist PiP + freeze callout)
        ("single", {
            "id": "real_r1_spotlight_F",
            "source": str(EXT_CAM / "video9/L3/F.mp4"),
            "trim_start": 1.0,
            "speed": 7.2,
            "badge_text": "TOCF (Ours · Real R1 · L_r3)",
            "badge_color": "green",
            "guard_ms": "0.59 ms",
            "llm_calls": 3,
            "outcome_ok": True,
            "outcome_text": "100% SUCCESS (20/20) · 2× LOCAL SKILL",
            "poster_on_freeze": True,
            "freeze": {
                "at_frac": 0.52,
                "dur_s": 1.2,
                "box_norm": [0.40, 0.30, 0.62, 0.68],
                "label": "0.59 ms GUARD -> sk_nudge_into_bin (+2.8cm, 0 LLM)",
                "color": "amber",
            },
            "pip": {
                "window_frac": [0.22, 0.88],
                "left": str(ENH_DIR / "wrist_r1_p13_L.jpg"),
                "right": str(ENH_DIR / "wrist_r1_p13_R.jpg"),
            },
            "subtitles": [
                {"frac": [0.0, 0.36], "title": "Fast Path: Frozen pi0.5 Dual-Arm Grasp & Lift", "desc": "Sensor-only guards pass in 0.59 ms · Zero LLM calls on nominal segments"},
                {"frac": [0.36, 0.72], "title": "Near-Rim Hover Intercepted Locally (0 LLM)", "desc": "Intent guard triggers bounded sk_nudge_into_bin (+2.8 cm inward, +1.5 cm Z)"},
                {"frac": [0.72, 1.0], "title": "Clean Dual-Bottle Drop into 16 cm Tall Bin", "desc": "18/18 real R1 anomalies resolved locally · 100.0% unattended eval SR (20/20)"},
            ],
        }),

        # 3. R1 Paired Quad L3 (A/G/E ALL FAIL, ONLY F SUCCEEDS!)
        ("quad", {
            "id": "real_r1_quad_L3",
            "header": "Task R1 Paired Evaluation · Layout L3 (All 3 Baselines Fail -> TOCF Succeeds)",
            "speed": 7.0,
            "panels": [
                {"source": str(EXT_CAM / "video9/L3/A.mp4"), "label": "A · Pure pi0.5 (LoRA)", "calls": 0, "success": False, "color": "slate", "done_text": "FAILED (Rim Drop)"},
                {"source": str(EXT_CAM / "video9/L3/G.mp4"), "label": "G · VLA-Corrector (LVM)", "calls": 0, "success": False, "color": "violet", "done_text": "FAILED (Missed Rim)"},
                {"source": str(EXT_CAM / "video9/L3/E.mp4"), "label": "E · Periodic Review (k=8)", "calls": 2, "success": False, "color": "amber", "done_text": "FAILED (Late Check)"},
                {"source": str(EXT_CAM / "video9/L3/F.mp4"), "label": "F · TOCF (Ours)", "calls": 3, "success": True, "ours": True, "skill_note": "TIER-2: 2× sk_nudge_into_bin (0 LLM)", "done_text": "SUCCESS (100%)"},
            ],
        }),

        # 4. R1 Paired Quad L4
        ("quad", {
            "id": "real_r1_quad_L4",
            "header": "Task R1 Paired Evaluation · Layout L4 (Empty-Grasp Reopen + Bin-Centering Nudge)",
            "speed": 6.8,
            "panels": [
                {"source": str(EXT_CAM / "video9/L4/A.mp4"), "label": "A · Pure pi0.5 (LoRA)", "calls": 0, "success": False, "color": "slate", "done_text": "FAILED"},
                {"source": str(EXT_CAM / "video9/L4/G.mp4"), "label": "G · VLA-Corrector (LVM)", "calls": 0, "success": True, "color": "violet", "done_text": "SUCCESS"},
                {"source": str(EXT_CAM / "video9/L4/E.mp4"), "label": "E · Periodic Review (k=8)", "calls": 3, "success": False, "color": "amber", "done_text": "FAILED"},
                {"source": str(EXT_CAM / "video9/L4/F.mp4"), "label": "F · TOCF (Ours)", "calls": 3, "success": True, "ours": True, "skill_note": "TIER-2: reopen_v2 + nudge_into_bin", "done_text": "SUCCESS (100%)"},
            ],
        }),

        # 5. R1 Paired Quad Block 2 L3
        ("quad", {
            "id": "real_r1_quad_b2L3",
            "header": "Task R1 Paired Evaluation · Block 2 Layout L3 (Blind Paired Replication)",
            "speed": 8.0,
            "panels": [
                {"source": str(EXT_CAM / "video10/b2/L3/A.mp4"), "label": "A · Pure pi0.5 (LoRA)", "calls": 0, "success": False, "color": "slate", "done_text": "FAILED"},
                {"source": str(EXT_CAM / "video10/b2/L3/G.mp4"), "label": "G · VLA-Corrector (LVM)", "calls": 0, "success": False, "color": "violet", "done_text": "FAILED"},
                {"source": str(EXT_CAM / "video10/b2/L3/E.mp4"), "label": "E · Periodic Review (k=8)", "calls": 3, "success": True, "color": "amber", "done_text": "SUCCESS"},
                {"source": str(EXT_CAM / "video10/b2/L3/F.mp4"), "label": "F · TOCF (Ours)", "calls": 3, "success": True, "ours": True, "skill_note": "TIER-2: reopen_v2 + nudge_into_bin", "done_text": "SUCCESS (100%)"},
            ],
        }),

        # 6. Task R2 Rule A (v0)
        ("single", {
            "id": "real_r2_ruleA",
            "source": str(v12 / "2fc3b906d7b92998fed08eb8bb12825c.mp4"),
            "trim_start": 1.0,
            "speed": 7.0,
            "badge_text": "TOCF (Ours · Real R2 · Rule A)",
            "badge_color": "green",
            "rule_strip": "RULE A: Carton->Blue  |  Bottle->Red  |  Block->Yellow",
            "guard_ms": "0.94 ms",
            "llm_calls": 4,
            "outcome_ok": True,
            "outcome_text": "RULE A SUCCESS (5/5 = 100%)",
            "pip": {
                "window_frac": [0.20, 0.85],
                "left": str(ENH_DIR / "wrist_r2_p4_L.jpg"),
                "right": str(ENH_DIR / "wrist_r2_carton.jpg"),
            },
            "subtitles": [
                {"frac": [0.0, 0.45], "title": "Rule A: Nominal Semantic Basket Verification", "desc": "0.94 ms guards confirm Carton->Blue & Bottle->Red corridors with 0 VLM wait"},
                {"frac": [0.45, 1.0], "title": "All 3 Objects Sorted + Dual-Arm Return Home", "desc": "100% (5/5) on Rule A · 6.3x faster than Always-On Teacher B"},
            ],
        }),

        # 7. Task R2 Rule B (v9: Carton -> Red, Bottle -> Blue, Block -> Yellow!)
        ("single", {
            "id": "real_r2_ruleB",
            "source": str(v12 / "f61833a855e5c2b5b837b5b3b127771d.mp4"),
            "trim_start": 1.0,
            "speed": 6.5,
            "badge_text": "TOCF (Ours · Real R2 · Rule B)",
            "badge_color": "blue",
            "rule_strip": "RULE B: Carton->Red  |  Bottle->Blue  |  Block->Yellow",
            "guard_ms": "0.94 ms",
            "llm_calls": 4,
            "outcome_ok": True,
            "outcome_text": "RULE B REROUTED · 0 LLM REPAIR",
            "poster_on_freeze": True,
            "freeze": {
                "at_frac": 0.48,
                "dur_s": 1.25,
                "box_norm": [0.45, 0.44, 0.62, 0.72],
                "label": "0.94 ms GUARD: Rule-A Slip -> Reroute Carton to RED Bin",
                "color": "amber",
            },
            "pip": {
                "window_frac": [0.25, 0.85],
                "left": str(ENH_DIR / "wrist_r2_p30_R.jpg"),
                "right": str(ENH_DIR / "wrist_r2_p33_R.jpg"),
            },
            "subtitles": [
                {"frac": [0.0, 0.38], "title": "Rule B Swaps Carton & Bottle Destinations", "desc": "Pure pi0.5 fails 0/5 due to Rule-A habit bias; visual monitors miss smooth slips"},
                {"frac": [0.38, 0.75], "title": "Semantic Intent Guard Intercepts Wrong-Basket Path", "desc": "Tier-2 sk_r2_reroute_to_target_basket_v2 shifts Carton cleanly to Middle Red bin"},
                {"frac": [0.75, 1.0], "title": "All 3 Objects Sorted Under Permuted Rule B", "desc": "130/132 (98.5%) Task R2 anomalies resolved locally with 0 LLM calls"},
            ],
        }),

        # 8. Task R2 Rule C (v7: Carton -> Blue, Bottle -> Yellow, Block -> Red!)
        ("single", {
            "id": "real_r2_ruleC",
            "source": str(v12 / "aaf45bf1085b984a10f35112f85e9f70.mp4"),
            "trim_start": 1.0,
            "speed": 7.0,
            "badge_text": "TOCF (Ours · Real R2 · Rule C)",
            "badge_color": "amber",
            "rule_strip": "RULE C: Carton->Blue  |  Bottle->Yellow  |  Block->Red",
            "guard_ms": "0.94 ms",
            "llm_calls": 5,
            "outcome_ok": True,
            "outcome_text": "RULE C SUCCESS (4/5 vs 0/5 ALL BASELINES)",
            "poster_on_freeze": True,
            "freeze": {
                "at_frac": 0.54,
                "dur_s": 1.2,
                "box_norm": [0.32, 0.45, 0.56, 0.78],
                "label": "0.94 ms SEMANTIC GUARD: Reroute Bottle->Yellow & Block->Red",
                "color": "emerald",
            },
            "pip": {
                "window_frac": [0.30, 0.88],
                "left": str(ENH_DIR / "wrist_r2_wrong.jpg"),
                "right": str(ENH_DIR / "wrist_r2_right.jpg"),
            },
            "subtitles": [
                {"frac": [0.0, 0.42], "title": "Hardest Regime: Rule C (0/5 for A, G, E & S2R)", "desc": "All 4 active baselines score 0% on Rule C due to semantic habit bias"},
                {"frac": [0.42, 0.78], "title": "Bounded High-Clearance Local Rerouting (z >= 155 mm)", "desc": "Compiled lib.c3 clears 11 cm basket dividers and routes each object accurately"},
                {"frac": [0.78, 1.0], "title": "Rule C Complete: 80.0% Overall Task R2 Blind Eval", "desc": "Zero paired losses vs Pure pi0.5 (p=0.0039), G (p=0.0156), E (p=0.0156)"},
            ],
        }),

        # 9. R2 Extra Fast Nominal (v1)
        ("single", {
            "id": "real_r2_extra_fastA",
            "source": str(v12 / "3ee88413c1afec3fdcdac62be4786c26.mp4"),
            "trim_start": 1.0,
            "speed": 6.0,
            "badge_text": "TOCF · Rule A Fast Path (69 s)",
            "badge_color": "green",
            "rule_strip": "RULE A: Carton->Blue  |  Bottle->Red  |  Block->Yellow",
            "guard_ms": "0.94 ms",
            "llm_calls": 4,
            "outcome_ok": True,
            "outcome_text": "CLEAN 69 s EXECUTION · 0 INTERVENTIONS",
            "subtitles": [
                {"frac": [0.0, 1.0], "title": "Fast-Path Bimanual Sorting on Dual-Arm PiPER X", "desc": "Zero unnecessary stops on nominal chunks · 30 Hz ROS 2 damped-IK execution"},
            ],
        }),

        # 10. R2 Baseline Semantic Blind-Spot Failure (v6: Bottle & Carton both dropped into Blue!)
        ("single", {
            "id": "real_r2_baseline_slip",
            "source": str(v12 / "90bea7fb11f8432a0105b7504d63bde5.mp4"),
            "trim_start": 1.0,
            "speed": 7.0,
            "badge_text": "Baseline Failure · Semantic Habit Slip",
            "badge_color": "red",
            "rule_strip": "TARGET RULE B: Carton->Red  |  ACTUAL: Carton slipped into Blue!",
            "guard_ms": "",
            "llm_calls": 0,
            "outcome_ok": False,
            "outcome_text": "SEMANTIC FAILURE (BOTH IN BLUE BIN)",
            "freeze": {
                "at_frac": 0.56,
                "dur_s": 1.2,
                "box_norm": [0.48, 0.45, 0.66, 0.78],
                "label": "SMOOTH WRONG-BASKET DROP (Invisible to Latent Visual Monitor)",
                "color": "red",
            },
            "subtitles": [
                {"frac": [0.0, 0.5], "title": "Why Latent Visual Monitors Collapse on Semantic Tasks", "desc": "Motion looks kinematically smooth -> VLA-Corrector fires on only 2/661 segs (0.3%)"},
                {"frac": [0.5, 1.0], "title": "Rule-A Habit Drops Carton into Blue Instead of Red", "desc": "Both Bottle and Carton end up in Blue bin -> requires compiled semantic intent guards"},
            ],
        }),

        # 11 & 12. Zero-Shot Sim-to-Real (video11)
        ("single", {
            "id": "real_s2r_L0",
            "source": str(EXT_CAM / "video11/L0_1.mp4"),
            "trim_start": 2.0,
            "speed": 11.0,
            "badge_text": "Zero-Shot Sim-to-Real (L_sim -> PiPER X)",
            "badge_color": "teal",
            "guard_ms": "0.64 ms",
            "llm_calls": 3,
            "outcome_ok": True,
            "outcome_text": "ZERO-SHOT S2R SUCCESS (85% R1, +35 pp)",
            "subtitles": [
                {"frac": [0.0, 0.5], "title": "Simulation-Compiled Library Deployed Directly on Real Hardware", "desc": "Zero real-robot compilation rounds · Identical observation, FK & safety contract"},
                {"frac": [0.5, 1.0], "title": "Cross-Embodiment Transfer (ARX-X5 Sim -> PiPER X Real)", "desc": "Lifts Task R1 from 50% (Pure pi0.5) to 85% (17/20) with zero real tuning"},
            ],
        }),
        ("single", {
            "id": "real_s2r_L2",
            "source": str(EXT_CAM / "video11/L2_1.mp4"),
            "trim_start": 2.0,
            "speed": 10.0,
            "badge_text": "Zero-Shot Sim-to-Real · Layout L2",
            "badge_color": "teal",
            "guard_ms": "0.64 ms",
            "llm_calls": 3,
            "outcome_ok": True,
            "outcome_text": "ZERO-SHOT S2R SUCCESS (LAYOUT L2)",
            "subtitles": [
                {"frac": [0.0, 1.0], "title": "Geometric Rim Guards Transfer Across Robot Morphologies", "desc": "Shared Grounding DINO 3D + robot-only URDF FK enables zero-shot physical transfer"},
            ],
        }),

        # 13-16. Final 4 Rigid-Body RoboDojo Tasks (L4, n=60/method)
        ("sim", {
            "id": "sim_put_bottles",
            "ep_dir": str(ALGO_EXP / "paper_full_20261206/02_main_9groups_v4/shard_F_v4_pb/F/put_bottles_into_dustbin/seed_2"),
            "title": "RoboDojo Sim · 1. Put Bottles into Dustbin (100% Task SR)",
            "caption": "4× local Tier-2 rim lifts (+2.5 cm, 0 LLM) preserve 100% (15/15) success with zero over-supervision",
            "done_text": "100% (15/15) · 4 LOCAL RIM SKILLS",
            "speed": 2.2,
        }),
        ("sim", {
            "id": "sim_classify_objects",
            "ep_dir": str(ALGO_EXP / "paper_phase2_semantic_20261208/02_main_9groups_F_k3_backup/F/classify_objects/seed_4"),
            "title": "RoboDojo Sim · 2. Classify Objects into 3 Baskets",
            "caption": "Long-horizon cluttered sorting · Local Tier-2 rim & reroute skills run at 0 API cost atop frozen pi0.5",
            "done_text": "SUCCESS · LOCAL TIER-2 SKILLS",
            "speed": 3.0,
        }),
        ("sim", {
            "id": "sim_cover_blocks",
            "ep_dir": str(ALGO_EXP / "v8_4task_63_20261220/03_eval_n60_robodojo.v8_m4/F/cover_blocks/seed_4"),
            "mp4_override": str(SITE_ROOT / "work/sim_replays/cover_blocks_F_s4/sensors.mp4"),
            "title": "RoboDojo Sim · 3. Cover Blocks (Working Memory · L4)",
            "caption": "16× local working-memory skills track block colors from seg 0 · 53% F (8/15) vs 7% A & 0% D (p=0.0078)",
            "done_text": "SUCCESS (53% TASK SR) · 4 CALLS · 16 SKILLS",
            "speed": 2.2,
        }),
        ("sim", {
            "id": "sim_general_pickup",
            "ep_dir": str(ALGO_EXP / "v8_4task_63_20261220/03_eval_n60_robodojo.L4/F/general_pickup/seed_4"),
            "mp4_override": str(SITE_ROOT / "work/sim_replays/general_pickup_F_s4/sensors.mp4"),
            "title": "RoboDojo Sim · 4. General Pickup (Open-Vocab · Listing 1)",
            "caption": "10× local pre-grasp basin & 10 cm lift skills (Listing 1) · 53% F (8/15) vs 20% Pure pi0.5 (5-0, 1 call here)",
            "done_text": "SUCCESS (53% TASK SR) · 1 CALL · 10 SKILLS",
            "speed": 0.9,
        }),

        # 17. Zero-Shot OOD Transfer: Pack Objects into Box (Random) — Mode C ($0) WIN vs Pure pi0.5 FAIL
        ("race", {
            "id": "sim_ood_pack_box",
            "is_sim": True,
            "color_grade": False,
            "left": {
                "source": str(SITE_ROOT / "work/sim_replays/pack_box_C_s0/sensors.mp4"),
                "label": "Zero-Shot Mode C (* · $0)",
                "short": "Zero-Shot C (2/9, +77% Sc)",
                "real_dur": 32.9,
                "llm_calls": 0,
                "success": True,
                "done_text": "OOD SUCCESS · 0 LLM · 3 RIM SKILLS",
            },
            "right": {
                "source": str(SITE_ROOT / "work/sim_replays/pack_box_A_s0/sensors.mp4"),
                "label": "Pure pi0.5 A (0/9 Random Box)",
                "short": "Pure pi0.5 A (0/9, 21.7 Sc)",
                "real_dur": 52.0,
                "llm_calls": 0,
                "success": False,
                "done_text": "FAILED (0/9 OOD · SCORE 21.7)",
                "waiting_text": "PURE pi0.5 CLIPS BOX RIM & MISSES...",
            },
            "center_badge": "OOD PACK BOX · +77% SCORE ($0)",
            "target_s": 13.0,
        }),

        # 18. Paired Compare: Cover Blocks seed 4 (F WIN 4 calls vs Uncertainty D FAIL 7 calls)
        ("race", {
            "id": "sim_compare_cover_F_vs_D",
            "is_sim": True,
            "color_grade": False,
            "left": {
                "source": str(SITE_ROOT / "work/sim_replays/cover_blocks_F_s4/sensors.mp4"),
                "label": "TOCF F (4 calls · 16 skills)",
                "short": "TOCF F (8/15 · 53%)",
                "real_dur": 24.6,
                "llm_calls": 4,
                "success": True,
                "done_text": "SUCCESS · TRACKED FROM SEG 0",
            },
            "right": {
                "source": str(SITE_ROOT / "work/sim_replays/cover_blocks_D_s4/sensors.mp4"),
                "label": "Uncertainty D (0/15 · 7 calls)",
                "short": "Uncertainty D (0/15 · Late)",
                "real_dur": 32.0,
                "llm_calls": 7,
                "success": False,
                "done_text": "FAILED (1ST CALL AT SEG 17.5)",
                "waiting_text": "BOWLS ALREADY COVERED BLOCKS BEFORE 1ST CALL...",
            },
            "center_badge": "COVER BLOCKS s4 · F 8-0 vs D",
            "target_s": 13.0,
        }),

        # 19. Paired Compare: General Pickup seed 4 (F WIN 1 call vs Pure pi0.5 A FAIL)
        ("race", {
            "id": "sim_compare_pickup_F_vs_A",
            "is_sim": True,
            "color_grade": False,
            "left": {
                "source": str(SITE_ROOT / "work/sim_replays/general_pickup_F_s4/sensors.mp4"),
                "label": "TOCF F (Listing 1 · 1 call)",
                "short": "TOCF F (8/15 · 53%)",
                "real_dur": 5.5,
                "llm_calls": 1,
                "success": True,
                "done_text": "SUCCESS · 10 LOCAL SKILLS",
            },
            "right": {
                "source": str(SITE_ROOT / "work/sim_replays/general_pickup_A_s4/sensors.mp4"),
                "label": "Pure pi0.5 A (3/15 · 20%)",
                "short": "Pure pi0.5 A (3/15 · 20%)",
                "real_dur": 8.0,
                "llm_calls": 0,
                "success": False,
                "done_text": "FAILED (MISSED GRASP / LIFT)",
                "waiting_text": "PURE pi0.5 MISSES OPEN-VOCAB TARGET...",
            },
            "center_badge": "GENERAL PICKUP s4 · F 5-0 vs A",
            "target_s": 9.5,
        }),
    ]


def dispatch(kind: str, spec: dict[str, Any]) -> tuple[str, float]:
    if kind == "single":
        return render_single_spotlight(spec)
    if kind == "race":
        return render_side_by_side_race(spec)
    if kind == "quad":
        return render_quad_paired(spec)
    if kind == "sim":
        return render_sim_recompose(spec)
    raise ValueError(f"Unknown kind: {kind}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", type=str, default=None, help="Render only a single video id (comma-separated allowed)")
    parser.add_argument("--group", choices=["all", "base", "reels"], default="all")
    parser.add_argument("--workers", type=int, default=4, help="Parallel CPU render workers (4 workers x 4 threads = 16/96 cores, 0 GPU)")
    parser.add_argument("--no-bgm", action="store_true", help="Skip automatic BGM muxing after rendering")
    args = parser.parse_args()

    OUT_VID.mkdir(parents=True, exist_ok=True)
    OUT_POSTER.mkdir(parents=True, exist_ok=True)

    base_specs = get_base_specs()

    def maybe_mux(vid_id: str) -> float:
        p = OUT_VID / f"{vid_id}.mp4"
        if args.no_bgm:
            return p.stat().st_size / (1024 * 1024)
        mb = mux_bgm_into_mp4(p)
        if vid_id == "overview_full":
            import shutil
            OUT_EXPORT.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, OUT_EXPORT / "ral_supplementary_video.mp4")
        return mb

    if args.only:
        targets = [x.strip() for x in args.only.split(",") if x.strip()]
        spec_map = {s["id"]: (k, s) for k, s in base_specs}
        for tid in targets:
            if tid == "hero_teaser":
                vid_id, _ = render_hero_teaser()
                mb = maybe_mux(vid_id)
                print(f"[OK] {vid_id}.mp4 -> {mb:.2f} MB", flush=True)
            elif tid == "overview_full":
                vid_id, _ = render_overview_full()
                mb = maybe_mux(vid_id)
                print(f"[OK] {vid_id}.mp4 -> {mb:.2f} MB", flush=True)
            elif tid in spec_map:
                vid_id, _ = dispatch(*spec_map[tid])
                mb = maybe_mux(vid_id)
                print(f"[OK] {vid_id}.mp4 -> {mb:.2f} MB", flush=True)
            else:
                raise SystemExit(f"Unknown video id: {tid}")
        return

    if args.group in ("all", "base"):
        print(f"[INFO] Rendering {len(base_specs)} base showcase videos ({args.workers} CPU workers, 0 GPU)...")
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(dispatch, k, s): s["id"] for k, s in base_specs}
            for fut in as_completed(futs):
                vid_id = futs[fut]
                try:
                    _, _ = fut.result()
                    mb = maybe_mux(vid_id)
                    print(f"  [OK] {vid_id}.mp4 ({mb:.2f} MB)", flush=True)
                except Exception as e:
                    print(f"  [ERR] {vid_id}: {e}", flush=True)
                    raise

    if args.group in ("all", "reels"):
        print("[INFO] Rendering hero_teaser.mp4 & overview_full.mp4 (and RA-L <=20 MB export)...", flush=True)
        for fn in (render_hero_teaser, render_overview_full):
            vid_id, _ = fn()
            mb = maybe_mux(vid_id)
            print(f"  [OK] {vid_id}.mp4 ({mb:.2f} MB)", flush=True)

    total_mb = sum(p.stat().st_size for p in OUT_VID.glob("*.mp4")) / (1024 * 1024)
    print(f"[DONE] Total media/videos size: {total_mb:.1f} MB")


if __name__ == "__main__":
    main()
