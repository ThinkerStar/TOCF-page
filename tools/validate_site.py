#!/usr/bin/env python3
"""
validate_site.py — Automated pre-publish QA for the TOCF GitHub Pages site.

Checks:
  1. All local relative links & media paths in index.html, site_data.json, and traces/*.json exist
  2. Zero absolute host paths (/home/user, /data/gzh) or secrets leaked into published web files
  3. All MP4 videos use H.264 + yuv420p + faststart (moov before mdat) + AAC stereo audio, each < 25 MB
  4. exports/ral_supplementary_video.mp4 < 20 MB (IEEE RA-L limit)
  5. Total publishable repository size < 180 MB (GitHub Pages fast-load budget)
  6. Anonymous mode check (no personal GitHub username / author leakage when anonymous_mode=True)
  7. Terminology consistency (zero stale GuardCompile / Oracle wording in published web files)
"""

from __future__ import annotations

import json
import re
import struct
import subprocess
import sys
from pathlib import Path

SITE_ROOT = Path(__file__).resolve().parent.parent


def check_moov_before_mdat(mp4: Path) -> bool:
    """Verify faststart by scanning top-level MP4 boxes."""
    pos = 0
    size = mp4.stat().st_size
    with open(mp4, "rb") as f:
        while pos + 8 <= size:
            f.seek(pos)
            hdr = f.read(8)
            if len(hdr) < 8:
                break
            box_size, box_type = struct.unpack(">I4s", hdr)
            if box_size == 1:
                box_size = struct.unpack(">Q", f.read(8))[0]
            elif box_size == 0:
                box_size = size - pos
            if box_type == b"moov":
                return True
            if box_type == b"mdat":
                return False
            pos += max(8, box_size)
    return False


def main() -> None:
    errors: list[str] = []
    warnings: list[str] = []

    data_path = SITE_ROOT / "data/site_data.json"
    if not data_path.exists():
        raise SystemExit("Missing data/site_data.json")
    data = json.load(open(data_path, encoding="utf-8"))

    # 1. Collect all relative ./ paths referenced in JSON & index.html
    refs: set[str] = set()
    def walk(obj):
        if isinstance(obj, str):
            if obj.startswith("./"):
                refs.add(obj)
        elif isinstance(obj, list):
            for x in obj:
                walk(x)
        elif isinstance(obj, dict):
            for v in obj.values():
                walk(v)
    walk(data)

    for tp in (SITE_ROOT / "data/traces").glob("*.json"):
        walk(json.load(open(tp, encoding="utf-8")))

    html_txt = (SITE_ROOT / "index.html").read_text(encoding="utf-8")
    for m in re.findall(r'(?:src|href|content)="(\./[^"]+)"', html_txt):
        refs.add(m)

    missing = []
    for r in sorted(refs):
        p = SITE_ROOT / r[2:]
        if not p.exists():
            missing.append(r)
    if missing:
        errors.append(f"Missing referenced files ({len(missing)}): {missing[:10]}")
    else:
        print(f"[PASS] All {len(refs)} referenced local assets exist.")

    # 2. Check for leaked host paths / secrets / anonymity in published web files
    anon = bool(data.get("meta", {}).get("anonymous_mode", False))
    web_files = (
        [SITE_ROOT / "index.html", data_path]
        + list((SITE_ROOT / "assets/js").glob("*.js"))
        + list((SITE_ROOT / "assets/css").glob("*.css"))
        + list((SITE_ROOT / "data/traces").glob("*.json"))
    )
    forbidden = ["/home/user", "/data/gzh", "ANTIGRAVITY_CSRF", "sk-proj-", "ghp_"]
    if anon:
        forbidden.append("ThinkerStar")
    for wf in web_files:
        txt = wf.read_text(encoding="utf-8", errors="replace")
        for pat in forbidden:
            if pat in txt:
                errors.append(f"Forbidden pattern '{pat}' found in {wf.relative_to(SITE_ROOT)}")
        for stale in ("GuardCompile", "guardcompile", "Oracle"):
            if stale in txt:
                errors.append(f"Stale term '{stale}' found in {wf.relative_to(SITE_ROOT)}")
    if not errors:
        print(f"[PASS] Privacy, host-path, anonymity & TOCF terminology scan clean across {len(web_files)} published files.")

    # 3. Validate all MP4s (H.264 + yuv420p + faststart + AAC audio)
    mp4s = sorted((SITE_ROOT / "media/videos").glob("*.mp4"))
    if not mp4s:
        errors.append("No MP4 files found in media/videos/")
    total_vid_mb = 0.0
    audio_count = 0
    for mp4 in mp4s:
        mb = mp4.stat().st_size / (1024 * 1024)
        total_vid_mb += mb
        if mb > 25.0:
            errors.append(f"Video exceeds 25 MB web budget: {mp4.name} ({mb:.2f} MB)")
        info = subprocess.check_output([
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=codec_name,pix_fmt,width,height",
            "-of", "default=noprint_wrappers=1:nokey=1", str(mp4)
        ]).decode().splitlines()
        codec = info[0] if len(info) > 0 else "?"
        if codec != "h264":
            errors.append(f"Non-H.264 codec in {mp4.name}: {codec}")
        if "yuv420p" not in "\n".join(info):
            errors.append(f"Non-yuv420p pixel format in {mp4.name}: {info}")
        if not check_moov_before_mdat(mp4):
            errors.append(f"Missing +faststart (moov after mdat) in {mp4.name}")
        ainfo = subprocess.check_output([
            "ffprobe", "-v", "error", "-select_streams", "a:0",
            "-show_entries", "stream=codec_name,channels,sample_rate",
            "-of", "default=noprint_wrappers=1:nokey=1", str(mp4)
        ]).decode().splitlines()
        if ainfo:
            if ainfo[0] != "aac":
                errors.append(f"Non-AAC audio codec in {mp4.name}: {ainfo}")
            else:
                audio_count += 1
        else:
            errors.append(f"Missing AAC audio stream in {mp4.name}")
    print(f"[PASS] Validated {len(mp4s)} MP4s (all H.264 yuv420p +faststart + {audio_count}/{len(mp4s)} AAC audio, total {total_vid_mb:.1f} MB).")

    # 4. Check RA-L export
    ral_vid = SITE_ROOT / "exports/ral_supplementary_video.mp4"
    if ral_vid.exists():
        ral_mb = ral_vid.stat().st_size / (1024 * 1024)
        if ral_mb >= 20.0:
            errors.append(f"RA-L supplementary video >= 20 MB: {ral_mb:.2f} MB")
        else:
            print(f"[PASS] IEEE RA-L supplementary export ready: {ral_mb:.2f} MB (< 20 MB limit).")
    else:
        warnings.append("exports/ral_supplementary_video.mp4 not present yet.")

    # 5. Total tracked site size (excluding work/ and exports/ and .git/)
    total_bytes = 0
    for p in SITE_ROOT.rglob("*"):
        if p.is_file():
            rel = p.relative_to(SITE_ROOT)
            if rel.parts[0] in ("work", "exports", ".git"):
                continue
            total_bytes += p.stat().st_size
    total_mb = total_bytes / (1024 * 1024)
    if total_mb > 180.0:
        errors.append(f"Total GitHub Pages repo size exceeds 180 MB budget: {total_mb:.1f} MB")
    else:
        print(f"[PASS] Total publishable site size: {total_mb:.1f} MB (well under GitHub Pages 1 GB limit).")

    for w in warnings:
        print(f"[WARN] {w}")
    if errors:
        for e in errors:
            print(f"[FAIL] {e}")
        sys.exit(1)
    print("\nALL VALIDATION CHECKS PASSED!")


if __name__ == "__main__":
    main()
