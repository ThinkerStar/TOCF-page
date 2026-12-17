#!/usr/bin/env python3
"""
build_traces.py — Build lightweight interactive multi-view trace packages from real
GuardCompile records.jsonl + 3-camera frames (Head + Left Wrist + Right Wrist).

Outputs:
  - data/traces/<trace_id>.json
  - media/traces/<trace_id>/seg_NNN_{head,lw,rw}.webp
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from PIL import Image, ImageEnhance

SITE_ROOT = Path(__file__).resolve().parent.parent
GZH_ROOT = Path("/home/user/gzh")
ALGO_EXP = Path("/data/gzh backup/algosim_experiments")


def enhance_and_save_webp(src: Path, dst: Path, width: int, enhance: bool = True) -> bool:
    if not src.exists():
        return False
    im = Image.open(src).convert("RGB")
    if enhance:
        im = ImageEnhance.Brightness(im).enhance(1.06)
        im = ImageEnhance.Contrast(im).enhance(1.07)
        im = ImageEnhance.Color(im).enhance(1.08)
    h = max(2, int(im.height * (width / im.width)))
    im = im.resize((width, h), Image.LANCZOS)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst, "WEBP", quality=78, method=5)
    return True


def classify_tier(rec: dict[str, Any]) -> tuple[str, str]:
    trig = rec.get("trigger", {}) or {}
    fd = rec.get("final_decision", {}) or {}
    src = str(fd.get("source", "")).lower()
    sk = fd.get("skill_id")
    mode = str(fd.get("mode", "student"))
    called = bool(trig.get("teacher_called"))

    if sk or "skill" in src:
        return "tier2", f"Tier-2 Skill ({sk or mode})"
    if called:
        if mode in ("edit", "eef"):
            return "tier3_edit", f"Tier-3 LLM ({mode})"
        return "tier3_ok", "Tier-3 Heartbeat / Verify (OK)"
    return "fast", "Tier-1 Fast Path (0 LLM)"


def build_real_trace(trace_id: str, session_name: str, meta: dict[str, Any], max_frames: int = 36) -> None:
    dec_dir = GZH_ROOT / "piper/logs/decisions" / session_name
    pip_dir = GZH_ROOT / "piper/logs/pipeline" / session_name
    rp = dec_dir / "records.jsonl"
    if not rp.exists():
        print(f"[WARN] Missing {rp}")
        return

    recs = [json.loads(l) for l in open(rp, encoding="utf-8") if l.strip()]
    # Subsample evenly if very long while ALWAYS keeping Tier-2 skill & Tier-3 teacher segments
    n = len(recs)
    keep_idx = set()
    if n <= max_frames:
        keep_idx = set(range(n))
    else:
        for i, r in enumerate(recs):
            tier, _ = classify_tier(r)
            if tier != "fast" or i in (0, n - 1):
                keep_idx.add(i)
        step = max(1, n // (max_frames - min(len(keep_idx), max_frames - 8)))
        for i in range(0, n, step):
            keep_idx.add(i)
            if len(keep_idx) >= max_frames:
                break
    selected = sorted(keep_idx)

    out_img_dir = SITE_ROOT / "media/traces" / trace_id
    out_img_dir.mkdir(parents=True, exist_ok=True)

    segments = []
    llm_cum = 0
    skill_cum = 0
    for idx, r in enumerate(recs):
        tier, tier_label = classify_tier(r)
        if r.get("trigger", {}).get("teacher_called"):
            llm_cum += 1
        if r.get("final_decision", {}).get("skill_id"):
            skill_cum += 1
        if idx not in selected:
            continue

        permit_id = (r.get("execution") or {}).get("permit_id")
        ev_dir = pip_dir / "evidence" / str(permit_id) / "before" if permit_id else None
        if ev_dir and not ev_dir.exists():
            ev_dir = pip_dir / "evidence" / str(permit_id) / "after"

        head_rel = lw_rel = rw_rel = None
        if ev_dir and ev_dir.exists():
            if enhance_and_save_webp(ev_dir / "cam_high.jpg", out_img_dir / f"seg_{idx:03d}_head.webp", 560):
                head_rel = f"./media/traces/{trace_id}/seg_{idx:03d}_head.webp"
            if enhance_and_save_webp(ev_dir / "cam_left_wrist.jpg", out_img_dir / f"seg_{idx:03d}_lw.webp", 320):
                lw_rel = f"./media/traces/{trace_id}/seg_{idx:03d}_lw.webp"
            if enhance_and_save_webp(ev_dir / "cam_right_wrist.jpg", out_img_dir / f"seg_{idx:03d}_rw.webp", 320):
                rw_rel = f"./media/traces/{trace_id}/seg_{idx:03d}_rw.webp"

        eef = (r.get("obs_before") or {}).get("eef_pose") or {}
        eef_l_z = None
        eef_r_z = None
        if isinstance(eef, dict):
            lp = eef.get("left") or eef.get("left_pos")
            rp_ = eef.get("right") or eef.get("right_pos")
            if isinstance(lp, list) and len(lp) >= 3:
                eef_l_z = round(float(lp[2]), 4)
            elif isinstance(lp, dict) and "pos" in lp:
                eef_l_z = round(float(lp["pos"][2]), 4)
            if isinstance(rp_, list) and len(rp_) >= 3:
                eef_r_z = round(float(rp_[2]), 4)
            elif isinstance(rp_, dict) and "pos" in rp_:
                eef_r_z = round(float(rp_["pos"][2]), 4)

        guards = r.get("guards") or {}
        g_out = (guards.get("outcome") or {}).get("status", "ok")
        g_int = (guards.get("intent") or {}).get("status", "aligned")
        g_lat = guards.get("latency_ms")
        fd = r.get("final_decision") or {}
        trig = r.get("trigger") or {}

        segments.append({
            "seg": idx,
            "tier": tier,
            "tier_label": tier_label,
            "guard_outcome": g_out,
            "guard_intent": g_int,
            "guard_ms": round(float(g_lat), 2) if isinstance(g_lat, (int, float)) else None,
            "trigger_reason": trig.get("reason", "none"),
            "teacher_called": bool(trig.get("teacher_called")),
            "mode": fd.get("mode", "student"),
            "steps": fd.get("steps", 15),
            "skill_id": fd.get("skill_id"),
            "skill_params": fd.get("skill_params"),
            "llm_cum": llm_cum,
            "skill_cum": skill_cum,
            "eef_l_z": eef_l_z,
            "eef_r_z": eef_r_z,
            "head": head_rel,
            "lw": lw_rel,
            "rw": rw_rel,
        })

    # Full ribbon for all segments (compact)
    ribbon = []
    for idx, r in enumerate(recs):
        t, _ = classify_tier(r)
        ribbon.append({"seg": idx, "tier": t, "skill": (r.get("final_decision") or {}).get("skill_id")})

    last_post = recs[-1].get("post") or {}
    payload = {
        "id": trace_id,
        "domain": "real",
        "meta": meta,
        "total_segments": n,
        "success": bool(last_post.get("episode_native_success")),
        "wall_clock_s": round(float(last_post.get("wall_clock_s") or 0), 1),
        "total_llm_calls": llm_cum,
        "total_skill_uses": skill_cum,
        "ribbon": ribbon,
        "segments": segments,
    }
    out_json = SITE_ROOT / "data/traces" / f"{trace_id}.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    json.dump(payload, open(out_json, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"[OK] Built real trace {trace_id}: {len(segments)}/{n} frames, calls={llm_cum}, skills={skill_cum}")


def build_sim_trace(trace_id: str, ep_dir: Path, meta: dict[str, Any], max_frames: int = 28) -> None:
    rp = ep_dir / "records.jsonl"
    mp4 = ep_dir / "robodojo_native/sensors.mp4"
    if not (rp.exists() and mp4.exists()):
        print(f"[WARN] Missing sim trace inputs in {ep_dir}")
        return

    recs = [json.loads(l) for l in open(rp, encoding="utf-8") if l.strip()]
    n = len(recs)
    # Extract frames from 1920x360 sensors.mp4 at each segment's step (25 fps)
    out_img_dir = SITE_ROOT / "media/traces" / trace_id
    out_img_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir = SITE_ROOT / "work/sim_trace_frames" / trace_id
    tmp_dir.mkdir(parents=True, exist_ok=True)

    # Probe duration
    dur = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(mp4)
    ]).decode().strip())

    # Select indices
    keep = set()
    for i, r in enumerate(recs):
        t, _ = classify_tier(r)
        if t != "fast" or i in (0, n - 1):
            keep.add(i)
    step = max(1, n // max(1, max_frames - len(keep)))
    for i in range(0, n, step):
        keep.add(i)
        if len(keep) >= max_frames:
            break
    selected = sorted(keep)

    segments = []
    llm_cum = 0
    skill_cum = 0
    total_steps = max(1, recs[-1].get("step_idx", n * 15))
    for idx, r in enumerate(recs):
        tier, tier_label = classify_tier(r)
        if (r.get("trigger") or {}).get("teacher_called"):
            llm_cum += 1
        if (r.get("final_decision") or {}).get("skill_id"):
            skill_cum += 1
        if idx not in selected:
            continue

        # Map segment to timestamp
        step_idx = r.get("step_idx", idx * 15)
        ts = min(max(0.0, (step_idx / max(total_steps, 1)) * max(dur - 0.1, 0.1)), max(dur - 0.08, 0.0))
        raw_frame = tmp_dir / f"raw_{idx:03d}.png"
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-ss", f"{ts:.3f}", "-i", str(mp4), "-frames:v", "1", str(raw_frame)
        ], check=False)

        head_rel = lw_rel = rw_rel = None
        if raw_frame.exists():
            im = Image.open(raw_frame).convert("RGB")
            w, h = im.size  # 1920 x 360 -> 3 x 640x360
            cw = w // 3
            head = im.crop((0, 0, cw, h)).resize((560, int(560 * h / cw)), Image.LANCZOS)
            lw = im.crop((cw, 0, 2 * cw, h)).resize((320, int(320 * h / cw)), Image.LANCZOS)
            rw = im.crop((2 * cw, 0, w, h)).resize((320, int(320 * h / cw)), Image.LANCZOS)
            head.save(out_img_dir / f"seg_{idx:03d}_head.webp", "WEBP", quality=80)
            lw.save(out_img_dir / f"seg_{idx:03d}_lw.webp", "WEBP", quality=78)
            rw.save(out_img_dir / f"seg_{idx:03d}_rw.webp", "WEBP", quality=78)
            head_rel = f"./media/traces/{trace_id}/seg_{idx:03d}_head.webp"
            lw_rel = f"./media/traces/{trace_id}/seg_{idx:03d}_lw.webp"
            rw_rel = f"./media/traces/{trace_id}/seg_{idx:03d}_rw.webp"

        guards = r.get("guards") or {}
        fd = r.get("final_decision") or {}
        trig = r.get("trigger") or {}
        eef = (r.get("obs_before") or {}).get("eef_pose") or {}
        eef_l_z = eef_r_z = None
        if isinstance(eef, dict):
            for key, var in [("left", "l"), ("right", "r")]:
                v = eef.get(key)
                z = None
                if isinstance(v, list) and len(v) >= 3:
                    z = round(float(v[2]), 4)
                elif isinstance(v, dict) and "pos" in v:
                    z = round(float(v["pos"][2]), 4)
                if var == "l":
                    eef_l_z = z
                else:
                    eef_r_z = z

        segments.append({
            "seg": idx,
            "tier": tier,
            "tier_label": tier_label,
            "guard_outcome": (guards.get("outcome") or {}).get("status", "ok"),
            "guard_intent": (guards.get("intent") or {}).get("status", "aligned"),
            "guard_ms": round(float(guards.get("latency_ms", 0.64)), 2),
            "trigger_reason": trig.get("reason", "none"),
            "teacher_called": bool(trig.get("teacher_called")),
            "mode": fd.get("mode", "student"),
            "steps": fd.get("steps", 15),
            "skill_id": fd.get("skill_id"),
            "skill_params": fd.get("skill_params"),
            "llm_cum": llm_cum,
            "skill_cum": skill_cum,
            "eef_l_z": eef_l_z,
            "eef_r_z": eef_r_z,
            "head": head_rel,
            "lw": lw_rel,
            "rw": rw_rel,
        })

    ribbon = [{"seg": i, "tier": classify_tier(r)[0], "skill": (r.get("final_decision") or {}).get("skill_id")} for i, r in enumerate(recs)]
    summary = json.load(open(ep_dir / "episode_summary.json", encoding="utf-8"))
    payload = {
        "id": trace_id,
        "domain": "sim",
        "meta": meta,
        "total_segments": n,
        "success": bool(summary.get("native_success")),
        "wall_clock_s": round(dur, 1),
        "total_llm_calls": llm_cum,
        "total_skill_uses": skill_cum,
        "ribbon": ribbon,
        "segments": segments,
    }
    out_json = SITE_ROOT / "data/traces" / f"{trace_id}.json"
    json.dump(payload, open(out_json, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"[OK] Built sim trace {trace_id}: {len(segments)}/{n} frames, calls={llm_cum}, skills={skill_cum}")


def main() -> None:
    build_real_trace(
        "real_r1_L3_nudge",
        "real_bottles_into_bin_review_then_execute_20261213_173534",
        {
            "task_en": "Real Task R1 · Geometric Bin-Drop (Layout L3)",
            "task_zh": "真机任务 R1 · 高筒投瓶（布局 L3）",
            "instruction_en": "Place both bottles cleanly into the 16 cm-rim bin using dual arms.",
            "instruction_zh": "双臂将两个瓶子稳妥投入 16 cm 高筒垃圾桶。",
            "highlight_en": "All 3 baselines (A/G/E) fail on L3; GuardCompile fires sk_nudge_into_bin twice locally (0 LLM) to achieve 100%.",
            "highlight_zh": "A/G/E 三个基线在 L3 全败；GuardCompile 本地触发两次 sk_nudge_into_bin（0 LLM）实现 100% 救回。",
            "rim_z_m": 0.16,
        },
    )
    build_real_trace(
        "real_r1_L4_combo",
        "real_bottles_into_bin_review_then_execute_20261213_174347",
        {
            "task_en": "Real Task R1 · Geometric Bin-Drop (Layout L4)",
            "task_zh": "真机任务 R1 · 高筒投瓶（布局 L4）",
            "instruction_en": "Place both bottles into the tall bin despite an empty-grasp slip and near-rim hover.",
            "instruction_zh": "在空抓与桶沿悬停干扰下完成双瓶投桶。",
            "highlight_en": "Chains both outcome repair (sk_reopen_empty_grasp_v2) and intent repair (sk_nudge_into_bin) locally.",
            "highlight_zh": "串联结果修复（空抓重开）与意图修复（边缘推入）两大本地有界技能。",
            "rim_z_m": 0.16,
        },
    )
    build_real_trace(
        "real_r2_ruleC_reroute",
        "real_classify_objects_review_then_execute_20261215_182948",
        {
            "task_en": "Real Task R2 · 3-Rule Semantic Sort (Rule C, Layout L3)",
            "task_zh": "真机任务 R2 · 三篮三规则语义分拣（规则 C，布局 L3）",
            "instruction_en": "Rule C: Carton → Blue, Bottle → Yellow, Block → Red (then return home).",
            "instruction_zh": "规则 C：酸奶盒 → 蓝篮，益力多 → 黄篮，木块 → 红篮（随后双臂回零）。",
            "highlight_en": "9× semantic reroute + 16× high-clearance handoff + 10× natural-home retract executed locally at 0.94 ms guard latency.",
            "highlight_zh": "9 次语义改道 + 16 次高位净空跨臂交接 + 10 次自然回撤全部以 0.94 ms 守卫延迟本地完成。",
            "rim_z_m": 0.11,
        },
    )
    build_real_trace(
        "real_r2_ruleB_reroute",
        "real_classify_objects_review_then_execute_20261215_181323",
        {
            "task_en": "Real Task R2 · 3-Rule Semantic Sort (Rule B, Layout L4)",
            "task_zh": "真机任务 R2 · 三篮三规则语义分拣（规则 B，布局 L4）",
            "instruction_en": "Rule B: Carton → Red, Bottle → Blue, Block → Yellow (swaps carton & bottle vs. Rule A).",
            "instruction_zh": "规则 B：酸奶盒 → 红篮，益力多 → 蓝篮，木块 → 黄篮（互换盒与瓶的目标篮）。",
            "highlight_en": "5× sk_r2_reroute_to_target_basket_v2 intercepts smooth Rule-A habit slips invisible to latent visual monitors.",
            "highlight_zh": "5 次本地语义改道精准拦截视觉潜空间监控无法察觉的规则 A 习惯错投。",
            "rim_z_m": 0.11,
        },
    )
    build_sim_trace(
        "sim_bottles_s2",
        ALGO_EXP / "paper_full_20261206/02_main_9groups_v4/shard_F_v4_pb/F/put_bottles_into_dustbin/seed_2",
        {
            "task_en": "RoboDojo Sim · Put Bottles into Dustbin (seed 2)",
            "task_zh": "RoboDojo 仿真 · 高筒投瓶（seed 2）",
            "instruction_en": "Pick up both bottles and drop them cleanly into the blue dustbin.",
            "instruction_zh": "双臂抓取两个瓶子并稳妥投入蓝色垃圾桶。",
            "highlight_en": "4× local Tier-2 rim-clearance lifts (+2.5 cm) resolve low-rim crossings with only 5 total LLM calls (vs. 61 for Oracle B).",
            "highlight_zh": "4 次本地 Tier-2 桶沿抬升（+2.5 cm）零 LLM 化解撞沿风险，全局仅 5 次 LLM 调用（Oracle B 需 61 次）。",
            "rim_z_m": 0.975,
        },
    )


if __name__ == "__main__":
    main()
