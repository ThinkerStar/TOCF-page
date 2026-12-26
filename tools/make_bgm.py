#!/usr/bin/env python3
"""
make_bgm.py — Original, copyright-free studio-mastered ambient-electronic BGM synthesizer
and AAC (+faststart) muxer for TOCF robotics showcase videos.

Generates warm, musical instrumental tracks (Rhodes electric piano, lush filtered stereo pad,
delicate felt-pluck arpeggio with stereo dotted-eighth delay, warm sub-bass, soft brushed
percussion, and convolution stereo hall reverb) matched to each video's exact duration,
then masters and muxes into H.264 MP4s with zero video re-encoding (-c:v copy).

Usage:
  python3 tools/make_bgm.py --preview                 # render audition MP3s in work/bgm/
  python3 tools/make_bgm.py --mux-video media/videos/hero_teaser.mp4 --style pulse
  python3 tools/make_bgm.py --mux-all                 # mux matched BGM into all 24 videos + RA-L export
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SITE_ROOT = Path(__file__).resolve().parent.parent
OUT_VID = SITE_ROOT / "media/videos"
OUT_EXPORT = SITE_ROOT / "exports"
BGM_WORK = SITE_ROOT / "work/bgm"

SR = 44100

# MIDI note to frequency
def m2f(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def lowpass(x: np.ndarray, cutoff_hz: float, order: int = 4) -> np.ndarray:
    nyq = SR * 0.5
    wn = min(0.98, max(0.001, cutoff_hz / nyq))
    sos = butter(order, wn, btype="low", output="sos")
    return sosfilt(sos, x, axis=0)


def highpass(x: np.ndarray, cutoff_hz: float, order: int = 3) -> np.ndarray:
    nyq = SR * 0.5
    wn = min(0.98, max(0.001, cutoff_hz / nyq))
    sos = butter(order, wn, btype="high", output="sos")
    return sosfilt(sos, x, axis=0)


def bandpass(x: np.ndarray, lo_hz: float, hi_hz: float, order: int = 3) -> np.ndarray:
    nyq = SR * 0.5
    lo = min(0.95, max(0.001, lo_hz / nyq))
    hi = min(0.98, max(lo + 0.005, hi_hz / nyq))
    sos = butter(order, [lo, hi], btype="band", output="sos")
    return sosfilt(sos, x, axis=0)


def pink_noise(n: int, rng: np.random.Generator) -> np.ndarray:
    """Fast 1/f-like warm noise via FFT spectral shaping."""
    w = rng.standard_normal(n)
    spec = np.fft.rfft(w)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    scale = 1.0 / np.maximum(freqs, 20.0) ** 0.5
    scale[0] = 0.0
    out = np.fft.irfft(spec * scale, n=n)
    m = np.max(np.abs(out)) + 1e-9
    return out / m


def add_stereo(buf: np.ndarray, sig: np.ndarray, start_idx: int, pan: float = 0.0, gain: float = 1.0) -> None:
    """Mix mono or stereo signal into stereo buffer buf (N, 2) with equal-power pan [-1..+1]."""
    if start_idx >= len(buf) or len(sig) == 0:
        return
    end_idx = min(len(buf), start_idx + len(sig))
    seg = sig[: end_idx - start_idx]
    if seg.ndim == 1:
        angle = (np.clip(pan, -1.0, 1.0) + 1.0) * 0.25 * np.pi
        buf[start_idx:end_idx, 0] += seg * (np.cos(angle) * gain)
        buf[start_idx:end_idx, 1] += seg * (np.sin(angle) * gain)
    else:
        buf[start_idx:end_idx] += seg * gain


def synth_rhodes_note(midi: float, dur_s: float, velocity: float = 0.85) -> np.ndarray:
    """Warm Fender Rhodes-style electric piano note with gentle stereo tremolo."""
    n = int((dur_s + 0.35) * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f = m2f(midi)

    # Smooth cosine attack (10 ms) + natural acoustic decay + smooth release
    att_n = max(1, int(0.010 * SR))
    env = np.ones(n, dtype=np.float64)
    env[:att_n] = 0.5 * (1.0 - np.cos(np.pi * np.arange(att_n) / att_n))
    rel_start = int(dur_s * SR)
    if rel_start < n:
        rel_n = n - rel_start
        env[rel_start:] *= 0.5 * (1.0 + np.cos(np.pi * np.arange(rel_n) / rel_n))

    body = (
        1.00 * np.sin(2.0 * np.pi * f * t) * np.exp(-t / 2.2)
        + 0.20 * np.sin(2.0 * np.pi * 2.0 * f * t) * np.exp(-t / 0.95)
        + 0.055 * np.sin(2.0 * np.pi * 3.0 * f * t) * np.exp(-t / 0.45)
        + (0.08 * velocity) * np.sin(2.0 * np.pi * 4.0 * f * t) * np.exp(-t / 0.065)
    )
    mono = body * env * (0.28 * velocity)
    # Gentle stereo autopan tremolo (classic warm Rhodes movement)
    trem = 0.065 * np.sin(2.0 * np.pi * 3.6 * t)
    st = np.column_stack([mono * (1.0 + trem), mono * (1.0 - trem)])
    return st


def synth_pad_chord(midis: list[float], dur_s: float, brightness_hz: float = 950.0) -> np.ndarray:
    """Lush detuned warm stereo pad with soft attack and smooth release overlap."""
    tail_s = 1.1
    n = int((dur_s + tail_s) * SR)
    t = np.arange(n, dtype=np.float64) / SR
    att_n = min(n // 2, int(0.75 * SR))
    rel_start = int(dur_s * SR)

    env = np.ones(n, dtype=np.float64)
    env[:att_n] = 0.5 * (1.0 - np.cos(np.pi * np.arange(att_n) / att_n))
    if rel_start < n:
        rel_n = n - rel_start
        env[rel_start:] *= 0.5 * (1.0 + np.cos(np.pi * np.arange(rel_n) / rel_n))

    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)
    for idx, m in enumerate(midis):
        f = m2f(m)
        # Warm triangle-ish rich sine stack (fundamental + gentle 2nd + 3rd + subtle 5th)
        for detune_cents, w_l, w_r in [(-6.0, 0.72, 0.28), (0.0, 0.50, 0.50), (+6.0, 0.28, 0.72)]:
            fd = f * (2.0 ** (detune_cents / 1200.0))
            ph = 0.37 * idx + 0.19 * detune_cents
            osc = (
                np.sin(2.0 * np.pi * fd * t + ph)
                + 0.24 * np.sin(2.0 * np.pi * 2.0 * fd * t + ph)
                + 0.08 * np.sin(2.0 * np.pi * 3.0 * fd * t + ph)
            )
            left += osc * w_l
            right += osc * w_r

    st = np.column_stack([left, right]) / max(1.0, len(midis) * 1.9)
    # Slow breathing amplitude swell
    breath = 0.90 + 0.10 * np.sin(2.0 * np.pi * 0.16 * t)
    st *= (env * breath)[:, None]
    st = lowpass(st, brightness_hz, order=4)
    return st * 0.19


def synth_pluck_note(midi: float, velocity: float = 0.75) -> np.ndarray:
    """Delicate felt-mallet / soft marimba pluck for crisp modern tech motif."""
    dur_s = 0.65
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f = m2f(midi)
    att_n = max(1, int(0.005 * SR))
    env = np.ones(n, dtype=np.float64)
    env[:att_n] = 0.5 * (1.0 - np.cos(np.pi * np.arange(att_n) / att_n))
    sig = (
        1.00 * np.sin(2.0 * np.pi * f * t) * np.exp(-t / 0.22)
        + 0.18 * np.sin(2.0 * np.pi * 2.0 * f * t) * np.exp(-t / 0.085)
        + 0.05 * np.sin(2.0 * np.pi * 3.0 * f * t) * np.exp(-t / 0.04)
    )
    return sig * env * (0.24 * velocity)


def synth_bass_note(midi: float, dur_s: float, velocity: float = 0.85) -> np.ndarray:
    """Warm, tight sub-bass audible on both headphones and laptop speakers."""
    n = int((dur_s + 0.12) * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f = m2f(midi)
    att_n = max(1, int(0.022 * SR))
    rel_start = int(dur_s * SR)
    env = np.ones(n, dtype=np.float64)
    env[:att_n] = 0.5 * (1.0 - np.cos(np.pi * np.arange(att_n) / att_n))
    if rel_start < n:
        rel_n = n - rel_start
        env[rel_start:] *= 0.5 * (1.0 + np.cos(np.pi * np.arange(rel_n) / rel_n))
    sig = (
        1.00 * np.sin(2.0 * np.pi * f * t)
        + 0.22 * np.sin(2.0 * np.pi * 2.0 * f * t)
        + 0.05 * np.sin(2.0 * np.pi * 3.0 * f * t)
    ) * np.exp(-t / 2.6) * env
    sig = lowpass(sig, 240.0, order=3)
    return sig * (0.28 * velocity)


def make_drum_samples(rng: np.random.Generator) -> dict[str, np.ndarray]:
    """Synthesize warm, soft, studio lo-fi / tech percussion one-shots."""
    # Soft round kick (no harsh click)
    nk = int(0.28 * SR)
    tk = np.arange(nk, dtype=np.float64) / SR
    f_env = 46.0 + 68.0 * np.exp(-tk / 0.032)
    phase = 2.0 * np.pi * np.cumsum(f_env) / SR
    att = np.minimum(1.0, tk / 0.004)
    kick = np.sin(phase) * np.exp(-tk / 0.115) * att
    kick = lowpass(kick, 165.0, order=3) * 0.42

    # Soft wooden rim / brushed snap
    nr = int(0.11 * SR)
    tr = np.arange(nr, dtype=np.float64) / SR
    pn = pink_noise(nr, rng)
    snap_n = bandpass(pn, 1100.0, 3400.0, order=2) * np.exp(-tr / 0.028)
    wood = np.sin(2.0 * np.pi * 390.0 * tr) * np.exp(-tr / 0.014)
    rim = (snap_n * 0.55 + wood * 0.35) * np.minimum(1.0, tr / 0.002) * 0.20

    # Silky delicate shaker / hi-hat
    ns = int(0.065 * SR)
    ts = np.arange(ns, dtype=np.float64) / SR
    sh_n = pink_noise(ns, rng)
    shaker = bandpass(sh_n, 6200.0, 10800.0, order=2) * np.exp(-ts / 0.016) * np.minimum(1.0, ts / 0.003) * 0.085

    return {"kick": kick, "rim": rim, "shaker": shaker}


def apply_pingpong_delay(stereo: np.ndarray, delay_s: float, feedback: float = 0.34, wet: float = 0.28) -> np.ndarray:
    """Clean dotted-eighth stereo ping-pong delay with damped feedback."""
    d = max(1, int(delay_s * SR))
    n = len(stereo)
    out = np.zeros_like(stereo)
    # 5 clean taps alternating L/R with progressive low-pass damping
    cur = stereo.copy()
    gain = wet
    for tap in range(1, 6):
        shift = tap * d
        if shift >= n:
            break
        cur = lowpass(cur, 2600.0 - tap * 260.0, order=2)
        if tap % 2 == 1:
            out[shift:, 0] += cur[: n - shift, 1] * gain
            out[shift:, 1] += cur[: n - shift, 0] * gain
        else:
            out[shift:, 0] += cur[: n - shift, 0] * gain
            out[shift:, 1] += cur[: n - shift, 1] * gain
        gain *= feedback
    return stereo + out


def apply_stereo_reverb(stereo: np.ndarray, rt60_s: float = 1.35, wet: float = 0.23, seed: int = 42) -> np.ndarray:
    """Lush filtered stereo hall reverb using FFT convolution."""
    rng = np.random.default_rng(seed)
    ir_n = int(rt60_s * SR)
    t = np.arange(ir_n, dtype=np.float64) / SR
    decay = np.exp(-6.9078 * t / rt60_s)
    # Smooth pre-delay fade (18 ms) so dry transients stay crisp
    pre_n = int(0.018 * SR)
    env = np.zeros(ir_n, dtype=np.float64)
    env[pre_n:] = decay[: ir_n - pre_n]
    fade_n = int(0.025 * SR)
    env[pre_n : pre_n + fade_n] *= np.linspace(0.0, 1.0, fade_n)

    ir_l = rng.standard_normal(ir_n) * env
    ir_r = rng.standard_normal(ir_n) * env
    # Warm hall damping: keep bass crisp (>200 Hz) and highs silky (<3200 Hz)
    ir_l = bandpass(ir_l, 200.0, 3200.0, order=2)
    ir_r = bandpass(ir_r, 200.0, 3200.0, order=2)
    ir_l /= np.sqrt(np.sum(ir_l ** 2)) + 1e-9
    ir_r /= np.sqrt(np.sum(ir_r ** 2)) + 1e-9

    wet_l = fftconvolve(stereo[:, 0], ir_l, mode="full")[: len(stereo)]
    wet_r = fftconvolve(stereo[:, 1], ir_r, mode="full")[: len(stereo)]
    return stereo * (1.0 - wet * 0.35) + np.column_stack([wet_l, wet_r]) * wet


# 8-bar D-Major / B-Minor uplifting editorial progression (smooth voice leading!)
# Each bar: (bass_midi, rhodes_midis, pad_midis, pluck_pool)
PROGRESSION = [
    # 1. Dmaj9
    (38, [57, 61, 64, 66], [50, 57, 61, 66], [74, 76, 78, 81, 83]),
    # 2. Aadd9/C#
    (37, [57, 59, 64, 69], [49, 57, 61, 64], [73, 76, 78, 81, 85]),
    # 3. Bm9
    (35, [57, 61, 62, 66], [47, 54, 57, 62], [74, 76, 78, 81, 83]),
    # 4. Gmaj9
    (31, [57, 59, 62, 66], [43, 50, 59, 66], [74, 78, 79, 81, 83]),
    # 5. F#m7
    (30, [57, 61, 64, 66], [42, 54, 57, 61], [73, 76, 78, 81, 85]),
    # 6. Em9
    (40, [55, 59, 62, 66], [40, 52, 59, 62], [74, 76, 79, 81, 83]),
    # 7. Gmaj7
    (31, [59, 62, 66, 69], [43, 55, 59, 66], [74, 78, 81, 83, 86]),
    # 8. Asus4 -> Aadd9
    (33, [57, 59, 62, 64], [45, 52, 57, 64], [73, 76, 78, 81, 83]),
]

# Tasteful sparse melodic pluck rhythms (in 16th-note indices 0..15, with pool index & vel)
PLUCK_PATTERNS = [
    [(0, 2, 0.72), (3, 3, 0.58), (6, 1, 0.65), (10, 4, 0.75), (14, 2, 0.55)],
    [(0, 0, 0.68), (4, 2, 0.62), (7, 3, 0.70), (11, 1, 0.56), (14, 3, 0.64)],
    [(2, 3, 0.65), (6, 2, 0.70), (8, 4, 0.74), (12, 1, 0.58), (15, 2, 0.50)],
    [(0, 1, 0.64), (3, 2, 0.60), (6, 3, 0.72), (10, 0, 0.62), (13, 2, 0.52)],
]


def compose_bgm(duration_s: float, style: str = "ambient", seed: int = 2026) -> np.ndarray:
    """
    Compose a complete stereo BGM track tailored to exact video duration.
      - 'overview': 106 BPM multi-section journey for ~125s 2-min paper video
      - 'pulse':    112 BPM upbeat refined tech groove for Hero Teaser & Speed Races
      - 'ambient':   98 BPM calm warm Rhodes + pad + gentle groove for lab/sim clips
    """
    rng = np.random.default_rng(seed)
    bpm = {"overview": 106.0, "pulse": 112.0, "ambient": 98.0}.get(style, 100.0)
    beat_s = 60.0 / bpm
    bar_s = 4.0 * beat_s
    step16_s = beat_s * 0.25

    n_total = int(np.ceil(duration_s * SR))
    # Reserve final 1.9–2.4 s for resolved Dmaj9 landing + smooth fade-out
    outro_s = 2.6 if duration_s >= 40.0 else min(1.8, duration_s * 0.16)
    active_s = max(bar_s, duration_s - outro_s)
    n_bars = int(np.ceil(active_s / bar_s))

    # Separate harmonic/melodic bus (gets stereo reverb) & rhythm/bass bus (stays tight & dry)
    bus_music = np.zeros((n_total, 2), dtype=np.float64)
    bus_pluck = np.zeros((n_total, 2), dtype=np.float64)
    bus_low = np.zeros((n_total, 2), dtype=np.float64)
    drums = make_drum_samples(rng)

    for b in range(n_bars):
        bar_t0 = b * bar_s
        if bar_t0 >= active_s:
            break
        bass_m, rhodes_ms, pad_ms, pluck_pool = PROGRESSION[b % len(PROGRESSION)]
        frac = bar_t0 / max(active_s, 1.0)

        # Arrangement energy envelope by style
        if style == "overview":
            in_intro = b < 4
            in_climax = (0.58 <= frac < 0.90)
            in_winddown = frac >= 0.90
            play_drums = (not in_intro) and (not in_winddown)
            play_shaker = (b >= 2) and (not in_winddown)
            play_pluck = (b >= 4) and (not in_winddown)
            play_bass = (b >= 2) and (not in_winddown)
            pad_bright = 1150.0 if in_climax else 860.0
            rhodes_vel = 0.88 if in_climax else 0.78
        elif style == "pulse":
            in_winddown = frac >= 0.86
            play_drums = not in_winddown
            play_shaker = not in_winddown
            play_pluck = not in_winddown
            play_bass = not in_winddown
            pad_bright = 1080.0
            rhodes_vel = 0.86
        else:  # ambient
            in_winddown = frac >= 0.85
            play_drums = (b >= 1) and (not in_winddown)
            play_shaker = not in_winddown
            play_pluck = (b % 2 == 0 or duration_s < 16.0) and (not in_winddown)
            play_bass = not in_winddown
            pad_bright = 840.0
            rhodes_vel = 0.74

        # 1. Lush Pad spanning the full bar
        pad_sig = synth_pad_chord(pad_ms, bar_s * 0.98, brightness_hz=pad_bright)
        add_stereo(bus_music, pad_sig, int(bar_t0 * SR), gain=0.95 if style != "ambient" else 1.05)

        # 2. Warm Rhodes chord voicings (beat 1 + subtle warm re-voicing on beat 3.5)
        chord_hits = [(0.0, bar_s * 0.62, rhodes_vel)]
        if style in ("overview", "pulse") and not in_winddown:
            chord_hits.append((2.5 * beat_s, bar_s * 0.36, rhodes_vel * 0.66))
        for hit_off, hit_dur, vel in chord_hits:
            for ni, m in enumerate(rhodes_ms):
                strum_s = ni * 0.015  # natural gentle pianist roll
                n_start = int((bar_t0 + hit_off + strum_s) * SR)
                note = synth_rhodes_note(m, hit_dur, velocity=vel * (0.92 + 0.08 * (ni / max(1, len(rhodes_ms) - 1))))
                add_stereo(bus_music, note, n_start, gain=0.46)

        # 3. Warm Sub-Bass (beats 1 and 3.5 for gentle momentum)
        if play_bass:
            b1 = synth_bass_note(bass_m, beat_s * 2.35, velocity=0.88 if style != "ambient" else 0.74)
            add_stereo(bus_low, b1, int(bar_t0 * SR), pan=0.0, gain=0.92)
            if style != "ambient":
                b2 = synth_bass_note(bass_m + (7 if b % 4 == 3 else 0), beat_s * 1.4, velocity=0.72)
                add_stereo(bus_low, b2, int((bar_t0 + 2.5 * beat_s) * SR), pan=0.0, gain=0.80)

        # 4. Felt-Pluck Arpeggio Motif (routed through ping-pong delay)
        if play_pluck:
            pat = PLUCK_PATTERNS[(b + (b // 8)) % len(PLUCK_PATTERNS)]
            # Brief breathable rest every 8th bar for natural musical phrasing
            if not (style == "overview" and b % 8 == 7 and b < n_bars - 2):
                for step_i, pool_i, pvel in pat:
                    pm = pluck_pool[pool_i % len(pluck_pool)]
                    p_start = int((bar_t0 + step_i * step16_s) * SR)
                    pan = -0.36 if (step_i % 4 < 2) else 0.36
                    psig = synth_pluck_note(pm, velocity=pvel * (0.82 if style == "ambient" else 0.94))
                    add_stereo(bus_pluck, psig, p_start, pan=pan, gain=0.40 if style == "ambient" else 0.48)

        # 5. Soft Studio Percussion
        if play_drums:
            kick_steps = [0, 10] if style == "ambient" else [0, 6, 10] if (b % 2 == 1) else [0, 10]
            for ks in kick_steps:
                k_gain = 0.62 if style == "ambient" else (0.85 if ks == 0 else 0.68)
                add_stereo(bus_low, drums["kick"], int((bar_t0 + ks * step16_s) * SR), pan=0.0, gain=k_gain)
            for rs in (4, 12):
                add_stereo(bus_low, drums["rim"], int((bar_t0 + rs * step16_s) * SR), pan=0.14 if rs == 4 else -0.14, gain=0.68 if style == "ambient" else 0.85)
        if play_shaker:
            for ss in range(0, 16, 2):
                vel_s = 0.55 if ss % 4 == 0 else 0.92
                add_stereo(bus_low, drums["shaker"], int((bar_t0 + ss * step16_s) * SR), pan=-0.22 if ss % 4 == 0 else 0.22, gain=vel_s * (0.65 if style == "ambient" else 0.85))

    # Final resolved Dmaj9 chord landing smoothly at the start of the outro!
    outro_idx = max(0, int((duration_s - outro_s) * SR))
    if outro_idx < n_total - int(0.4 * SR):
        final_dur = max(0.8, outro_s - 0.35)
        for ni, m in enumerate([50, 57, 61, 64, 66]):
            note = synth_rhodes_note(m, final_dur, velocity=0.72)
            add_stereo(bus_music, note, outro_idx + int(ni * 0.024 * SR), gain=0.40)
        add_stereo(bus_music, synth_pad_chord([50, 57, 61, 66], final_dur, brightness_hz=780.0), outro_idx, gain=0.75)

    # Apply stereo dotted-eighth ping-pong delay on pluck bus, soften highs, then lush hall reverb
    bus_pluck = lowpass(bus_pluck, 3400.0, order=2)
    bus_pluck = apply_pingpong_delay(bus_pluck, delay_s=0.75 * beat_s, feedback=0.33, wet=0.28)
    wet_bus = apply_stereo_reverb(bus_music + bus_pluck, rt60_s=1.40, wet=0.26, seed=seed + 7)

    # Sum dry low/rhythm bus + wet harmonic/melodic bus
    mix = wet_bus + bus_low
    # Clean sub-rumble filter & gentle top-end polish
    mix = highpass(mix, 28.0, order=2)
    mix = lowpass(mix, 13500.0, order=2)

    # Smooth fade-in (0.7s for overview, 0.35s for pulse/ambient) & silky cosine fade-out
    fin_s = 0.8 if style == "overview" else 0.40
    fout_s = min(2.2, max(1.1, outro_s * 0.92))
    fin_n = min(n_total // 4, int(fin_s * SR))
    fout_n = min(n_total // 3, int(fout_s * SR))
    if fin_n > 1:
        ramp_in = 0.5 * (1.0 - np.cos(np.pi * np.arange(fin_n) / fin_n))
        mix[:fin_n] *= ramp_in[:, None]
    if fout_n > 1:
        ramp_out = 0.5 * (1.0 + np.cos(np.pi * np.arange(fout_n) / fout_n))
        mix[-fout_n:] *= ramp_out[:, None]

    # Soft tanh warmth limiter + peak normalize to -3 dBFS before ffmpeg loudnorm
    peak = float(np.max(np.abs(mix))) + 1e-9
    mix = mix / peak * 0.72
    mix = np.tanh(mix * 1.12) / np.tanh(1.12) * 0.70
    return mix


def save_wav(stereo: np.ndarray, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(stereo * 32767.0, -32767.0, 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def probe_duration(mp4: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(mp4),
    ]).decode().strip()
    return float(out)


def style_for_video(video_stem: str) -> tuple[str, float, int]:
    """Choose musical mood, target loudness (LUFS), and deterministic seed per clip."""
    if video_stem == "overview_full":
        return ("overview", -18.0, 2026)
    if video_stem in ("hero_teaser", "real_r1_race_F_vs_B", "real_r1_race_C_vs_B"):
        return ("pulse", -18.5, 2031 + abs(hash(video_stem)) % 100)
    return ("ambient", -20.0, 2100 + abs(hash(video_stem)) % 500)


def mux_bgm_into_mp4(mp4: Path, style: str | None = None, target_lufs: float | None = None, seed: int | None = None) -> float:
    """Generate duration-matched studio BGM and mux cleanly into mp4 (-c:v copy, AAC 96k, +faststart)."""
    BGM_WORK.mkdir(parents=True, exist_ok=True)
    def_style, def_lufs, def_seed = style_for_video(mp4.stem)
    st = style or def_style
    lufs = target_lufs if target_lufs is not None else def_lufs
    sd = seed if seed is not None else def_seed

    dur = probe_duration(mp4)
    audio = compose_bgm(dur, style=st, seed=sd)
    wav_path = BGM_WORK / f"{mp4.stem}.wav"
    save_wav(audio, wav_path)

    tmp_mp4 = BGM_WORK / f"{mp4.stem}_muxed.mp4"
    # Master with gentle warm shelf + loudnorm to target LUFS & -2.0 dBTP true-peak ceiling
    af = (
        f"loudnorm=I={lufs:.1f}:TP=-2.0:LRA=9,"
        f"alimiter=limit=0.80:attack=5:release=60"
    )
    cmd = [
        "nice", "-n", "10",
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(mp4),
        "-i", str(wav_path),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "96k", "-ac", "2", "-ar", str(SR),
        "-af", af,
        "-shortest",
        "-movflags", "+faststart",
        str(tmp_mp4),
    ]
    subprocess.run(cmd, check=True)
    shutil.move(str(tmp_mp4), str(mp4))
    wav_path.unlink(missing_ok=True)
    return mp4.stat().st_size / (1024 * 1024)


def render_previews() -> None:
    """Generate short mastered MP3 previews in work/bgm/ for listening QA."""
    BGM_WORK.mkdir(parents=True, exist_ok=True)
    for style, dur, lufs, seed in [
        ("overview", 42.0, -18.0, 2026),
        ("pulse", 22.0, -18.5, 2031),
        ("ambient", 16.0, -20.0, 2101),
    ]:
        wav_p = BGM_WORK / f"preview_{style}.wav"
        mp3_p = BGM_WORK / f"preview_{style}.mp3"
        save_wav(compose_bgm(dur, style=style, seed=seed), wav_p)
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(wav_p),
            "-af", f"loudnorm=I={lufs:.1f}:TP=-2.0:LRA=9,alimiter=limit=0.80",
            "-c:a", "libmp3lame", "-b:a", "128k",
            str(mp3_p),
        ], check=True)
        wav_p.unlink(missing_ok=True)
        print(f"[OK] Preview ready: {mp3_p} ({mp3_p.stat().st_size / 1024:.0f} KB)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true", help="Render audition MP3 previews")
    parser.add_argument("--mux-video", type=str, default=None, help="Mux BGM into a single MP4")
    parser.add_argument("--style", type=str, default=None, choices=["overview", "pulse", "ambient"])
    parser.add_argument("--mux-all", action="store_true", help="Mux BGM into all MP4s in media/videos/ + RA-L export")
    args = parser.parse_args()

    if args.preview:
        render_previews()
        return

    if args.mux_video:
        p = Path(args.mux_video)
        mb = mux_bgm_into_mp4(p, style=args.style)
        print(f"[OK] Muxed BGM into {p.name} ({mb:.2f} MB)")
        if p.name == "overview_full.mp4":
            OUT_EXPORT.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, OUT_EXPORT / "ral_supplementary_video.mp4")
        return

    if args.mux_all:
        mp4s = sorted(OUT_VID.glob("*.mp4"))
        print(f"[INFO] Muxing tailored BGM into {len(mp4s)} videos...")
        for p in mp4s:
            st, lufs, _ = style_for_video(p.stem)
            mb = mux_bgm_into_mp4(p)
            print(f"  [OK] {p.name:30s} style={st:8s} ({lufs:.0f} LUFS) -> {mb:.2f} MB", flush=True)
        ov = OUT_VID / "overview_full.mp4"
        if ov.exists():
            OUT_EXPORT.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ov, OUT_EXPORT / "ral_supplementary_video.mp4")
            print(f"[OK] Updated exports/ral_supplementary_video.mp4 ({ov.stat().st_size / (1024 * 1024):.2f} MB)")
        return

    parser.print_help()


if __name__ == "__main__":
    main()
