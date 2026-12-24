#!/usr/bin/env python3
"""
build_traces.py — Build lightweight interactive multi-view trace packages from real
GuardCompile records.jsonl + 3-camera frames (Head + Left Wrist + Right Wrist).

Includes:
  - Sim Cover Blocks (seed 4, 16× local working-memory uncover skills)
  - Sim General Pickup (seed 4, 10× local open-vocab pre-grasp + lift skills)
  - Sim Put Bottles (seed 2, 4× rim-clearance lifts)
  - Real R1 L3 & L4, Real R2 Rule B & Rule C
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
REPLAY_ROOT = SITE_ROOT / "work/sim_replays"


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
    out_json = SITE_ROOT / "data/traces" / f"{trace_id}.json"
    dec_dir = GZH_ROOT / "piper/logs/decisions" / session_name
    pip_dir = GZH_ROOT / "piper/logs/pipeline" / session_name
    rp = dec_dir / "records.jsonl"
    if not rp.exists():
        print(f"[WARN] Missing {rp}")
        return

    recs = [json.loads(l) for l in open(rp, encoding="utf-8") if l.strip()]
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
        if (r.get("trigger") or {}).get("teacher_called"):
            llm_cum += 1
        if (r.get("final_decision") or {}).get("skill_id"):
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

        guards = r.get("guards") or {}
        fd = r.get("final_decision") or {}
        trig = r.get("trigger") or {}
        g_lat = guards.get("latency_ms")
        segments.append({
            "seg": idx,
            "tier": tier,
            "tier_label": tier_label,
            "guard_outcome": (guards.get("outcome") or {}).get("status", "ok"),
            "guard_intent": (guards.get("intent") or {}).get("status", "aligned"),
            "guard_ms": round(float(g_lat), 2) if isinstance(g_lat, (int, float)) else None,
            "trigger_reason": trig.get("reason", "none"),
            "teacher_called": bool(trig.get("teacher_called")),
            "mode": fd.get("mode", "student"),
            "steps": fd.get("steps", 15),
            "skill_id": fd.get("skill_id"),
            "skill_params": fd.get("skill_params"),
            "llm_cum": llm_cum,
            "skill_cum": skill_cum,
            "head": head_rel,
            "lw": lw_rel,
            "rw": rw_rel,
        })

    ribbon = [{"seg": i, "tier": classify_tier(r)[0], "skill": (r.get("final_decision") or {}).get("skill_id")} for i, r in enumerate(recs)]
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
    out_json.parent.mkdir(parents=True, exist_ok=True)
    json.dump(payload, open(out_json, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"[OK] Built real trace {trace_id}: {len(segments)}/{n} frames, calls={llm_cum}, skills={skill_cum}")


def build_sim_trace(trace_id: str, ep_dir: Path, meta: dict[str, Any], mp4_override: Path | None = None, max_frames: int = 28) -> None:
    rp = ep_dir / "records.jsonl"
    mp4 = mp4_override or (ep_dir / "robodojo_native/sensors.mp4")
    if not (rp.exists() and mp4.exists()):
        print(f"[WARN] Missing sim trace inputs: rp={rp.exists()} mp4={mp4.exists()} ({mp4})")
        return

    recs = [json.loads(l) for l in open(rp, encoding="utf-8") if l.strip()]
    n = len(recs)
    out_img_dir = SITE_ROOT / "media/traces" / trace_id
    out_img_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir = SITE_ROOT / "work/sim_trace_frames" / trace_id
    tmp_dir.mkdir(parents=True, exist_ok=True)

    dur = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(mp4)
    ]).decode().strip())

    keep = set()
    for i, r in enumerate(recs):
        t, _ = classify_tier(r)
        if t != "fast" or i in (0, n - 1):
            keep.add(i)
    if len(keep) > max_frames:
        # Subsample evenly while preserving first, last, and diverse tier2/tier3
        keep_sorted = sorted(keep)
        idxs = [keep_sorted[int(round(j * (len(keep_sorted) - 1) / (max_frames - 1)))] for j in range(max_frames)]
        selected = sorted(set(idxs))
    else:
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
            w, h = im.size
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
        segments.append({
            "seg": idx,
            "tier": tier,
            "tier_label": tier_label,
            "guard_outcome": (guards.get("outcome") or {}).get("status", "ok"),
            "guard_intent": (guards.get("intent") or {}).get("status", "aligned"),
            "guard_ms": round(float(guards.get("latency_ms", 1.36)), 2),
            "trigger_reason": trig.get("reason", "none"),
            "teacher_called": bool(trig.get("teacher_called")),
            "mode": fd.get("mode", "student"),
            "steps": fd.get("steps", 15),
            "skill_id": fd.get("skill_id"),
            "skill_params": fd.get("skill_params"),
            "llm_cum": llm_cum,
            "skill_cum": skill_cum,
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
    # New 4-Task L4 Simulation Traces (Cover Blocks + General Pickup!)
    build_sim_trace(
        "sim_cover_blocks_s4",
        ALGO_EXP / "v8_4task_63_20261220/03_eval_n60_robodojo.v8_m4/F/cover_blocks/seed_4",
        {
            "task_en": "RoboDojo Sim · Cover Blocks Working Memory (seed 4 · L4)",
            "task_zh": "RoboDojo 仿真 · 跨段工作记忆颜色揭盖（seed 4 · L4）",
            "instruction_en": "Remember block colors before bowls cover them, then uncover blocks in the instructed color order.",
            "instruction_zh": "在碗扣住木块前记忆颜色与位置，随后按指令颜色顺序依次揭盖。",
            "highlight_en": "16× local working-memory skills track block-to-bowl assignments from segment 0 (4 calls, 53.3% task SR vs. 0% Uncertainty D).",
            "highlight_zh": "16 次本地工作记忆技能从第 0 段起全程追踪木块位置（仅 4 次调用，任务成功率 53.3% vs D 组 0%）。",
        },
        mp4_override=REPLAY_ROOT / "cover_blocks_F_s4/sensors.mp4",
    )
    build_sim_trace(
        "sim_general_pickup_s4",
        ALGO_EXP / "v8_4task_63_20261220/03_eval_n60_robodojo.L4/F/general_pickup/seed_4",
        {
            "task_en": "RoboDojo Sim · General Pickup Open-Vocab (seed 4 · L4 Listing 1)",
            "task_zh": "RoboDojo 仿真 · 开放词表目标抓取（seed 4 · L4 Listing 1）",
            "instruction_en": "Ground the open-vocabulary target phrase, steer into the pre-grasp basin, and lift cleanly by 10 cm.",
            "instruction_zh": "解析开放词表目标短语，引导夹爪进入预抓取盆地并垂直抬升 10 cm。",
            "highlight_en": "10× local pre-grasp & vertical-lift skills from Listing 1 resolve open-vocab grounding with just 1 LLM call (53.3% vs. 20.0% Pure π0.5).",
            "highlight_zh": "论文 Listing 1 编译包触发 10 次本地预抓取与垂直抬升，仅 1 次 LLM 调用即成功（53.3% vs 纯 π0.5 20.0%）。",
        },
        mp4_override=REPLAY_ROOT / "general_pickup_F_s4/sensors.mp4",
    )
    build_sim_trace(
        "sim_bottles_s2",
        ALGO_EXP / "paper_full_20261206/02_main_9groups_v4/shard_F_v4_pb/F/put_bottles_into_dustbin/seed_2",
        {
            "task_en": "RoboDojo Sim · Put Bottles into Dustbin (seed 2 · 100% Task SR)",
            "task_zh": "RoboDojo 仿真 · 高筒投瓶（seed 2 · 任务 100% 成功）",
            "instruction_en": "Pick up both bottles and drop them cleanly into the blue dustbin.",
            "instruction_zh": "双臂抓取两个瓶子并稳妥投入蓝色垃圾桶。",
            "highlight_en": "4× local Tier-2 rim-clearance lifts (+2.5 cm) preserve 100% (15/15) task success with zero over-supervision.",
            "highlight_zh": "4 次本地 Tier-2 桶沿抬升（+2.5 cm）保持 100%（15/15）成功率且零过度微操。",
        },
    )
    # Real-Robot Traces (incl. Zero-LLM Mode C)
    build_real_trace(
        "real_r1_modeC_L1",
        "real_bottles_into_bin_review_then_execute_20261224_100541",
        {
            "task_en": "Real Task R1 · Zero-LLM Mode C (Layout L1 · L_r3 · 0 Calls)",
            "task_zh": "真机任务 R1 · 零 LLM 模式 C（布局 L1 · L_r3 · 0 调用）",
            "instruction_en": "Place both bottles cleanly into the 16 cm-rim bin with zero LLM calls (standalone compiled L_r3).",
            "instruction_zh": "零 LLM 调用独立运行编译库 L_r3，双臂将两个瓶子稳妥投入 16 cm 高筒垃圾桶。",
            "highlight_en": "Strict 0 LLM calls across all 27 segments (68.2 s, 0.57 ms logic): 1× sk_nudge_into_bin + 2× sk_rim_clearance_lift_v2 resolve both bottles cleanly.",
            "highlight_zh": "全程 27 段严格 0 次 LLM 调用（68.2 秒，0.57 ms 逻辑耗时）：本地触发 1 次居中推入 + 2 次桶沿抬升完美收官。",
        },
    )
    build_real_trace(
        "real_r1_L3_nudge",
        "real_bottles_into_bin_review_then_execute_20261213_173534",
        {
            "task_en": "Real Task R1 · Geometric Bin-Drop (Layout L3 · L_r3)",
            "task_zh": "真机任务 R1 · 高筒投瓶（布局 L3 · L_r3）",
            "instruction_en": "Place both bottles cleanly into the 16 cm-rim bin using dual arms.",
            "instruction_zh": "双臂将两个瓶子稳妥投入 16 cm 高筒垃圾桶。",
            "highlight_en": "All 3 baselines (A/G/E) fail on L3; GuardCompile fires sk_nudge_into_bin twice locally (0 LLM, 0.59 ms) for 100%.",
            "highlight_zh": "A/G/E 三基线在 L3 全败；GuardCompile 以 0.59 ms 本地触发两次 sk_nudge_into_bin 实现 100% 救回。",
        },
    )
    build_real_trace(
        "real_r2_ruleC_reroute",
        "real_classify_objects_review_then_execute_20261215_182948",
        {
            "task_en": "Real Task R2 · 3-Rule Semantic Sort (Rule C, Layout L3 · L_c3)",
            "task_zh": "真机任务 R2 · 三篮三规则语义分拣（规则 C，布局 L3 · L_c3）",
            "instruction_en": "Rule C: Carton → Blue, Bottle → Yellow, Block → Red (then return home).",
            "instruction_zh": "规则 C：酸奶盒 → 蓝篮，益力多 → 黄篮，木块 → 红篮（随后双臂回零）。",
            "highlight_en": "9× semantic reroute + 16× high-clearance handoff + 10× retract executed locally at 0.94 ms guard logic time.",
            "highlight_zh": "9 次语义改道 + 16 次高位净空跨臂交接 + 10 次回撤全部以 0.94 ms 守卫耗时本地完成。",
        },
    )
    build_real_trace(
        "real_r2_ruleB_reroute",
        "real_classify_objects_review_then_execute_20261215_181323",
        {
            "task_en": "Real Task R2 · 3-Rule Semantic Sort (Rule B, Layout L4 · L_c3)",
            "task_zh": "真机任务 R2 · 三篮三规则语义分拣（规则 B，布局 L4 · L_c3）",
            "instruction_en": "Rule B: Carton → Red, Bottle → Blue, Block → Yellow (swaps carton & bottle vs. Rule A).",
            "instruction_zh": "规则 B：酸奶盒 → 红篮，益力多 → 蓝篮，木块 → 黄篮（互换盒与瓶的目标篮）。",
            "highlight_en": "5× local semantic reroutes intercept smooth Rule-A habit slips invisible to latent visual monitors.",
            "highlight_zh": "5 次本地语义改道精准拦截潜空间视觉监控无法察觉的规则 A 习惯错投。",
        },
    )


if __name__ == "__main__":
    main()
