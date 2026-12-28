#!/usr/bin/env python3
"""
render_narrated_overview.py — Studio-grade narrated English overview video generator
with dedicated cinema subtitle dock, auto-ducked original BGM, and CPU-only H.264
(+faststart) encoding for both the TOCF website and IEEE RA-L supplementary submission.

Outputs:
  - media/videos/overview_full.mp4       (< 18 MB, H.264 yuv420p + AAC 96k +faststart)
  - media/posters/overview_full.jpg
  - exports/ral_supplementary_video.mp4  (exact copy, verified < 20 MB RA-L limit)

Usage:
  python3 tools/render_narrated_overview.py --tts-only   # synthesize & audit voice cues
  python3 tools/render_narrated_overview.py              # full build (TTS + BGM ducking + video)
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
import wave
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import uniform_filter1d

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hud_renderer import (
    PALETTE,
    draw_callout_box,
    draw_pill,
    format_mmss,
    get_font,
    make_title_card,
    paste_pip_card,
)
from make_bgm import SR, compose_bgm, highpass, save_wav
from render_videos import (
    EXT_CAM,
    ENH_DIR,
    FastSequentialReader,
    GZH_ROOT,
    OUT_EXPORT,
    OUT_POSTER,
    OUT_VID,
    SITE_ROOT,
    VideoEncoder,
    bgr_to_rgba,
    color_grade_bgr,
    fit_cover,
)

W, H, FPS = 1280, 720, 30
SUB_H = 90          # Dedicated cinema subtitle dock: y = 630..720
STAGE_H = H - SUB_H # Visual stage height: 630 px
STAGE_W = 1120      # Exact 16:9 inside 630 px height (1120x630), centered x = 80..1200
STAGE_X = (W - STAGE_W) // 2

TTS_BIN = SITE_ROOT / "work/tts_venv/bin/edge-tts"
NARR_DIR = SITE_ROOT / "work/narration"
VOICE_NAME = "en-US-AndrewNeural"
VOICE_RATE = "-5%"  # Calm, natural, unhurried academic keynote pacing (~140 WPM)

# ------------------------------------------------------------------------------
# Narrated Scene & Cue Script (~3 min 15 s total, calm unhurried pacing)
# Separate spoken text (for crisp TTS pronunciation) and subtitle lines (2 lines max)
# ------------------------------------------------------------------------------
SCENES: list[dict[str, Any]] = [
    {
        "id": "s01_title",
        "chapter": "TOCF · OVERVIEW",
        "accent": "blue",
        "lead_in": 0.9,
        "tail_pad": 0.7,
        "visual": {
            "kind": "card",
            "kicker": "TEACH ONCE, COMPILE FOREVER  ·  SYSTEM 2 · 1 · 0",
            "title": "TOCF: Compiling LLM Supervision\ninto Guards and Skills",
            "subtitle": "Fast, Auditable Real-Time Supervision Without Modifying VLA Policy Weights",
            "pills": [("Frozen π0.5 + System 0", "blue"), ("5-Gate Compiler", "violet"), ("Sim & Real Hardware", "emerald")],
            "accent": "blue",
        },
        "cues": [
            {
                "id": "c01",
                "speech": "We present T O C F, Teach Once, Compile Forever: turning repeated V L M supervision of a frozen V L A policy into fast local code.",
                "sub": [
                    "We present TOCF (Teach Once, Compile Forever): turning",
                    "repeated VLM supervision of a frozen VLA into fast local code.",
                ],
                "gap_after": 0.55,
            },
            {
                "id": "c02",
                "speech": "Our goal is simple: keep large-model reasoning and recovery, without slowing down real-time robot control.",
                "sub": [
                    "Our goal is simple: keep large-model reasoning and recovery,",
                    "without slowing down real-time robot control.",
                ],
                "gap_after": 0.0,
            },
        ],
    },
    {
        "id": "s02_motivation",
        "chapter": "01 · MOTIVATION",
        "accent": "red",
        "lead_in": 0.5,
        "tail_pad": 0.8,
        "visual": {
            "kind": "clip",
            "source": str(OUT_VID / "real_r1_race_F_vs_B.mp4"),
            "t0": 0.0,
        },
        "cues": [
            {
                "id": "c03",
                "speech": "Fast policies like pi zero point five act smoothly at high frequency, yet still make recurring physical and semantic mistakes.",
                "sub": [
                    "Fast VLAs like π0.5 act smoothly at high frequency,",
                    "yet still make recurring physical and semantic mistakes.",
                ],
                "gap_after": 0.55,
            },
            {
                "id": "c04",
                "speech": "Reviewing every chunk with a V L M teacher catches these faults, but three quarters of those calls simply confirm what the robot already proposed.",
                "sub": [
                    "Always-on VLM review catches faults, yet three quarters",
                    "of those calls merely confirm what π0.5 already proposed.",
                ],
                "gap_after": 0.55,
            },
            {
                "id": "c05",
                "speech": "That turns a one-minute task into over ten minutes of waiting. T O C F removes this bottleneck.",
                "sub": [
                    "That turns a 1-minute task into over 10 minutes of waiting—",
                    "TOCF eliminates this latency bottleneck.",
                ],
                "gap_after": 0.0,
            },
        ],
    },
    {
        "id": "s03_framework",
        "chapter": "02 · SYSTEM 2 · 1 · 0",
        "accent": "blue",
        "lead_in": 0.55,
        "tail_pad": 0.75,
        "visual": {
            "kind": "figure",
            "path": str(SITE_ROOT / "media/figures/fig1_teaser_overview.webp"),
            "header_left": "02 · ONLINE LOOP: SYSTEM 2 · 1 · 0",
            "header_right": "Frozen π0.5  ·  Sub-2 ms Local Guards  ·  Sparse VLM",
            "zoom_from": 1.00,
            "zoom_to": 1.035,
        },
        "cues": [
            {
                "id": "c06",
                "speech": "T O C F inserts a deterministic System zero layer between frozen pi zero point five as System one, and a V L M teacher as System two.",
                "sub": [
                    "TOCF places a deterministic System 0 layer between",
                    "frozen π0.5 (System 1) and a VLM teacher (System 2).",
                ],
                "gap_after": 0.55,
            },
            {
                "id": "c07",
                "speech": "Online, lightweight Python guards check onboard cameras and kinematics in under two milliseconds, without touching policy weights.",
                "sub": [
                    "Online, lightweight Python guards check cameras and kinematics",
                    "in under 2 ms—without modifying policy weights.",
                ],
                "gap_after": 0.55,
            },
            {
                "id": "c08",
                "speech": "Known mistakes trigger bounded local skills at zero API cost, while the V L M steps in only when uncertainty persists, progress stalls, or a sparse check expires.",
                "sub": [
                    "Known mistakes trigger bounded local skills at zero API cost;",
                    "Tier 3 calls the VLM only on uncertainty, stalls, or sparse checks.",
                ],
                "gap_after": 0.0,
            },
        ],
    },
    {
        "id": "s04_compiler",
        "chapter": "03 · FIVE-GATE COMPILER",
        "accent": "violet",
        "lead_in": 0.55,
        "tail_pad": 0.75,
        "visual": {
            "kind": "figure",
            "path": str(SITE_ROOT / "media/figures/fig3_system_architecture.webp"),
            "header_left": "03 · OFFLINE COMPILATION & FIVE-GATE FILTER",
            "header_right": "Deploy  →  Compile  →  Reuse (Zero Manual Sim Edits)",
            "zoom_from": 1.00,
            "zoom_to": 1.035,
        },
        "cues": [
            {
                "id": "c09",
                "speech": "Instead of writing fragile controllers from scratch, an offline coding agent learns strictly from teacher logs, preserving the V L A's dexterity.",
                "sub": [
                    "Instead of writing fragile controllers from scratch, an offline",
                    "compiler learns from teacher logs while preserving VLA dexterity.",
                ],
                "gap_after": 0.55,
            },
            {
                "id": "c10",
                "speech": "Because even strong teachers sometimes make bad edits, every candidate update must clear five validation gates: provenance, unit tests, replay scope, full validation, and safety.",
                "sub": [
                    "Every candidate update must clear five validation gates:",
                    "provenance, unit tests, replay scope, full validation, and safety.",
                ],
                "gap_after": 0.55,
            },
            {
                "id": "c11",
                "speech": "This prevents bad patches from polluting the library, turning repeated fixes into compact, auditable code reused across future runs.",
                "sub": [
                    "Gating prevents library pollution, turning repeated fixes",
                    "into compact, auditable code reused across future runs.",
                ],
                "gap_after": 0.0,
            },
        ],
    },
    {
        "id": "s05_sim_memory",
        "chapter": "04 · SIMULATION & MEMORY",
        "accent": "blue",
        "lead_in": 0.5,
        "tail_pad": 0.75,
        "visual": {
            "kind": "clip_seq",
            "clips": [
                {"source": str(OUT_VID / "sim_cover_blocks.mp4"), "weight": 0.34},
                {"source": str(OUT_VID / "sim_compare_cover_F_vs_D.mp4"), "weight": 0.36},
                {"source": str(OUT_VID / "sim_general_pickup.mp4"), "weight": 0.30},
            ],
        },
        "cues": [
            {
                "id": "c12",
                "speech": "Across four bimanual Robo-Dojo tasks, T O C F clearly outperforms frozen pi zero point five and five active baselines.",
                "sub": [
                    "Across four bimanual RoboDojo tasks, TOCF clearly outperforms",
                    "frozen π0.5 and five active supervision baselines.",
                ],
                "gap_after": 0.55,
            },
            {
                "id": "c13",
                "speech": "Here is a key advantage over uncertainty triggers. On Cover Blocks, uncertainty methods react only after bowls hide the blocks, when the layout is already lost.",
                "sub": [
                    "Key advantage: uncertainty triggers react after bowls hide",
                    "the blocks, when the initial layout is already lost.",
                ],
                "gap_after": 0.55,
            },
            {
                "id": "c14",
                "speech": "T O C F tracks working memory and open-vocabulary targets from step zero, cutting V L M calls by over eighty five percent and wait time by nearly fifteen times.",
                "sub": [
                    "TOCF tracks memory and targets from step 0—cutting VLM calls",
                    "by over 85% and wait time by nearly 15× vs. always-on review.",
                ],
                "gap_after": 0.0,
            },
        ],
    },
    {
        "id": "s06_transfer",
        "chapter": "05 · ZERO-SHOT TRANSFER",
        "accent": "teal",
        "lead_in": 0.5,
        "tail_pad": 0.75,
        "visual": {
            "kind": "clip_seq",
            "clips": [
                {"source": str(OUT_VID / "sim_ood_pack_box.mp4"), "weight": 0.52},
                {
                    "kind": "clean_real",
                    "source": str(EXT_CAM / "video11/L0_1.mp4"),
                    "trim_start": 2.0,
                    "badge_text": "Zero-Shot Sim-to-Real (L_sim → AgileX PiPER X)",
                    "badge_color": "teal",
                    "guard_ms": "0.64 ms",
                    "llm_calls": 3,
                    "weight": 0.48,
                },
            ],
        },
        "cues": [
            {
                "id": "c15",
                "speech": "Because System zero relies only on cameras, kinematics, and bounded offsets, compiled rim guards generalize zero-shot to unseen box-packing tasks at zero API cost.",
                "sub": [
                    "Because System 0 uses only sensors and kinematics, generic",
                    "rim guards generalize zero-shot to unseen box packing at $0.",
                ],
                "gap_after": 0.55,
            },
            {
                "id": "c16",
                "speech": "The same simulation library even transfers directly across different dual-arm robots onto real AgileX Piper X hardware, with zero real-world compilation.",
                "sub": [
                    "The same simulation library even transfers cross-embodiment",
                    "onto real AgileX PiPER X hardware with zero real compilation.",
                ],
                "gap_after": 0.0,
            },
        ],
    },
    {
        "id": "s07_real_r1",
        "chapter": "06 · REAL ROBOT R1 (BIN-DROP)",
        "accent": "green",
        "lead_in": 0.5,
        "tail_pad": 0.75,
        "visual": {
            "kind": "clip_seq",
            "clips": [
                {"source": str(OUT_VID / "real_r1_race_C_vs_B.mp4"), "weight": 0.40},
                {"source": str(OUT_VID / "real_r1_quad_L3.mp4"), "weight": 0.36},
                {
                    "kind": "clean_real",
                    "source": str(EXT_CAM / "video13/task2_c/T2/L1.mp4"),
                    "trim_start": 0.8,
                    "badge_text": "TOCF-Local Mode C (Real R1 · 0 LLM · L_r3)",
                    "badge_color": "teal",
                    "guard_ms": "0.57 ms",
                    "llm_calls": 0,
                    "pip": {
                        "window_frac": [0.15, 0.95],
                        "left": str(GZH_ROOT / "piper/logs/pipeline/real_bottles_into_bin_review_then_execute_20261224_100541/evidence/permit-abb37eadeb/before/cam_left_wrist.jpg"),
                        "right": str(GZH_ROOT / "piper/logs/pipeline/real_bottles_into_bin_review_then_execute_20261224_100541/evidence/permit-2cd83b70c8/before/cam_right_wrist.jpg"),
                    },
                    "weight": 0.24,
                },
            ],
        },
        "cues": [
            {
                "id": "c17",
                "speech": "On physical Piper X hardware, we ran over two hundred blind trials with zero human help. Running purely locally without any V L M calls, Mode C is up to sixteen times faster than always-on review.",
                "sub": [
                    "Across 200+ blind PiPER X trials with zero human help,",
                    "local zero-LLM Mode C runs up to 16× faster than Teacher B.",
                ],
                "gap_after": 0.55,
            },
            {
                "id": "c18",
                "speech": "On this layout, pure pi zero point five, latent visual monitoring, and periodic review all fail. T O C F catches the near-rim hover in under a millisecond and nudges the bottle in.",
                "sub": [
                    "Here A, G, and E all drop the bottle; TOCF detects the near-rim",
                    "hover in under 1 ms and nudges it cleanly into the bin.",
                ],
                "gap_after": 0.55,
            },
            {
                "id": "c19",
                "speech": "Local Mode C reaches ninety percent success at zero API cost, and adding sparse Tier three reaches one hundred percent.",
                "sub": [
                    "Zero-LLM Mode C reaches 90% on bin-drop at $0 API cost;",
                    "enabling sparse Tier 3 raises success to 100%.",
                ],
                "gap_after": 0.0,
            },
        ],
    },
    {
        "id": "s08_real_r2",
        "chapter": "07 · REAL ROBOT R2 (3-RULE SORT)",
        "accent": "amber",
        "lead_in": 0.5,
        "tail_pad": 0.75,
        "visual": {
            "kind": "clip_seq",
            "clips": [
                {
                    "kind": "clean_real",
                    "source": str(EXT_CAM / "video12/f61833a855e5c2b5b837b5b3b127771d.mp4"),
                    "trim_start": 1.0,
                    "badge_text": "TOCF 3-Tier F (Real R2 · Rule B · L_c3)",
                    "badge_color": "blue",
                    "rule_strip": "RULE B: Carton→Red  |  Bottle→Blue  |  Block→Yellow",
                    "guard_ms": "0.94 ms",
                    "llm_calls": 4,
                    "freeze": {
                        "at_frac": 0.48,
                        "dur_s": 1.1,
                        "box_norm": [0.45, 0.44, 0.62, 0.72],
                        "label": "SEMANTIC GUARD: Rule-A Slip → Reroute Carton to RED Bin",
                        "color": "amber",
                    },
                    "pip": {
                        "window_frac": [0.20, 0.90],
                        "left": str(ENH_DIR / "wrist_r2_p30_R.jpg"),
                        "right": str(ENH_DIR / "wrist_r2_p33_R.jpg"),
                    },
                    "weight": 0.50,
                },
                {
                    "kind": "clean_real",
                    "source": str(EXT_CAM / "video13/task1_c/ruleC/L1.mp4"),
                    "trim_start": 0.8,
                    "badge_text": "TOCF-Local Mode C (Real R2 · Rule C · 0 LLM)",
                    "badge_color": "teal",
                    "rule_strip": "RULE C (0 LLM): Carton→Blue  |  Bottle→Yellow  |  Block→Red",
                    "guard_ms": "0.92 ms",
                    "llm_calls": 0,
                    "freeze": {
                        "at_frac": 0.78,
                        "dur_s": 1.1,
                        "box_norm": [0.34, 0.42, 0.50, 0.72],
                        "label": "0-LLM SEMANTIC GUARD → Local Reroute (0 API Calls)",
                        "color": "emerald",
                    },
                    "pip": {
                        "window_frac": [0.22, 0.92],
                        "left": str(GZH_ROOT / "piper/logs/pipeline/real_classify_objects_review_then_execute_20261223_235844/evidence/permit-d79ed1bada/before/cam_right_wrist.jpg"),
                        "right": str(GZH_ROOT / "piper/logs/pipeline/real_classify_objects_review_then_execute_20261223_235844/evidence/permit-4cb11f0577/before/cam_right_wrist.jpg"),
                    },
                    "weight": 0.50,
                },
            ],
        },
        "cues": [
            {
                "id": "c20",
                "speech": "Three-rule sorting reveals a blind spot that latent visual monitors miss. When the policy slips back to an old habit, its motion still looks smooth in feature space, so neural monitors stay silent.",
                "sub": [
                    "On three-rule sorting, slipping back to an old habit looks",
                    "smooth in feature space—so latent visual monitors stay silent.",
                ],
                "gap_after": 0.55,
            },
            {
                "id": "c21",
                "speech": "T O C F checks the active rule and target basket in under a millisecond and reroutes locally. Local Mode C doubles the baselines, while three-tier F reaches eighty percent and pays back exploration in two to three episodes.",
                "sub": [
                    "TOCF checks task rules in <1 ms and reroutes locally: Mode C",
                    "doubles baselines (67%), F reaches 80%, payback in 2–3 runs.",
                ],
                "gap_after": 0.0,
            },
        ],
    },
    {
        "id": "s09_closing",
        "chapter": "TOCF · SUMMARY",
        "accent": "emerald",
        "lead_in": 0.6,
        "tail_pad": 2.0,
        "visual": {
            "kind": "card",
            "kicker": "TOCF  ·  TEACH ONCE, COMPILE FOREVER",
            "title": "Fast, Auditable System 2 · 1 · 0 Control",
            "subtitle": "Frozen VLA Weights  ·  Five-Gate Compiled Python Code  ·  Plug-and-Play Future Models",
            "pills": [("0-LLM C: 90% / 67%", "teal"), ("3-Tier F: 100% / 80%", "emerald"), ("Up to 16× Faster", "amber")],
            "accent": "emerald",
        },
        "cues": [
            {
                "id": "c22",
                "speech": "Because T O C F never alters policy weights, stronger future V L A policies and V L M teachers plug straight in. Teach once, compile forever: fast, auditable supervision ready for real hardware.",
                "sub": [
                    "Because TOCF leaves policy weights untouched, stronger future",
                    "VLAs and VLMs plug straight in—Teach Once, Compile Forever.",
                ],
                "gap_after": 0.0,
            },
        ],
    },
]


def _clean_direct_env() -> dict[str, str]:
    env = dict(os.environ)
    for k in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "all_proxy"):
        env.pop(k, None)
    return env


def probe_audio_dur(path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ]).decode().strip()
    return float(out)


def load_wav_mono(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        ch = wf.getnchannels()
        sr = wf.getframerate()
        assert sr == SR, f"Unexpected sample rate {sr} != {SR}"
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
        if ch > 1:
            raw = raw.reshape(-1, ch).mean(axis=1)
        return raw


def synthesize_all_cues(force: bool = False) -> dict[str, tuple[np.ndarray, float]]:
    """Synthesize every spoken cue with edge-tts, trim dead air, convert to 44.1 kHz WAV."""
    NARR_DIR.mkdir(parents=True, exist_ok=True)
    env = _clean_direct_env()
    cues_audio: dict[str, tuple[np.ndarray, float]] = {}

    all_cues = [c for sc in SCENES for c in sc["cues"]]
    print(f"[TTS] Preparing {len(all_cues)} narration cues ({VOICE_NAME}, rate={VOICE_RATE})...", flush=True)
    for idx, c in enumerate(all_cues, 1):
        cid = c["id"]
        mp3_p = NARR_DIR / f"{cid}.mp3"
        wav_p = NARR_DIR / f"{cid}.wav"
        txt_p = NARR_DIR / f"{cid}.txt"

        cached_ok = (
            not force
            and wav_p.exists()
            and wav_p.stat().st_size > 2000
            and txt_p.exists()
            and txt_p.read_text(encoding="utf-8").strip() == c["speech"].strip()
        )
        if not cached_ok:
            for attempt in range(1, 5):
                try:
                    subprocess.run(
                        [
                            str(TTS_BIN),
                            "--voice", VOICE_NAME,
                            f"--rate={VOICE_RATE}",
                            "--text", c["speech"],
                            "--write-media", str(mp3_p),
                        ],
                        env=env,
                        check=True,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.PIPE,
                    )
                    if mp3_p.exists() and mp3_p.stat().st_size > 1000:
                        break
                except subprocess.CalledProcessError as e:
                    if attempt == 4:
                        raise RuntimeError(f"TTS failed on {cid}: {e.stderr.decode(errors='ignore')}")
                    time.sleep(1.5 * attempt)

            # Decode to 44.1 kHz mono WAV, clean low rumble & trim leading/trailing silence
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(mp3_p),
                    "-af", (
                        "highpass=f=85,"
                        "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB,"
                        "areverse,silenceremove=start_periods=1:start_silence=0.08:start_threshold=-45dB,areverse"
                    ),
                    "-ac", "1", "-ar", str(SR),
                    str(wav_p),
                ],
                check=True,
            )
            txt_p.write_text(c["speech"].strip() + "\n", encoding="utf-8")

        arr = load_wav_mono(wav_p)
        # Gentle micro-fade on edges (12 ms) so zero clicks ever occur
        ef = min(len(arr) // 4, int(0.012 * SR))
        if ef > 1:
            arr[:ef] *= np.linspace(0.0, 1.0, ef)
            arr[-ef:] *= np.linspace(1.0, 0.0, ef)
        dur = len(arr) / SR
        cues_audio[cid] = (arr, dur)
        print(f"  [{idx:02d}/{len(all_cues)}] {cid}: {dur:5.2f}s | {c['sub'][0][:54]}", flush=True)

    return cues_audio


def build_master_timeline(cues_audio: dict[str, tuple[np.ndarray, float]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], float]:
    """Compute exact start/end timestamps for every scene and every spoken subtitle cue."""
    timeline_scenes: list[dict[str, Any]] = []
    timeline_cues: list[dict[str, Any]] = []
    t_cur = 0.0

    for sc in SCENES:
        sc_start = t_cur
        t_cur += float(sc.get("lead_in", 0.6))
        for c in sc["cues"]:
            arr, dur = cues_audio[c["id"]]
            c_start = t_cur
            c_end = c_start + dur
            timeline_cues.append({
                "id": c["id"],
                "scene_id": sc["id"],
                "t0": c_start,
                "t1": c_end,
                "sub": c["sub"],
                "audio": arr,
            })
            t_cur = c_end + float(c.get("gap_after", 0.65))
        t_cur += float(sc.get("tail_pad", 0.9))
        sc_end = t_cur
        timeline_scenes.append({
            **sc,
            "t0": sc_start,
            "t1": sc_end,
            "dur": sc_end - sc_start,
        })

    return timeline_scenes, timeline_cues, t_cur


def mix_voice_and_ducked_bgm(timeline_cues: list[dict[str, Any]], total_dur: float) -> Path:
    """Mix studio-clean voice track over smoothly auto-ducked original BGM."""
    n_total = int(np.ceil(total_dur * SR))
    voice_mono = np.zeros(n_total, dtype=np.float64)

    for c in timeline_cues:
        i0 = int(round(c["t0"] * SR))
        arr = c["audio"]
        # Normalize each cue smoothly to consistent speech RMS
        rms = float(np.sqrt(np.mean(arr ** 2)) + 1e-9)
        norm = arr * (0.145 / rms)
        norm = np.tanh(norm * 1.05) / np.tanh(1.05)
        i1 = min(n_total, i0 + len(norm))
        voice_mono[i0:i1] += norm[: i1 - i0]

    # Subtle voice presence polish
    voice_mono = highpass(voice_mono, 85.0, order=2)

    # Compose original overview BGM for exact total duration
    print(f"[BGM] Composing {total_dur:.1f}s original overview soundtrack with smooth voice ducking...", flush=True)
    bgm_stereo = compose_bgm(total_dur, style="overview", seed=2026)
    if len(bgm_stereo) < n_total:
        bgm_stereo = np.pad(bgm_stereo, ((0, n_total - len(bgm_stereo)), (0, 0)))
    else:
        bgm_stereo = bgm_stereo[:n_total]

    # Compute smooth voice-activity ducking envelope (binary speech gate + 0.55s lookahead/release smoothing)
    speech_mask = np.zeros(n_total, dtype=np.float64)
    pad_pre = int(0.28 * SR)
    pad_post = int(0.35 * SR)
    for c in timeline_cues:
        a = max(0, int(round(c["t0"] * SR)) - pad_pre)
        b = min(n_total, int(round(c["t1"] * SR)) + pad_post)
        speech_mask[a:b] = 1.0
    # Smooth cosine-like envelope with two boxcar passes (~0.55 s attack/release)
    win = int(0.45 * SR)
    smooth_env = uniform_filter1d(uniform_filter1d(speech_mask, size=win), size=win)
    smooth_env = np.clip(smooth_env, 0.0, 1.0)

    # BGM gain: 0.40 when music breathes solo (intro/outro/transitions), 0.145 softly underneath speech!
    bgm_gain = 0.40 * (1.0 - smooth_env) + 0.145 * smooth_env
    bgm_ducked = bgm_stereo * bgm_gain[:, None]

    # Sum voice (centered stereo, 0.92 gain) + ducked BGM
    mix = bgm_ducked + np.column_stack([voice_mono, voice_mono]) * 0.92
    # Safety headroom before ffmpeg loudnorm
    peak = float(np.max(np.abs(mix))) + 1e-9
    if peak > 0.85:
        mix *= 0.85 / peak

    raw_wav = NARR_DIR / "overview_master_raw.wav"
    save_wav(mix, raw_wav)
    return raw_wav


def render_clean_real_frames(cfg: dict[str, Any], target_dur: float) -> list[np.ndarray]:
    """Render clean HUD-only real-robot footage (NO redundant bottom text!) fitted to STAGE_W x STAGE_H."""
    reader = FastSequentialReader(Path(cfg["source"]))
    t_start = float(cfg.get("trim_start", 0.8))
    t_end = min(float(cfg.get("trim_end", max(t_start + 5.0, reader.duration - 0.8))), reader.duration - 0.1)
    real_span = max(1.0, t_end - t_start)

    freeze_cfg = cfg.get("freeze")
    freeze_dur = float(freeze_cfg.get("dur_s", 1.0)) if freeze_cfg else 0.0
    n_total = max(15, int(round(target_dur * FPS)))
    n_freeze = min(n_total // 4, int(round(freeze_dur * FPS))) if freeze_cfg else 0
    n_motion = max(1, n_total - n_freeze)
    eff_speed = real_span / max(0.5, n_motion / FPS)

    badge_text = cfg["badge_text"]
    badge_color = PALETTE.get(cfg.get("badge_color", "teal"), PALETTE["teal"])
    rule_strip = cfg.get("rule_strip", "")
    guard_ms = cfg.get("guard_ms", "")
    llm_total = int(cfg.get("llm_calls", 0))
    pip_cfg = cfg.get("pip")

    frames: list[np.ndarray] = []
    freeze_done = False

    def compose(raw_bgr: np.ndarray, prog: float, elapsed_real: float, is_freeze: bool) -> np.ndarray:
        fr = fit_cover(color_grade_bgr(raw_bgr), W, H)
        canvas = bgr_to_rgba(fr)
        draw = ImageDraw.Draw(canvas)

        draw_pill(draw, 24, 20, badge_text, font_size=18, dot_color=badge_color, border_color=badge_color)
        if rule_strip:
            draw_pill(
                draw, 24, 64, rule_strip,
                font_style="mono", font_size=14,
                bg=(15, 23, 42, 220), fg=PALETTE["white"],
                pad_x=12, pad_y=6, radius=9,
            )

        rx = W - 24
        b1 = draw_pill(draw, rx, 20, f"{eff_speed:.1f}×", font_style="mono", font_size=16, bg=(30, 41, 59, 230), align_right=True)
        b2 = draw_pill(draw, b1[0] - 8, 20, f"REAL {format_mmss(elapsed_real)}", font_style="mono", font_size=16, align_right=True)
        cur_llm = min(llm_total, int(round(prog * llm_total)))
        llm_col = PALETTE["green"] if cur_llm == 0 else PALETTE["amber"]
        b3 = draw_pill(draw, b2[0] - 8, 20, f"LLM: {cur_llm}", font_style="mono", font_size=16, dot_color=llm_col, align_right=True)
        if guard_ms:
            draw_pill(draw, b3[0] - 8, 20, f"GUARD {guard_ms}", font_style="mono", font_size=15, dot_color=PALETTE["amber"], align_right=True)

        if pip_cfg:
            pw0, pw1 = pip_cfg.get("window_frac", [0.15, 0.95])
            if pw0 <= prog <= pw1 or is_freeze:
                px = W - 252
                if pip_cfg.get("left"):
                    paste_pip_card(canvas, pip_cfg["left"], px, 84, 228, 134, "WRIST VIEW 1", PALETTE["blue"])
                if pip_cfg.get("right"):
                    paste_pip_card(canvas, pip_cfg["right"], px, 230, 228, 134, "WRIST VIEW 2", PALETTE["emerald"])

        if is_freeze and freeze_cfg:
            draw_callout_box(canvas, freeze_cfg["box_norm"], freeze_cfg["label"], freeze_cfg.get("color", "amber"))

        rgb = np.asarray(canvas.convert("RGB"))
        return cv2.resize(rgb, (STAGE_W, STAGE_H), interpolation=cv2.INTER_AREA)

    for fi in range(n_motion):
        prog = fi / max(1, n_motion - 1)
        real_t = t_start + prog * real_span
        raw = reader.get_at_sec(real_t)
        if freeze_cfg and not freeze_done and prog >= float(freeze_cfg.get("at_frac", 0.5)):
            freeze_done = True
            ffr = compose(raw, prog, real_t - t_start, is_freeze=True)
            for _ in range(n_freeze):
                frames.append(ffr)
        frames.append(compose(raw, prog, real_t - t_start, is_freeze=False))

    reader.close()
    # Pad/trim to exact n_total
    while len(frames) < n_total:
        frames.append(frames[-1])
    return frames[:n_total]


def render_clip_fitted(mp4_path: Path, target_dur: float, t0: float = 0.0) -> list[np.ndarray]:
    """Read an existing 1280x720 showcase clip stretched/paced cleanly across target_dur into STAGE_W x STAGE_H."""
    r = FastSequentialReader(mp4_path)
    n = max(1, int(round(target_dur * FPS)))
    usable = max(0.5, r.duration - t0 - 0.12)
    frames: list[np.ndarray] = []
    for i in range(n):
        prog = i / max(1, n - 1)
        # Hold the final stamp gently during the last 7% of the clip
        eff_prog = min(1.0, prog / 0.94)
        t = min(t0 + eff_prog * usable, max(0.0, r.duration - 0.08))
        bgr = r.get_at_sec(t)
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        frames.append(cv2.resize(rgb, (STAGE_W, STAGE_H), interpolation=cv2.INTER_AREA))
    r.close()
    return frames


def render_figure_stage(vis: dict[str, Any], target_dur: float) -> list[np.ndarray]:
    """Render a crisp publication figure on a clean bright editorial stage (1280x630) with gentle Ken-Burns zoom."""
    fig_im = Image.open(vis["path"]).convert("RGB")
    base = Image.new("RGBA", (W, STAGE_H), (248, 250, 252, 255))
    top_bar = 62
    pad_x, pad_b = 34, 16
    scale = min((W - pad_x * 2) / fig_im.width, (STAGE_H - top_bar - pad_b) / fig_im.height)
    nw, nh = int(fig_im.width * scale), int(fig_im.height * scale)
    fig_resized = fig_im.resize((nw, nh), Image.LANCZOS).convert("RGBA")

    # Pre-build header bar overlay
    hdr = Image.new("RGBA", (W, top_bar), (11, 17, 32, 255))
    hd = ImageDraw.Draw(hdr)
    draw_pill(hd, 24, 13, vis["header_left"], font_size=16, dot_color=PALETTE["blue"], border_color=PALETTE["blue"])
    draw_pill(hd, W - 24, 13, vis["header_right"], font_style="mono", font_size=13, align_right=True)

    # Render gentle smooth zoom on the figure area
    n = max(1, int(round(target_dur * FPS)))
    z0 = float(vis.get("zoom_from", 1.00))
    z1 = float(vis.get("zoom_to", 1.03))

    # Build clean full-resolution figure panel at 1.05x to avoid upscaling blur
    panel_h = STAGE_H - top_bar
    base_panel = Image.new("RGB", (W, panel_h), (248, 250, 252))
    base_panel.paste(fig_resized.convert("RGB"), ((W - nw) // 2, (panel_h - nh) // 2))
    panel_arr = np.asarray(base_panel)
    hdr_arr = np.asarray(hdr.convert("RGB"))

    frames: list[np.ndarray] = []
    for i in range(n):
        prog = i / max(1, n - 1)
        z = z0 + (z1 - z0) * (0.5 - 0.5 * np.cos(np.pi * prog))
        cw = int(round(W / z))
        ch = int(round(panel_h / z))
        x0 = (W - cw) // 2
        y0 = (panel_h - ch) // 2
        cropped = panel_arr[y0 : y0 + ch, x0 : x0 + cw]
        zoomed = cv2.resize(cropped, (W, panel_h), interpolation=cv2.INTER_LINEAR)
        frame = np.vstack([hdr_arr, zoomed])
        frames.append(frame)
    return frames


def render_scene_stage(sc: dict[str, Any]) -> list[np.ndarray]:
    """Build exact-duration stage frames for one scene (either 1280x630 or 1120x630 centered)."""
    vis = sc["visual"]
    dur = float(sc["dur"])
    n_total = max(1, int(round(dur * FPS)))
    kind = vis["kind"]

    if kind == "card":
        card_rgb = make_title_card(
            W, STAGE_H,
            kicker=vis["kicker"],
            title=vis["title"],
            subtitle=vis.get("subtitle", ""),
            pills=vis.get("pills"),
            accent_name=vis.get("accent", "blue"),
        )
        return [card_rgb] * n_total

    if kind == "figure":
        return render_figure_stage(vis, dur)

    if kind == "clip":
        inner = render_clip_fitted(Path(vis["source"]), dur, t0=float(vis.get("t0", 0.0)))
        return [frame_stage_1120(fr) for fr in inner]

    if kind == "clip_seq":
        sub_seqs: list[list[np.ndarray]] = []
        clips = vis["clips"]
        xf = 8
        # Allocate exact frames across sub-clips so total equals n_total after internal crossfades
        n_xf_total = xf * max(0, len(clips) - 1)
        alloc_total = n_total + n_xf_total
        used = 0
        for ci, cl in enumerate(clips):
            if ci == len(clips) - 1:
                nf = max(15, alloc_total - used)
            else:
                nf = max(15, int(round(alloc_total * float(cl["weight"]))))
                used += nf
            sub_dur = nf / FPS
            if cl.get("kind") == "clean_real":
                inner = render_clean_real_frames(cl, sub_dur)
            else:
                inner = render_clip_fitted(Path(cl["source"]), sub_dur, t0=float(cl.get("t0", 0.0)))
            sub_seqs.append([frame_stage_1120(fr) for fr in inner])

        # Crossfade sub-clips cleanly
        merged = list(sub_seqs[0])
        for nxt in sub_seqs[1:]:
            nb = min(xf, len(merged), len(nxt))
            tail = merged[-nb:]
            head = nxt[:nb]
            blended = [
                cv2.addWeighted(tail[b], 1.0 - (b + 1) / (nb + 1), head[b], (b + 1) / (nb + 1), 0.0)
                for b in range(nb)
            ]
            merged = merged[:-nb] + blended + nxt[nb:]
        while len(merged) < n_total:
            merged.append(merged[-1])
        return merged[:n_total]

    raise ValueError(f"Unknown visual kind: {kind}")


def frame_stage_1120(inner_rgb: np.ndarray) -> np.ndarray:
    """Place a 1120x630 RGB clip cleanly on a 1280x630 dark-slate stage with subtle 1px frame border."""
    out = np.full((STAGE_H, W, 3), (9, 14, 26), dtype=np.uint8)
    out[:, STAGE_X : STAGE_X + STAGE_W] = inner_rgb
    # Crisp 1px vertical edge lines framing the cinema stage
    out[:, STAGE_X - 1] = (45, 58, 82)
    out[:, STAGE_X + STAGE_W] = (45, 58, 82)
    return out


def composite_cinema_frame(
    stage_rgb: np.ndarray,
    sub_lines: list[str] | None,
    chapter_label: str,
    accent_name: str,
    progress: float,
) -> np.ndarray:
    """Attach the dedicated 90 px bottom cinema subtitle dock (y=630..720) with zero visual overlap."""
    full = np.full((H, W, 3), (7, 11, 20), dtype=np.uint8)
    full[:STAGE_H, :] = stage_rgb
    # Subtle separator hairline
    full[STAGE_H, :] = (40, 52, 74)

    img = Image.fromarray(full)
    draw = ImageDraw.Draw(img)
    accent = PALETTE.get(accent_name, PALETTE["blue"])[:3]

    # Left subtle chapter indicator inside dock (compact, never collides with centered subtitles)
    if chapter_label:
        f_ch = get_font("mono", 12)
        draw.ellipse([16, STAGE_H + 12, 24, STAGE_H + 20], fill=accent)
        draw.text((30, STAGE_H + 9), chapter_label, font=f_ch, fill=(148, 163, 184))

    # Centered crisp 1-2 line English narration subtitles
    if sub_lines:
        font_sz = 22
        f_sub = get_font("bold", font_sz)
        while font_sz > 17 and any(draw.textbbox((0, 0), ln, font=f_sub)[2] > (W - 140) for ln in sub_lines):
            font_sz -= 1
            f_sub = get_font("bold", font_sz)

        line_h = int(font_sz * 1.32)
        total_th = line_h * len(sub_lines)
        # Position neatly centered vertically in y = STAGE_H+14 .. H-10
        y0 = STAGE_H + 14 + max(0, (SUB_H - 22 - total_th) // 2)
        for idx, ln in enumerate(sub_lines):
            bb = draw.textbbox((0, 0), ln, font=f_sub)
            tw = bb[2] - bb[0]
            tx = (W - tw) // 2
            ty = y0 + idx * line_h
            # Crisp 1px shadow for extra readability
            draw.text((tx + 1, ty + 1), ln, font=f_sub, fill=(0, 0, 0))
            draw.text((tx, ty), ln, font=f_sub, fill=(248, 250, 252))

    # Bottom 4px progress bar
    bar_y = H - 4
    draw.rectangle([0, bar_y, W, H], fill=(24, 34, 52))
    draw.rectangle([0, bar_y, int(W * max(0.0, min(1.0, progress))), H], fill=accent)

    return np.asarray(img)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tts-only", action="store_true", help="Only synthesize & report TTS cues and timeline")
    parser.add_argument("--force-tts", action="store_true", help="Re-synthesize all TTS cues even if cached")
    args = parser.parse_args()

    cues_audio = synthesize_all_cues(force=args.force_tts)
    timeline_scenes, timeline_cues, total_dur = build_master_timeline(cues_audio)

    print(f"\n[TIMELINE] {len(timeline_scenes)} scenes, {len(timeline_cues)} cues, total duration = {total_dur:.2f}s ({format_mmss(total_dur)})")
    for sc in timeline_scenes:
        print(f"  {sc['id']:16s}  {sc['t0']:6.2f}s -> {sc['t1']:6.2f}s  ({sc['dur']:5.2f}s)  [{sc['chapter']}]")

    if args.tts_only:
        return

    # 1. Master mixed audio (voice + smoothly ducked original BGM)
    master_wav = mix_voice_and_ducked_bgm(timeline_cues, total_dur)

    # 2. Render all scene stages
    print("\n[VIDEO] Rendering visual stages (CPU-only, 0 GPU)...", flush=True)
    scene_stages: list[tuple[dict[str, Any], list[np.ndarray]]] = []
    for sc in timeline_scenes:
        print(f"  -> {sc['id']} ({sc['dur']:.1f}s)...", flush=True)
        frames = render_scene_stage(sc)
        scene_stages.append((sc, frames))

    # 3. Stitch scenes with crisp 10-frame crossfades and burn exact time-synced cinema subtitles
    video_only = NARR_DIR / "overview_video_only.mp4"
    enc = VideoEncoder(video_only, width=W, height=H, fps=FPS, crf=24, maxrate="680k", threads=8)

    # Flatten stage frames with crossfades while tracking exact time & chapter
    xf = 10
    all_stage: list[tuple[np.ndarray, str, str]] = []
    for si, (sc, frames) in enumerate(scene_stages):
        ch = sc["chapter"]
        acc = sc.get("accent", "blue")
        if si == 0:
            for fr in frames:
                all_stage.append((fr, ch, acc))
        else:
            nb = min(xf, len(all_stage), len(frames))
            for b in range(nb):
                alpha = (b + 1) / (nb + 1)
                prev_fr, _, _ = all_stage[-nb + b]
                blended = cv2.addWeighted(prev_fr, 1.0 - alpha, frames[b], alpha, 0.0)
                all_stage[-nb + b] = (blended, ch if alpha >= 0.5 else all_stage[-nb + b][1], acc if alpha >= 0.5 else all_stage[-nb + b][2])
            for fr in frames[nb:]:
                all_stage.append((fr, ch, acc))

    # Align frame count cleanly to master audio duration
    target_frames = int(round(total_dur * FPS))
    while len(all_stage) < target_frames:
        all_stage.append(all_stage[-1])
    all_stage = all_stage[:target_frames]

    print(f"[ENCODE] Writing {len(all_stage)} composited frames ({len(all_stage)/FPS:.1f}s) with synced subtitles...", flush=True)
    poster_idx = int(1.5 * FPS)
    for fi, (st_fr, ch, acc) in enumerate(all_stage):
        t_sec = fi / FPS
        prog = fi / max(1, len(all_stage) - 1)
        active_sub = None
        for c in timeline_cues:
            # Show subtitle slightly early (0.06s) and hold briefly (0.18s) for smooth reading
            if (c["t0"] - 0.06) <= t_sec <= (c["t1"] + 0.18):
                active_sub = c["sub"]
                break
        comp = composite_cinema_frame(st_fr, active_sub, ch, acc, prog)
        enc.write_rgb(comp, is_poster=(fi == poster_idx))

    v_mb = enc.close(OUT_POSTER / "overview_full.jpg")
    print(f"[OK] Video stream encoded: {v_mb:.2f} MB", flush=True)

    # 4. Final mux + studio loudness mastering (-16.5 LUFS, -1.5 dBTP, AAC 96k, +faststart)
    final_mp4 = OUT_VID / "overview_full.mp4"
    subprocess.run(
        [
            "nice", "-n", "10",
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(video_only),
            "-i", str(master_wav),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "96k", "-ac", "2", "-ar", str(SR),
            "-af", "loudnorm=I=-16.5:TP=-1.5:LRA=8,alimiter=limit=0.84:attack=5:release=60",
            "-shortest",
            "-movflags", "+faststart",
            str(final_mp4),
        ],
        check=True,
    )

    OUT_EXPORT.mkdir(parents=True, exist_ok=True)
    ral_dst = OUT_EXPORT / "ral_supplementary_video.mp4"
    shutil.copy2(final_mp4, ral_dst)
    final_mb = final_mp4.stat().st_size / (1024 * 1024)
    print(f"[DONE] {final_mp4} -> {final_mb:.2f} MB (copied to {ral_dst})", flush=True)
    if final_mb >= 20.0:
        raise RuntimeError(f"Exceeded 20 MB RA-L limit: {final_mb:.2f} MB")


if __name__ == "__main__":
    main()
