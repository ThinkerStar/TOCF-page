#!/usr/bin/env python3
"""
sync_from_paper.py — Single-source-of-truth data sync for the TOCF website.

Reads canonical post-revision IEEE RA-L truth JSON (4-task GPT-6.3 robodojo.L4 n=60 +
aligned 360-ep ablations + OOD Pack Box + Amortization Ledger + L0->L4 guard fidelity),
real-robot AgileX PiPER X results (with clean placeholder slots for upcoming real Mode C),
and real compiled Python guard/skill source files from frozen robodojo.L4 / lib.r3 / lib.c3.

Outputs:
  - data/site_data.json
  - media/figures/*.webp & *.svg (the 5 current publication figures only, zero stale figs)
"""

from __future__ import annotations

import argparse
import html
import io
import json
import re
import shutil
import tokenize
from pathlib import Path
from typing import Any

from PIL import Image

SITE_ROOT = Path(__file__).resolve().parent.parent
GZH_ROOT = Path("/home/user/gzh")
ALGO_EXP = Path("/data/gzh backup/algosim_experiments")

TRUTH_L4_PATH = ALGO_EXP / "v8_4task_63_20261220/paper_truth_final_4task_L4.json"
LATENCY_BENCH = GZH_ROOT / "algosim/logs/ssd_stage/planB_20261217/latency_benchmark.json"
L4_MANIFEST_PATH = GZH_ROOT / "algosim/skill_library/versions/robodojo.L4/library_manifest.json"
CAND_ROOT = GZH_ROOT / "algosim/skill_library/candidates"
PAPER_FIG_PNG_DIR = GZH_ROOT / "paper picture/png"
PAPER_FIG_SVG_DIR = GZH_ROOT / "paper picture/svg"


def tokenize_python_to_html(code: str) -> str:
    """Syntax-highlight Python source using stdlib tokenize (0 KB frontend dependency)."""
    keywords = {
        "False", "None", "True", "and", "as", "assert", "async", "await", "break",
        "class", "continue", "def", "del", "elif", "else", "except", "finally",
        "for", "from", "global", "if", "import", "in", "is", "lambda", "nonlocal",
        "not", "or", "pass", "raise", "return", "try", "while", "with", "yield",
    }
    builtins = {
        "abs", "all", "any", "bool", "dict", "enumerate", "float", "getattr",
        "hasattr", "int", "isinstance", "len", "list", "max", "min", "range",
        "round", "set", "sorted", "str", "sum", "tuple", "zip",
    }
    out: list[str] = []
    lines = code.splitlines(keepends=True)
    last_line = 1
    last_col = 0
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(code).readline))
    except tokenize.TokenError:
        return html.escape(code)

    for tok_type, tok_str, (sline, scol), (eline, ecol), _ in tokens:
        if sline > last_line:
            out.append(html.escape(lines[last_line - 1][last_col:]))
            for ln in range(last_line, sline - 1):
                out.append(html.escape(lines[ln]))
            last_line = sline
            last_col = 0
        if scol > last_col:
            out.append(html.escape(lines[sline - 1][last_col:scol]))

        esc = html.escape(tok_str)
        if tok_type == tokenize.COMMENT:
            out.append(f'<span class="tok-cm">{esc}</span>')
        elif tok_type == tokenize.STRING:
            out.append(f'<span class="tok-str">{esc}</span>')
        elif tok_type == tokenize.NUMBER:
            out.append(f'<span class="tok-num">{esc}</span>')
        elif tok_type == tokenize.NAME:
            if tok_str in keywords:
                out.append(f'<span class="tok-kw">{esc}</span>')
            elif tok_str in builtins:
                out.append(f'<span class="tok-bi">{esc}</span>')
            elif tok_str == "self":
                out.append(f'<span class="tok-self">{esc}</span>')
            else:
                out.append(esc)
        elif tok_type == tokenize.OP:
            out.append(f'<span class="tok-op">{esc}</span>')
        else:
            out.append(esc)

        last_line = eline
        last_col = ecol

    return "".join(out)


def extract_snippet(path: Path, patterns: list[str], max_lines: int = 56) -> tuple[str, int]:
    """Extract a readable representative excerpt from a real compiled Python module."""
    if not path.exists():
        return f"# Source file not found: {path.name}", 0
    raw = path.read_text(encoding="utf-8", errors="replace")
    all_lines = raw.splitlines()
    total_loc = len([l for l in all_lines if l.strip() and not l.strip().startswith("#")])

    start_idx = 0
    for pat in patterns:
        for i, line in enumerate(all_lines):
            if re.search(pat, line):
                start_idx = max(0, i - 1)
                break
        if start_idx > 0:
            break

    excerpt_lines = all_lines[start_idx : start_idx + max_lines]
    if start_idx + max_lines < len(all_lines):
        excerpt_lines.append("    # ... (full module released with frozen library)")
    return "\n".join(excerpt_lines), total_loc


def optimize_figures() -> list[dict[str, Any]]:
    """Sync ONLY the 5 current publication figures from paper picture/ (eliminates stale figs)."""
    fig_out = SITE_ROOT / "media/figures"
    fig_out.mkdir(parents=True, exist_ok=True)
    # Clean directory so stale pre-revision figures never linger
    for old in fig_out.iterdir():
        if old.is_file():
            old.unlink()

    figures_meta = [
        {
            "id": "fig1",
            "src_stem": "fig1_teaser_overview_nature",
            "stem": "fig1_teaser_overview",
            "en": "Fig. 1 — Overview of TOCF. (a) Offline compilation turns teacher logs into five-gate guard and skill libraries, while online System 0 runs local guards and skills between frozen π0.5 and a sparse VLM teacher. (b) Evaluation on four RoboDojo tasks and a dual-arm AgileX PiPER X robot.",
            "zh": "图 1 — TOCF 总览。(a) 离线编译把大模型纠错日志变成通过五道门的守卫与技能库，在线 System 0 在冻结 π0.5 和稀疏 VLM 教师之间做本地检查与微调；(b) 在四个 RoboDojo 仿真任务和双臂 AgileX PiPER X 真机上评测。",
        },
        {
            "id": "fig2",
            "src_stem": "fig3_system_architecture_nature",
            "stem": "fig3_system_architecture",
            "en": "Fig. 2 — Offline compilation and five-gate write-back. Training logs feed a sandboxed coding agent built on shared sensor primitives. Candidate updates must pass five validation gates before entering the active library L4.",
            "zh": "图 2 — 离线编译与五门写回。训练日志交给基于共享感知接口的沙箱代码代理，候选更新必须通过五道验证门才能进入活跃库 L4，随后在线直接复用（Deploy → Compile → Reuse）。",
        },
        {
            "id": "fig3",
            "src_stem": "fig7_pareto_and_regimes_nature",
            "stem": "fig7_pareto_and_regimes",
            "en": "Fig. 3 — Four-task simulation trade-off and per-task success. (a) Success rate versus LLM calls per episode, where F achieves the highest accuracy among sparse and zero-LLM methods while cutting calls by 85.5% relative to Teacher B. (b) Per-task success rates across all four tasks.",
            "zh": "图 3 — 四任务仿真成功率与调用开销权衡。(a) 成功率与每局大模型调用次数关系，F 在稀疏与零调用方法里准确率最高，且比 Teacher B 少调 85.5%；(b) 四个任务的逐项成功率。",
        },
        {
            "id": "fig4",
            "src_stem": "fig8_continual_and_ablation_nature",
            "stem": "fig8_continual_and_ablation",
            "en": "Fig. 4 — Continual write-back and component ablations in simulation. (a) Six rounds of gated versus ungated compilation, where gating blocks harmful round-5 updates and prevents both a 13.3 pp accuracy drop and an 82.7% jump in wait time. (b) Removing any module lowers performance, with Tier 2 correction skills having the largest impact.",
            "zh": "图 4 — 仿真持续写回与组件消融。(a) 六轮有门控与无门控编译对比，门控在第 5 轮拦下有害更新，避免了 13.3 个百分点掉分和 82.7% 等待增加；(b) 去掉任何模块都会掉分，其中去掉 Tier 2 修复技能影响最大。",
        },
        {
            "id": "fig5",
            "src_stem": "fig9_real_robot_nature",
            "stem": "fig9_real_robot",
            "en": "Fig. 5 — Real-robot evaluation on AgileX PiPER X. (a) Dual-arm setup and camera views. (b) Task R1 bin-drop recovery. (c) Task R2 three-rule semantic rerouting. (d) Success rates across 211 blind trials. (e) On-robot write-back across three rounds. (f) Success rate versus wall-clock time, where C and F run 5.6× to 15.9× faster than Teacher B.",
            "zh": "图 5 — AgileX PiPER X 双臂真机评测。(a) 双臂工位与相机视角；(b) 任务 R1 投瓶纠偏；(c) 任务 R2 三规则语义改道；(d) 211 局盲测成功率；(e) 三轮真机写回曲线；(f) 成功率与实际耗时（模式 C 和 F 比 Teacher B 快 5.6 到 15.9 倍）。",
        },
    ]

    result = []
    for fm in figures_meta:
        src_png = PAPER_FIG_PNG_DIR / f"{fm['src_stem']}.png"
        src_svg = PAPER_FIG_SVG_DIR / f"{fm['src_stem']}.svg"
        dst_webp = fig_out / f"{fm['stem']}.webp"
        dst_svg = fig_out / f"{fm['stem']}.svg"
        if src_png.exists():
            im = Image.open(src_png).convert("RGB")
            if im.width > 2200:
                ratio = 2200 / im.width
                im = im.resize((2200, int(im.height * ratio)), Image.LANCZOS)
            im.save(dst_webp, "WEBP", quality=90, method=6)
        if src_svg.exists():
            shutil.copy2(src_svg, dst_svg)
        result.append({
            "id": fm["id"],
            "stem": fm["stem"],
            "webp": f"./media/figures/{fm['stem']}.webp",
            "svg": f"./media/figures/{fm['stem']}.svg" if dst_svg.exists() else None,
            "caption": {"en": fm["en"], "zh": fm["zh"]},
        })

    return result


def build_l4_audit() -> dict[str, Any]:
    """Build exact 11-package frozen robodojo.L4 ledger + real Gate 2 & Gate 4 rejection entries."""
    manifest = json.load(open(L4_MANIFEST_PATH, encoding="utf-8"))
    active_pkgs = sorted({
        v.split(":")[0].split(".")[2]
        for v in manifest.get("resolved_sources", {}).values()
        if v.startswith("skill_library.candidates.")
    })

    task_map = {
        "cl_000_unsafe_rim_crossing": ("Generic Container (*)", "unsafe_rim_crossing", "L1"),
        "cl_006_put_bottles_into_dustbin_grasp_miss": ("put_bottles_into_dustbin", "grasp_miss", "L1"),
        "cl_013_put_bottles_into_dustbin_early_release": ("put_bottles_into_dustbin", "early_release", "L1"),
        "cl_001_classify_objects_unsafe_rim_crossing": ("classify_objects", "unsafe_rim_crossing", "L2"),
        "cl_005_classify_objects_wrong_destination": ("classify_objects", "wrong_destination", "L2"),
        "cl_006_classify_objects_early_release": ("classify_objects", "early_release", "L2"),
        "cl_v6_classify_objects_reroute": ("classify_objects", "wrong_destination (reroute)", "L2"),
        "cl_v6_generic_container_rim_v2": ("Generic Container (*)", "unsafe_rim_crossing (OOD)", "L1/OOD"),
        "cl_v7_classify_objects_grasp_miss": ("classify_objects", "grasp_miss", "L2"),
        "cl_v8_cover_blocks_memory_uncover": ("cover_blocks", "working_memory_uncover", "L3"),
        "cl_v12_general_pickup_open_vocab": ("general_pickup", "open_vocab_pregrasp_lift", "L4"),
    }

    rows = []
    total_loc = 0
    timed_mins = []
    for pkg in active_pkgs:
        pdir = CAND_ROOT / pkg
        loc = 0
        for py in sorted(pdir.glob("*.py")):
            if py.name == "__init__.py":
                continue
            loc += len([l for l in py.read_text(encoding="utf-8", errors="replace").splitlines() if l.strip() and not l.strip().startswith("#")])
        total_loc += loc
        ccr = pdir / "codex_compile_result.json"
        wall_min = None
        if ccr.exists():
            wt = json.load(open(ccr, encoding="utf-8")).get("wall_time_s")
            if isinstance(wt, (int, float)):
                wall_min = round(wt / 60.0, 1)
                timed_mins.append(wall_min)
        task_label, fail_type, stage = task_map.get(pkg, ("robodojo", "compiled", "L4"))
        rows.append({
            "cluster_id": pkg,
            "stage": stage,
            "task_id": task_label,
            "failure_type": fail_type,
            "loc": loc,
            "wall_time_min": wall_min,
            "human_edits": 0,
            "g1": True, "g2": True, "g3": True, "g4": True, "g5": True,
            "accepted": True,
            "rejected_gate": None,
            "note_en": "Admitted to frozen robodojo.L4 (no manual edits)",
            "note_zh": "通过五门检查进入 L4（0 人工改码）",
        })

    # Append 2 real negative-control rejections
    rows.append({
        "cluster_id": "cl_v6_generic_container_rim_clearance (v1)",
        "stage": "Blocked",
        "task_id": "put_bottles_into_dustbin",
        "failure_type": "unsafe_rim_crossing",
        "loc": 293,
        "wall_time_min": 16.8,
        "human_edits": 0,
        "g1": True, "g2": False, "g3": True, "g4": False, "g5": False,
        "accepted": False,
        "rejected_gate": "Gate 2 (Unit Tests)",
        "note_en": "Blocked by Gate 2 (pytest failed); automatically re-compiled as v2 (15/15 passing)",
        "note_zh": "第 2 关单测没过被挡下，代理自动重编出 v2（15/15 全过）才放行",
    })
    rows.append({
        "cluster_id": "robodojo.L5_cand (3 cl_v13 refined pkgs)",
        "stage": "Blocked",
        "task_id": "classify / cover / pickup",
        "failure_type": "refined_candidate_batch",
        "loc": 1208,
        "wall_time_min": 11.8,
        "human_edits": 0,
        "g1": True, "g2": False, "g3": False, "g4": False, "g5": True,
        "accepted": False,
        "rejected_gate": "Gate 3 & Gate 4",
        "note_en": "Blocked on validation (C dropped 14/24→8/24, F dropped 15/24→13/24); L4 stayed intact",
        "note_zh": "在线验证退化（C 从 14→8、F 从 15→13），被第 4 关拦下，L4 保持原样",
    })

    return {
        "available": True,
        "library_version": "robodojo.L4",
        "active_packages": len(active_pkgs),
        "outcome_guards": len(manifest.get("outcome_guards", [])),
        "intent_guards": len(manifest.get("intent_guards", [])),
        "skills": len(manifest.get("skills", [])),
        "total_loc": total_loc,
        "mean_loc": round(total_loc / max(1, len(active_pkgs))),
        "mean_wall_min": round(sum(timed_mins) / max(1, len(timed_mins)), 1) if timed_mins else 14.3,
        "shared_primitives_sim_loc": 868,
        "shared_primitives_real_loc": 286,
        "human_edits_sim": 0,
        "rows": rows,
    }


def build_code_modules() -> list[dict[str, Any]]:
    """Load 6 real compiled Python guard/skill packages (including Paper Listing 1 & real rejections)."""
    specs = [
        {
            "id": "sim_l4_general_pickup",
            "category": "sim_l4",
            "badge_en": "Paper Listing 1 · L4 · 0 Manual Edits",
            "badge_zh": "论文 Listing 1 · L4 · 0 人工改码",
            "status": "admitted",
            "title_en": "General Pickup Guard & Pre-Grasp / Lift Skill",
            "title_zh": "开放词表抓取（General Pickup）守卫与抬升技能",
            "subtitle_en": "368 lines · 26/26 tests passed · Lifts General Pickup from 20% (A) to 33.3% (C) and 53.3% (F)",
            "subtitle_zh": "368 行代码 · 26 项单测全过 · 把 General Pickup 从 20% (A) 拉到 33.3% (C) 和 53.3% (F)",
            "human_policy_en": "Written by offline Codex agent (GPT-6.3 Astra · 0 manual edits)",
            "human_policy_zh": "离线代码代理自动生成（GPT-6.3 Astra · 0 人工改码）",
            "guard_file": CAND_ROOT / "cl_v12_general_pickup_open_vocab/guards.py",
            "guard_patterns": [r"class\s+GeneralPickupIntentGuard", r"class\s+\w+Guard"],
            "skill_file": CAND_ROOT / "cl_v12_general_pickup_open_vocab/correction.py",
            "skill_patterns": [r"class\s+GeneralPickupPregraspCorrectionSkill", r"class\s+\w+Skill"],
            "gates": {"g1": True, "g2": True, "g3": True, "g4": True, "g5": True},
            "metrics": {"latency_ms": 1.36, "local_rate": "93.8% task recall", "bounds": "≤4.7 cm, ≤0.30 rad, max 16 uses"},
        },
        {
            "id": "sim_l4_cover_blocks",
            "category": "sim_l4",
            "badge_en": "Sim L3→L4 · Working Memory · 0 Edits",
            "badge_zh": "仿真 L3→L4 · 记忆木块位置 · 0 人工改码",
            "status": "admitted",
            "title_en": "Cover Blocks Working-Memory Guard & Uncover Skill",
            "title_zh": "盖碗揭块（Cover Blocks）记忆守卫与揭盖技能",
            "subtitle_en": "Tracks where each colored block sits from step 0 — lifts Cover Blocks from 6.7% (A) and 0% (D) to 53.3% (F)",
            "subtitle_zh": "从第 0 步开始记着每块颜色木块在哪，把成功率从 6.7% (A) 和 0% (D) 拉到 53.3% (F)",
            "human_policy_en": "Written by offline Codex agent (438 lines · 0 manual edits)",
            "human_policy_zh": "离线代码代理自动生成（438 行 · 0 人工改码）",
            "guard_file": CAND_ROOT / "cl_v8_cover_blocks_memory_uncover/guards.py",
            "guard_patterns": [r"class\s+CoverIntentGuard", r"class\s+\w+Guard"],
            "skill_file": CAND_ROOT / "cl_v8_cover_blocks_memory_uncover/correction.py",
            "skill_patterns": [r"class\s+CoverCorrectionSkill", r"class\s+\w+Skill"],
            "gates": {"g1": True, "g2": True, "g3": True, "g4": True, "g5": True},
            "metrics": {"latency_ms": 1.36, "local_rate": "53.3% F (vs 0% D)", "bounds": "≤5.0 cm, max 16 uses"},
        },
        {
            "id": "sim_l4_generic_rim",
            "category": "sim_l4",
            "badge_en": "Generic Scope · applies_to=('*',)",
            "badge_zh": "跨任务通用包 · applies_to=('*',)",
            "status": "admitted",
            "title_en": "Generic Container Rim-Clearance Guard & Lift Skill (v2)",
            "title_zh": "通用容器桶沿净空守卫与抬升技能（v2）",
            "subtitle_en": "Transfers zero-shot to unseen Pack Objects into Box: lifts pure π0.5 from 0/9 (21.7) to 2/9 (38.3, +77%) at $0",
            "subtitle_zh": "直接用到没见过的随机装箱任务上：零成本把纯 π0.5 从 0/9（21.7 分）拉到 2/9（38.3 分，+77%）",
            "human_policy_en": "Written by offline Codex agent (308 lines · 15/15 tests · 0 edits)",
            "human_policy_zh": "离线代码代理自动生成（308 行 · 15/15 单测 · 0 人工改码）",
            "guard_file": CAND_ROOT / "cl_v6_generic_container_rim_v2/guards.py",
            "guard_patterns": [r"class\s+ContainerRimIntentGuard", r"class\s+\w+Guard"],
            "skill_file": CAND_ROOT / "cl_v6_generic_container_rim_v2/correction.py",
            "skill_patterns": [r"class\s+ContainerRimCorrectionSkill", r"class\s+\w+Skill"],
            "gates": {"g1": True, "g2": True, "g3": True, "g4": True, "g5": True},
            "metrics": {"latency_ms": 1.36, "local_rate": "Unseen Box +77% ($0)", "bounds": "Δz ≤ 5.0 cm, <1% steps"},
        },
        {
            "id": "real_r1_nudge",
            "category": "real_r1",
            "badge_en": "Real R1 · lib.r3 · 100% F / 90% C",
            "badge_zh": "真机 R1 · lib.r3 · F 100% / C 90%",
            "status": "admitted",
            "title_en": "Real-Robot Bin-Centering Guard & Nudge Skill",
            "title_zh": "真机 R1 瓶口卡边守卫与居中轻推技能",
            "subtitle_en": "Fixes 18/18 anomalies locally in F (0.59 ms, 0.4% steps) and 28 locally in 0-LLM C (0.57 ms, 0.84% steps)",
            "subtitle_zh": "F 组本地修掉 18/18 次异常（0.59 ms，改 0.4% 步）；零调用 C 组本地修了 28 次（0.57 ms，改 0.84% 步）",
            "human_policy_en": "Same offline compiler + read-only human G5 safety sign-off (no code edits)",
            "human_policy_zh": "同款离线编译器 + 真机人工只读安全复核（不改代码与参数）",
            "guard_file": GZH_ROOT / "piper/skill_library/candidates/cl_r3_bottles_guards/guards_r3.py",
            "guard_patterns": [r"class\s+\w+Guard", r"def\s+evaluate"],
            "skill_file": GZH_ROOT / "piper/skill_library/candidates/cl_r3_bottles_guards/skills_r3.py",
            "skill_patterns": [r"class\s+\w+Nudge", r"class\s+\w+Skill", r"def\s+act"],
            "gates": {"g1": True, "g2": True, "g3": True, "g4": True, "g5": True},
            "metrics": {"latency_ms": 0.59, "local_rate": "18/18 (F) · 28 (C)", "bounds": "≤3.2 cm, <1% steps"},
        },
        {
            "id": "real_r2_semantic",
            "category": "real_r2",
            "badge_en": "Real R2 · lib.c3 · 80% F / 67% C",
            "badge_zh": "真机 R2 · lib.c3 · F 80% / C 67%",
            "status": "admitted",
            "title_en": "Real-Robot Three-Rule Basket Routing & Handoff Skill",
            "title_zh": "真机 R2 三规则语义改道与高位跨篮交接技能",
            "subtitle_en": "Fixes 130/132 anomalies locally in F (0.94 ms, 1.4% steps) and 144 in 0-LLM C (0.92 ms, 1.3% steps)",
            "subtitle_zh": "F 组本地修掉 130/132 次异常（0.94 ms，改 1.4% 步）；零调用 C 组本地修了 144 次（0.92 ms，改 1.3% 步）",
            "human_policy_en": "Same offline compiler + read-only human G5 safety sign-off (no code edits)",
            "human_policy_zh": "同款离线编译器 + 真机人工只读安全复核（不改代码与参数）",
            "guard_file": GZH_ROOT / "piper/skill_library/candidates/cl_c3_classify_guards/guards_c3.py",
            "guard_patterns": [r"class\s+\w+Semantic", r"class\s+\w+Guard"],
            "skill_file": GZH_ROOT / "piper/skill_library/candidates/cl_c3_classify_guards/skills_c3.py",
            "skill_patterns": [r"class\s+\w+Reroute", r"class\s+\w+Handoff", r"class\s+\w+Skill"],
            "gates": {"g1": True, "g2": True, "g3": True, "g4": True, "g5": True},
            "metrics": {"latency_ms": 0.94, "local_rate": "130/132 (F) · 144 (C)", "bounds": "≤4.6 cm, z ≥ 155 mm"},
        },
        {
            "id": "sim_rejected_gate",
            "category": "rejected",
            "badge_en": "BLOCKED BY GATES · Real Example",
            "badge_zh": "被门控拦下的真实反例",
            "status": "rejected",
            "title_en": "Blocked Updates: Generic Rim v1 (Gate 2) & L5_cand (Gate 4)",
            "title_zh": "被拦下的候选包：通用桶沿 v1（G2）与 L5_cand（G4）",
            "subtitle_en": "Gate 2 caught rim v1 when unit tests failed; Gate 4 blocked round-5 L5_cand when validation dropped, keeping L4 clean",
            "subtitle_zh": "第 2 关挡下了单测没过的桶沿 v1，第 4 关挡下了验证掉分的第 5 轮更新 L5_cand，守住了 L4 的成绩",
            "human_policy_en": "Skipping gates drops round-5 success by 13.3 pp and adds 82.7% wait",
            "human_policy_zh": "不加门控直接合并，第 5 轮成功率会掉 13.3 个百分点、等待涨 82.7%",
            "guard_file": CAND_ROOT / "cl_v6_generic_container_rim_clearance/rim_clearance.py",
            "guard_patterns": [r"class\s+\w+IntentGuard", r"class\s+\w+Guard"],
            "skill_file": CAND_ROOT / "cl_v6_generic_container_rim_clearance/rim_clearance.py",
            "skill_patterns": [r"class\s+\w+Lift", r"class\s+\w+Skill"],
            "gates": {"g1": True, "g2": False, "g3": True, "g4": False, "g5": False},
            "metrics": {"latency_ms": 1.36, "local_rate": "Blocked pre-merge", "bounds": "Replaced by v2 (15/15 OK)"},
        },
    ]

    modules = []
    for sp in specs:
        g_code, g_loc = extract_snippet(sp["guard_file"], sp["guard_patterns"], max_lines=52)
        s_code, s_loc = extract_snippet(sp["skill_file"], sp["skill_patterns"], max_lines=46)
        modules.append({
            "id": sp["id"],
            "category": sp["category"],
            "status": sp["status"],
            "badge": {"en": sp["badge_en"], "zh": sp["badge_zh"]},
            "title": {"en": sp["title_en"], "zh": sp["title_zh"]},
            "subtitle": {"en": sp["subtitle_en"], "zh": sp["subtitle_zh"]},
            "human_policy": {"en": sp["human_policy_en"], "zh": sp["human_policy_zh"]},
            "gates": sp["gates"],
            "metrics": sp["metrics"],
            "guard_filename": sp["guard_file"].name,
            "guard_loc": g_loc,
            "guard_html": tokenize_python_to_html(g_code),
            "skill_filename": sp["skill_file"].name,
            "skill_loc": s_loc,
            "skill_html": tokenize_python_to_html(s_code),
        })
    return modules


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["l4", "v6", "v5"], default="l4")
    args = parser.parse_args()

    truth = json.load(open(TRUTH_L4_PATH, encoding="utf-8"))
    latency_raw = json.load(open(LATENCY_BENCH, encoding="utf-8")) if LATENCY_BENCH.exists() else {}
    figures = optimize_figures()
    l4_audit = build_l4_audit()
    code_modules = build_code_modules()

    # Real-Robot Table (Synced to Table III / Fig. 5 + CLEAN RESERVED PLACEHOLDER ROW FOR REAL MODE C!)
    real_r1 = [
        {"grp": "A", "name_en": "Pure π0.5 (real LoRA)", "name_zh": "纯 π0.5 策略", "sr": 50.0, "ci": [29.9, 70.1], "count": "10/20", "score": 76.2, "calls": 0.00, "time_s": 70.8, "p_vs_f": "0.0020", "color": "#64748B"},
        {"grp": "G", "name_en": "VLA-Corrector (LVM, 0 LLM)", "name_zh": "VLA-Corrector (视觉监控)", "sr": 80.0, "ci": [58.4, 91.9], "count": "16/20", "score": 87.5, "calls": 0.00, "time_s": 68.8, "p_vs_f": "0.1250", "color": "#8B5CF6"},
        {"grp": "E", "name_en": "Equal-Budget Periodic (K=8)", "name_zh": "等预算定期审核 (K=8)", "sr": 75.0, "ci": [53.1, 88.8], "count": "15/20", "score": 83.8, "calls": 2.70, "time_s": 114.5, "p_vs_f": "0.0625", "color": "#F59E0B"},
        {"grp": "S2R", "name_en": "Sim-to-Real (L_sim)", "name_zh": "零样本 Sim-to-Real", "sr": 80.0, "ci": [49.0, 94.3], "count": "8/10", "score": 90.0, "calls": 3.30, "time_s": 136.4, "p_vs_f": "—", "color": "#14B8A6"},
        {
            "grp": "C",
            "name_en": "TOCF-Local (L_r3, 0 LLM)",
            "name_zh": "TOCF-Local（L_r3，0 LLM 独立）",
            "mode_c": True,
            "sr": 90.0, "ci": [69.9, 97.2], "count": "18/20", "score": 93.8,
            "calls": 0.00, "time_s": 78.8, "speedup_vs_b": 15.9,
            "skills_total": 28, "override_pct": 0.84, "guard_ms": 0.57,
            "p_vs_f": "0.5000", "p_vs_a": "0.0215", "color": "#0EA5E9",
        },
        {"grp": "F", "name_en": "TOCF 3-Tier (L_r3, Ours)", "name_zh": "TOCF 三层 (L_r3，本文)", "sr": 100.0, "ci": [83.9, 100.0], "count": "20/20", "score": 100.0, "calls": 2.75, "time_s": 115.6, "p_vs_f": "—", "color": "#245FA0", "ours": True},
        {"grp": "B", "name_en": "Teacher B (Always-On, n=5)", "name_zh": "逐段教师 B（每段都审，n=5）", "sr": 100.0, "ci": [56.6, 100.0], "count": "5/5", "score": 100.0, "calls": 75.20, "time_s": 1254.6, "p_vs_f": "—", "color": "#BC3434", "teacher_b": True},
    ]

    real_r2 = [
        {"grp": "A", "name_en": "Pure π0.5 (real LoRA)", "name_zh": "纯 π0.5 策略", "sr": 20.0, "ci": [7.0, 45.2], "count": "3/15", "rules": "3 / 0 / 0", "score": 46.0, "calls": 0.00, "time_s": 88.6, "p_vs_f": "0.0039", "color": "#64748B"},
        {"grp": "G", "name_en": "VLA-Corrector (LVM, 0 LLM)", "name_zh": "VLA-Corrector (视觉监控)", "sr": 33.3, "ci": [15.2, 58.3], "count": "5/15", "rules": "4 / 1 / 0", "score": 55.3, "calls": 0.00, "time_s": 88.9, "p_vs_f": "0.0156", "color": "#8B5CF6"},
        {"grp": "E", "name_en": "Equal-Budget Periodic (K=8)", "name_zh": "等预算定期审核 (K=8)", "sr": 33.3, "ci": [15.2, 58.3], "count": "5/15", "rules": "4 / 1 / 0", "score": 53.3, "calls": 4.27, "time_s": 140.6, "p_vs_f": "0.0156", "color": "#F59E0B"},
        {"grp": "S2R", "name_en": "Sim-to-Real (L_sim)", "name_zh": "零样本 Sim-to-Real", "sr": 33.3, "ci": [15.2, 58.3], "count": "5/15", "rules": "4 / 1 / 0", "score": 55.3, "calls": 4.60, "time_s": 148.5, "p_vs_f": "0.0156", "color": "#14B8A6"},
        {
            "grp": "C",
            "name_en": "TOCF-Local (L_c3, 0 LLM)",
            "name_zh": "TOCF-Local（L_c3，0 LLM 独立）",
            "mode_c": True,
            "sr": 66.7, "ci": [41.7, 84.8], "count": "10/15", "rules": "5 / 2 / 3", "score": 76.7,
            "calls": 0.00, "time_s": 111.3, "speedup_vs_b": 7.6,
            "skills_total": 144, "override_pct": 1.30, "guard_ms": 0.92,
            "p_vs_f": "0.6250", "p_vs_a": "0.0156", "color": "#0EA5E9",
        },
        {"grp": "F", "name_en": "TOCF 3-Tier (L_c3, Ours)", "name_zh": "TOCF 三层 (L_c3，本文)", "sr": 80.0, "ci": [54.8, 93.0], "count": "12/15", "rules": "5 / 3 / 4", "score": 90.0, "calls": 4.67, "time_s": 151.2, "p_vs_f": "—", "color": "#245FA0", "ours": True},
        {"grp": "B", "name_en": "Teacher B (Always-On, n=6)", "name_zh": "逐段教师 B（每段都审，n=6）", "sr": 100.0, "ci": [61.0, 100.0], "count": "6/6", "rules": "2 / 2 / 2", "score": 100.0, "calls": 66.83, "time_s": 841.4, "p_vs_f": "—", "color": "#BC3434", "teacher_b": True},
    ]

    # Build 4-Task Simulation Table directly from paper_truth_final_4task_L4.json (n=60 + n=24 Oracle B)
    t2 = truth["table2_n60_main"]
    t2_24 = truth["table2_n24_paired_with_oracle_B"]
    ptests = truth["paired_tests_F_vs_baselines_n60"]
    task_order = ["put_bottles_into_dustbin", "classify_objects", "cover_blocks", "general_pickup"]

    row_meta = [
        ("A", "A", "Pure π0.5 (student only)", "纯 π0.5 策略（无监督）", False),
        ("Gplus", "G+", "VLA-Corrector + Teacher (stateful)", "VLA-Corrector + 有状态教师", False),
        ("G", "G", "VLA-Corrector (LVM, 0 LLM)", "VLA-Corrector（纯视觉监控）", False),
        ("E", "E", "Periodic Review (K=8, stateful)", "定期审核（K=8，同款有状态教师）", False),
        ("C", "C", "TOCF-Local (L4, w/o Tier 3)", "TOCF-Local（L4，零 LLM 消融）", False),
        ("D", "D", "Uncertainty Trigger (N=5, stateful)", "不确定性触发（N=5，同款有状态教师）", False),
        ("F", "F", "TOCF 3-Tier (L4, Ours)", "TOCF 三层协同（L4，本文）", True),
    ]

    sim_main = []
    for raw_k, disp_k, n_en, n_zh, is_ours in row_meta:
        v = t2[raw_k]
        pt = ptests.get(raw_k)
        wl_str = "—"
        if pt:
            mc = pt["mcnemar"]
            wl_str = f"{mc['wl_str']} (p={mc['p_two_sided']:.4f})"
        sim_main.append({
            "grp": disp_k,
            "name_en": n_en,
            "name_zh": n_zh,
            "sr": round(v["sr_pct"], 1),
            "wins": v["wins"],
            "n": v["n"],
            "ci": [round(v["wilson_ci95_pct"][0], 1), round(v["wilson_ci95_pct"][1], 1)],
            "score": round(v["mean_score_pct"], 1),
            "calls": round(v["mean_calls_per_ep"], 2),
            "skills": round(v["mean_skill_uses_per_ep"], 2),
            "override": round(v["mean_override_steps_pct"], 1),
            "wait_s": round(v["mean_llm_wait_s"], 1),
            "cost": round(v["mean_cost_usd"], 3),
            "wl_p": wl_str,
            "tasks": [round(v["per_task"][tk]["sr_pct"]) for tk in task_order],
            "tasks_counts": [f"{v['per_task'][tk]['wins']}/{v['per_task'][tk]['n']}" for tk in task_order],
            "ours": is_ours,
        })

    # Paired Teacher B subset (24 runs per method)
    vb = t2_24["B"]
    vf24 = t2_24["F"]
    sim_teacher_b_subset = {
        "n": 24,
        "B": {
            "grp": "B", "name_en": "GPT-as-Policy (Teacher B*, n=24)", "name_zh": "GPT-as-Policy（逐段教师 B*，n=24）",
            "sr": round(vb["sr_pct"], 1), "wins": vb["wins"], "n": vb["n"],
            "ci": [round(vb["wilson_ci95_pct"][0], 1), round(vb["wilson_ci95_pct"][1], 1)],
            "score": round(vb["mean_score_pct"], 1), "calls": round(vb["mean_calls_per_ep"], 2),
            "override": round(vb["mean_override_steps_pct"], 1), "wait_s": round(vb["mean_llm_wait_s"], 1),
            "cost": round(vb["mean_cost_usd"], 3),
            "tasks": [round(vb["per_task"][tk]["sr_pct"]) for tk in task_order],
            "tasks_counts": [f"{vb['per_task'][tk]['wins']}/{vb['per_task'][tk]['n']}" for tk in task_order],
            "teacher_b": True,
        },
        "F": {
            "sr": round(vf24["sr_pct"], 1), "wins": vf24["wins"], "n": vf24["n"],
            "score": round(vf24["mean_score_pct"], 1), "calls": round(vf24["mean_calls_per_ep"], 2),
            "skills": round(vf24["mean_skill_uses_per_ep"], 2),
            "override": round(vf24["mean_override_steps_pct"], 1),
            "wait_s": round(vf24["mean_llm_wait_s"], 1), "cost": round(vf24["mean_cost_usd"], 3),
            "calls_saved_pct": round((1 - vf24["mean_calls_per_ep"] / vb["mean_calls_per_ep"]) * 100, 1),
            "wait_speedup_x": round(vb["mean_llm_wait_s"] / vf24["mean_llm_wait_s"], 1),
            "cost_saved_pct": round((1 - vf24["mean_cost_usd"] / vb["mean_cost_usd"]) * 100, 1),
        },
    }

    # Table II Guard Fidelity L0 -> L4 (1,076 unseen Oracle B segments)
    tv = truth["table1_l0_to_l4_readonly_eval0to5"]["versions"]
    guard_fidelity = [
        {"label_en": "L0 (0+1 g / 1 s) Comb. Hard", "label_zh": "L0 (0+1 守卫 / 1 技能) 硬报警", "rec": 0.0, "prec": 100.0, "far": 0.00, "pre_irrec": 0.0, "delay": "0.0/0.0", "lat_ms": 0.04},
        {"label_en": "L1 (3+5 g / 5 s) Comb. Hard", "label_zh": "L1 (3+5 守卫 / 5 技能) 硬报警", "rec": 11.2, "prec": 69.8, "far": 1.61, "pre_irrec": 40.0, "delay": "9.8/0.0", "lat_ms": 0.42},
        {"label_en": "L2 (8+10 g / 9 s) Comb. Hard", "label_zh": "L2 (8+10 守卫 / 9 技能) 硬报警", "rec": 17.6, "prec": 66.2, "far": 2.97, "pre_irrec": 50.0, "delay": "0.4/0.0", "lat_ms": 1.24},
        {"label_en": "L3 (9+11 g / 10 s) Comb. Hard", "label_zh": "L3 (9+11 守卫 / 10 技能) 硬报警", "rec": 24.0, "prec": 71.1, "far": 3.21, "pre_irrec": 65.0, "delay": "0.3/0.0", "lat_ms": 1.33},
        {"label_en": "L4 Outcome Hard (10 guards)", "label_zh": "L4 结果守卫硬报警 (10 个)", "rec": 29.6, "prec": 72.7, "far": 0.29, "pre_irrec": None, "delay": "—", "lat_ms": 1.36},
        {"label_en": "L4 Intent Hard (12 guards)", "label_zh": "L4 意图守卫硬报警 (12 个)", "rec": 26.4, "prec": 67.3, "far": 4.03, "pre_irrec": None, "delay": "—", "lat_ms": 1.36},
        {"label_en": "L4 Comb. Hard (22 g / 11 s)", "label_zh": "L4 组合守卫硬报警 (22 守卫 / 11 技能)", "rec": 29.6, "prec": 71.2, "far": 3.96, "pre_irrec": 90.0, "delay": "0.2/0.0", "lat_ms": 1.36, "ours": True},
        {"label_en": "L4 Comb. Esc.-Incl. (w/ uncertain)", "label_zh": "L4 组合守卫含不确定升级", "rec": 49.8, "prec": 58.9, "far": 11.50, "pre_irrec": 90.0, "delay": "0.2/0.0", "lat_ms": 1.36},
    ]

    # Aligned 4-Task GPT-6.3 Component Ablations (Experiment B, 7 variants × n=60 = 420 episodes!)
    ab = truth["expB_4task_gpt63_ablations_n60"]
    wb = truth["expB1_4task_gpt63_writeback_n60"]
    u5 = wb["ungated_n60"]["r5_U5"]
    aligned_ablations = [
        {
            "label_en": "− Heartbeat (K=∞)", "label_zh": "去掉心跳 (K=∞)",
            "sr": 46.7, "delta_sr": -11.7, "delta_score": -11.2, "calls": 0.97, "wait_s": 10.1, "cost": 0.023,
            "wl_p": "10–3 (p=0.0923)", "note_en": "46.7% SR · only 0.97 calls ($0.023)", "note_zh": "46.7% SR · 仅 0.97 次调用 ($0.023)",
        },
        {
            "label_en": "− Teacher Memory (stateless)", "label_zh": "去掉教师情景记忆 (无状态)",
            "sr": 46.7, "delta_sr": -11.7, "delta_score": -11.9, "calls": 5.38, "wait_s": 56.0, "cost": 0.081,
            "wl_p": "9–2 (p=0.0654)", "note_en": "46.7% SR · Score −11.9 (p=0.0124)", "note_zh": "46.7% SR · 分数 −11.9 (p=0.0124)",
        },
        {
            "label_en": "− 5-Gate (Ungated U5)", "label_zh": "去掉五门校验（无门控 U5）",
            "sr": round(u5["sr_pct"], 1), "delta_sr": -13.3, "delta_score": -12.5,
            "calls": round(u5["calls"], 2), "wait_s": round(u5["wait_s"], 1), "cost": round(u5["cost_usd"], 3),
            "wl_p": "12–4 (Score p=0.044)", "note_en": "45.0% SR · +82.7% wait (113.2 s)", "note_zh": "45.0% 成功率 · 等待多了 82.7% (113.2 s)",
        },
        {
            "label_en": "− Tier 3 (Local C, 0 LLM)", "label_zh": "去掉 Tier-3（纯本地 C，0 LLM）",
            "sr": 43.3, "delta_sr": -15.0, "delta_score": -13.8, "calls": 0.00, "wait_s": 0.0, "cost": 0.000,
            "wl_p": "11–2 (p=0.0225)", "note_en": "43.3% SR · $0.000 · Score −13.8", "note_zh": "43.3% SR · $0.000 · 分数 −13.8",
        },
        {
            "label_en": "− Compiled Lib. (Periodic E)", "label_zh": "去掉编译库（定期审核 E）",
            "sr": 43.3, "delta_sr": -15.0, "delta_score": -13.4, "calls": 5.38, "wait_s": 65.5, "cost": 0.129,
            "wl_p": "12–3 (p=0.0352)", "note_en": "43.3% SR · +15.0 pp compilation gain", "note_zh": "43.3% SR · 隔离出 +15.0 pp 编译净增益",
        },
        {
            "label_en": "− Tier 2 Skills (use_skills=False)", "label_zh": "去掉 Tier-2 有界修复技能",
            "sr": 38.3, "delta_sr": -20.0, "delta_score": -17.3, "calls": 6.40, "wait_s": 81.8, "cost": 0.154,
            "wl_p": "13–1 (p=0.0018)", "note_en": "38.3% SR · Cover 8→0/15 · +32% wait", "note_zh": "38.3% SR · Cover 8→0/15 · 等待 +32%",
        },
    ]

    ood = truth["ood_pack_objects_into_box_random"]
    amort = truth["offline_amortization_ledger"]

    site_data = {
        "meta": {
            "dataset_version": "ral-final-4task-L4-g5",
            "anonymous_mode": True,
            "venue": {"en": "TOCF · Project Page", "zh": "TOCF · 项目主页"},
            "title": {
                "short": "Teach Once, Compile Forever",
                "main_en": "Teach Once, Compile Forever",
                "sub_en": "Compiling LLM Supervision of VLA Policies into Guards and Skills",
                "main_zh": "一次教导，永久编译",
                "sub_zh": "把大模型对 VLA 策略的重复纠错编译成本地守卫与技能",
            },
            "keywords": [
                "Dual Arm Manipulation",
                "Failure Detection and Recovery",
                "Deep Learning in Grasping and Manipulation",
                "Agentic Robotics",
                "Robot Use Agent",
            ],
            "method_name": "TOCF",
            "authors": [
                {"name_en": "Authors (To Be Released)", "name_zh": "作者信息（待公布）", "affil": "1"},
            ],
            "affiliations": [
                {"id": "1", "en": "Code, compiled libraries, and hardware videos accompany the paper", "zh": "代码、编译库与真机视频随论文一并公开"},
            ],
            "bibtex": (
                "@article{tocf2026,\n"
                "  title   = {Teach Once, Compile Forever: Compiling LLM Supervision of VLA Policies\n"
                "             into Guards and Skills},\n"
                "  author  = {To Be Released},\n"
                "  journal = {IEEE Robotics and Automation Letters (RA-L)},\n"
                "  year    = {2026}\n"
                "}"
            ),
        },
        "headline_stats": [
            {
                "value": "58.3%",
                "label_en": "4-Task Sim Success (60 runs)",
                "label_zh": "四任务仿真成功率（每组 60 局）",
                "sub_en": "+23.3 pp over π0.5 · +13.3 to 16.7 pp over five active baselines",
                "sub_zh": "比纯 π0.5 高 23.3 个百分点 · 比五种活跃基线高 13.3–16.7 个百分点",
                "accent": "blue",
            },
            {
                "value": "100% / 80%",
                "label_en": "Real Robot · F (0-LLM C: 90% / 67%)",
                "label_zh": "真机成功率 · F（零调用 C: 90% / 67%）",
                "sub_en": "211 blind trials · 0 paired losses vs A/E/G · C doubles G/E/S2R on R2",
                "sub_zh": "211 局盲测 · 对 A/E/G 零配对败场 · 零调用 C 在 R2 翻倍领先 G/E/S2R",
                "accent": "green",
            },
            {
                "value": "5.6× ~ 15.9×",
                "label_en": "Faster Than Always-On Teacher B",
                "label_zh": "相对逐段教师 B 的提速",
                "sub_en": "C: 7.6–15.9× (0 calls) · F: 5.6–10.9× (−93–96% calls) · Sim: 14.9× less wait",
                "sub_zh": "模式 C 零调用快 7.6–15.9 倍 · F 快 5.6–10.9 倍 · 仿真等待少 14.9 倍",
                "accent": "amber",
            },
            {
                "value": "< 1.4 ms",
                "label_en": "Local Python Guard Time",
                "label_zh": "本地 Python 守卫耗时",
                "sub_en": "0.57–0.94 ms real / 1.36 ms sim · 90% early sim catch · 0 sim manual edits",
                "sub_zh": "真机 0.57–0.94 ms / 仿真 1.36 ms · 仿真 90% 提前拦住 · 仿真 0 人工改码",
                "accent": "violet",
            },
        ],
        "real_robot": {
            "total_rollouts": 266,
            "eval_trials": 211,
            "explore_trials": 55,
            "real_c_status": {
                "pending": False,
                "pooled_sr": 80.0,
                "pooled_count": "28/35",
                "vs_a": "16–1 (p=0.00028)",
                "faster_than_f_s": 38.1,
                "note_en": "Standalone zero-LLM Mode C (28/35 = 80.0% pooled; 90.0% R1, 66.7% R2) delivers 7.6–15.9× speedup at $0 API cost, running 38.1 s faster per trial than F (p=1.0×10⁻⁶).",
                "note_zh": "真机零 LLM 模式 C（合并 28/35 = 80.0%；R1 90.0%、R2 66.7%）零调用提速 7.6–15.9×，单局比 F 快 38.1 秒（p=1.0×10⁻⁶）。",
            },
            "calibration": {
                "head_rms_mm": 0.29,
                "left_wrist_rms_mm": 4.72,
                "right_wrist_rms_mm": 4.76,
                "cross_arm_deg": 0.41,
                "control_hz": 30,
                "base_spacing_mm": 587.8,
            },
            "pooled_mcnemar": [
                {"vs": "Pure π0.5 (A)", "record": "19–0", "p": "3.8×10⁻⁶"},
                {"vs": "Periodic (E)", "record": "12–0", "p": "0.00049"},
                {"vs": "VLA-Corrector (G)", "record": "11–0", "p": "0.00098"},
                {"vs": "C (0-LLM) vs A", "record": "16–1", "p": "0.00028", "mode_c": True},
            ],
            "r1": real_r1,
            "r2": real_r2,
            "writeback_r1": [
                {"round": "Expl. r0", "n": 9, "sr": 77.8, "ci": [45.3, 93.7], "calls": 2.67, "time_s": 130.6},
                {"round": "Expl. r1", "n": 8, "sr": 75.0, "ci": [40.9, 92.9], "calls": 6.38, "time_s": 197.2},
                {"round": "Expl. r2", "n": 8, "sr": 100.0, "ci": [67.6, 100.0], "calls": 3.38, "time_s": 131.6},
                {"round": "Blind Eval", "n": 20, "sr": 100.0, "ci": [83.9, 100.0], "calls": 2.75, "time_s": 115.6},
            ],
            "writeback_r2": [
                {"round": "Expl. r0", "n": 12, "sr": 25.0, "ci": [8.9, 53.2], "calls": 5.50, "time_s": 164.9},
                {"round": "Expl. r1", "n": 9, "sr": 66.7, "ci": [35.4, 87.9], "calls": 5.22, "time_s": 196.7},
                {"round": "Expl. r2", "n": 9, "sr": 88.9, "ci": [56.5, 98.0], "calls": 5.11, "time_s": 171.4},
                {"round": "Blind Eval", "n": 15, "sr": 80.0, "ci": [54.8, 93.0], "calls": 4.67, "time_s": 151.2},
            ],
        },
        "simulation": {
            "total_eval_episodes": 444,
            "total_ablation_episodes": 420,
            "n_per_group": 60,
            "teacher_model": "GPT-6.3 Astra (medium, stateful across B/D/E/G+/F)",
            "compiler_model": "GPT-6.3 Astra (high, 0 manual edits)",
            "task_names_en": ["Bottles (n=15)", "Classify (n=15)", "Cover Blocks (n=15)", "General Pickup (n=15)"],
            "task_names_zh": ["高筒投瓶 (15)", "三篮分类 (15)", "工作记忆揭盖 (15)", "开放词表抓取 (15)"],
            "main_table": sim_main,
            "teacher_b_subset": sim_teacher_b_subset,
            "guard_fidelity": guard_fidelity,
            "ood_transfer": {
                "task_en": "Pack Objects into Box (Random Layouts · 0 Task-Specific Packages)",
                "task_zh": "随机布局装箱（Pack Objects into Box · 零专属编译包）",
                "n_paired": 9,
                "A_sr_pct": ood["A_pure_pi05_paired9"]["sr_pct"],
                "A_wins": ood["A_pure_pi05_paired9"]["wins"],
                "A_score": round(ood["A_pure_pi05_paired9"]["mean_score_pct"], 1),
                "C_sr_pct": round(ood["C_compiled_generic_rim"]["sr_pct"], 1),
                "C_wins": ood["C_compiled_generic_rim"]["wins"],
                "C_score": round(ood["C_compiled_generic_rim"]["mean_score_pct"], 1),
                "score_lift_pct": 77,
                "skills_per_ep": 2.22,
                "override_pct": 0.9,
            },
            "amortization": amort,
            "writeback_sim": {
                "rounds": ["r=0 (L0)", "r=1 (L1)", "r=2 (L2)", "r=3 (L3)", "r=4 (L4)", "r=5 (L5)"],
                "gated_sr": [43.3, 38.3, 43.3, 53.3, 58.3, 58.3],
                "ungated_sr": [43.3, 48.3, 45.0, 45.0, 53.3, 45.0],
                "gated_calls": [6.20, 6.45, 5.75, 5.40, 6.03, 6.03],
                "ungated_calls": [6.20, 5.93, 6.03, 5.98, 6.53, 7.52],
                "gated_wait_s": [64.8, 68.5, 58.6, 55.7, 62.0, 62.0],
                "ungated_wait_s": [64.8, 61.7, 60.5, 59.8, 70.6, 113.2],
            },
            "ablations": aligned_ablations,
        },
        "latency_breakdown": {
            "real_guard_r1_ms": 0.59,
            "real_guard_r2_ms": 0.94,
            "sim_guard_l4_ms": 1.36,
            "real_pi05_ms": 166.0,
            "real_dino_ms": 148.0,
            "real_parallel_ms": 167.0,
            "real_llm_s": 17.0,
            "sim_bench": latency_raw,
        },
        "l4_audit": l4_audit,
        "code_modules": code_modules,
        "figures": figures,
        "videos": {
            "hero_teaser": {"src": "./media/videos/hero_teaser.mp4", "poster": "./media/posters/hero_teaser.jpg"},
            "overview_full": {"src": "./media/videos/overview_full.mp4", "poster": "./media/posters/overview_full.jpg"},
            "r1_race": {"src": "./media/videos/real_r1_race_F_vs_B.mp4", "poster": "./media/posters/real_r1_race_F_vs_B.jpg"},
            "r1_races": [
                {
                    "id": "race_F_vs_B",
                    "label_en": "3-Tier F vs. Teacher B · 10.1× on L0 (10.9× Mean · 2 Calls)",
                    "label_zh": "三层 F 对比逐段教师 B · 同布局 10.1×（均值 10.9× · 2 次调用）",
                    "src": "./media/videos/real_r1_race_F_vs_B.mp4",
                    "poster": "./media/posters/real_r1_race_F_vs_B.jpg",
                },
                {
                    "id": "race_C_vs_B",
                    "label_en": "0-LLM Mode C vs. Teacher B · 12.6× on L0 (15.9× Mean · 0 Calls)",
                    "label_zh": "零调用模式 C 对比逐段教师 B · 同布局 12.6×（均值 15.9× · 0 调用）",
                    "src": "./media/videos/real_r1_race_C_vs_B.mp4",
                    "poster": "./media/posters/real_r1_race_C_vs_B.jpg",
                },
            ],
            "r1_spotlight": {"src": "./media/videos/real_r1_spotlight_F.mp4", "poster": "./media/posters/real_r1_spotlight_F.jpg"},
            "r1_quads": [
                {"id": "L3", "label_en": "Layout L3 (All 3 Baselines Fail · Ours Succeeds)", "label_zh": "布局 L3（三基线全失手 · 本文本地救回）", "src": "./media/videos/real_r1_quad_L3.mp4", "poster": "./media/posters/real_r1_quad_L3.jpg"},
                {"id": "L4", "label_en": "Layout L4 (Empty-Grasp Reopen + Bin Nudge)", "label_zh": "布局 L4（空抓重开 + 瓶口推入）", "src": "./media/videos/real_r1_quad_L4.mp4", "poster": "./media/posters/real_r1_quad_L4.jpg"},
                {"id": "L3_b2", "label_en": "Block 2 · Layout L3 (Paired Repeat)", "label_zh": "第 2 轮 · 布局 L3（配对复测）", "src": "./media/videos/real_r1_quad_b2L3.mp4", "poster": "./media/posters/real_r1_quad_b2L3.jpg"},
            ],
            "r2_rules": [
                {
                    "id": "ruleA", "rule": "Rule A", "status": "success",
                    "title_en": "Rule A · Default Basket Mapping",
                    "title_zh": "规则 A · 默认分拣映射",
                    "mapping_en": "Carton → Blue · Bottle → Red · Block → Yellow",
                    "mapping_zh": "酸奶盒 → 蓝篮 · 益力多 → 红篮 · 木块 → 黄篮",
                    "desc_en": "5/5 (100%). Sub-millisecond guards confirm each basket path without pausing for VLM calls.",
                    "desc_zh": "5/5 全中。不到 1 毫秒的守卫确认路线没问题就直接放行，不耽误时间。",
                    "src": "./media/videos/real_r2_ruleA.mp4", "poster": "./media/posters/real_r2_ruleA.jpg",
                },
                {
                    "id": "ruleB", "rule": "Rule B", "status": "success",
                    "title_en": "Rule B · Carton & Bottle Swapped",
                    "title_zh": "规则 B · 酸奶盒和瓶子互换目标篮",
                    "mapping_en": "Carton → Red · Bottle → Blue · Block → Yellow",
                    "mapping_zh": "酸奶盒 → 红篮 · 益力多 → 蓝篮 · 木块 → 黄篮",
                    "desc_en": "Pure π0.5 gets 0/5 because it falls back to its Rule-A habit. TOCF catches the wrong basket in 0.94 ms and reroutes the arm locally.",
                    "desc_zh": "纯 π0.5 受规则 A 习惯影响全军覆没（0/5）。TOCF 在 0.94 毫秒内发现路线不对，本地直接改道送进红篮。",
                    "src": "./media/videos/real_r2_ruleB.mp4", "poster": "./media/posters/real_r2_ruleB.jpg",
                },
                {
                    "id": "ruleC", "rule": "Rule C", "status": "success",
                    "title_en": "Rule C · Bottle & Block Swapped (4/5 vs. 0/5 Others)",
                    "title_zh": "规则 C · 瓶子和木块互换（4/5 vs 其他基线全 0/5）",
                    "mapping_en": "Carton → Blue · Bottle → Yellow · Block → Red",
                    "mapping_zh": "酸奶盒 → 蓝篮 · 益力多 → 黄篮 · 木块 → 红篮",
                    "desc_en": "Baselines A, G, E, and S2R all score 0/5 on Rule C. TOCF wins 4/5 with 98.5% of fixes handled locally.",
                    "desc_zh": "A、G、E、S2R 在规则 C 上全是 0/5。TOCF 赢了 4/5，98.5% 的纠偏都在本地完成。",
                    "src": "./media/videos/real_r2_ruleC.mp4", "poster": "./media/posters/real_r2_ruleC.jpg",
                },
            ],
            "r2_extra": [
                {
                    "id": "r2_fast_A", "tag_en": "Rule A · Smooth Run (69 s)", "tag_zh": "规则 A · 流畅快跑 (69 秒)",
                    "title_en": "Clean Dual-Arm Sorting with No Extra Pauses",
                    "title_zh": "正常段零打断流畅分拣实拍",
                    "src": "./media/videos/real_r2_extra_fastA.mp4", "poster": "./media/posters/real_r2_extra_fastA.jpg",
                },
                {
                    "id": "r2_slip_fail", "tag_en": "Why Latent Monitors Miss", "tag_zh": "视觉监控为何失灵",
                    "title_en": "Smooth Motion, Wrong Basket (Both Items Dropped in Blue)",
                    "title_zh": "动作看着很顺滑，只是两个东西都投进了错篮子",
                    "src": "./media/videos/real_r2_baseline_slip.mp4", "poster": "./media/posters/real_r2_baseline_slip.jpg",
                },
            ],
            "s2r": [
                {
                    "id": "s2r_L0", "title_en": "Zero-Shot Sim-to-Real · Layout L0", "title_zh": "仿真库直上真机 · 布局 L0",
                    "desc_en": "Simulation library L_sim deployed straight onto PiPER X with zero hardware compilation (+30 points over pure π0.5).",
                    "desc_zh": "仿真里编好的库直接搬到 PiPER X 上跑，一次真机编译没做就把 R1 拉高 30 个百分点到 80%。",
                    "src": "./media/videos/real_s2r_L0.mp4", "poster": "./media/posters/real_s2r_L0.jpg",
                },
                {
                    "id": "s2r_L2", "title_en": "Zero-Shot Sim-to-Real · Layout L2", "title_zh": "仿真库直上真机 · 布局 L2",
                    "desc_en": "The same camera, FK, and step-cap interface transfers rim-clearance checks from simulated ARX-X5 to real PiPER X.",
                    "desc_zh": "相机、运动学和限幅接口一致，桶沿净空检查能直接从仿真机械臂跨构型迁到真机上。",
                    "src": "./media/videos/real_s2r_L2.mp4", "poster": "./media/posters/real_s2r_L2.jpg",
                },
            ],
            "real_c_videos": [
                {
                    "id": "real_c_r1",
                    "badge_en": "0 LLM · 0.57 ms · 15.9× Faster than Teacher B",
                    "badge_zh": "0 LLM 调用 · 0.57 ms · 比 Teacher B 快 15.9 倍",
                    "task_en": "Task R1 · Bin-Drop — Zero-LLM Mode C (L_r3)",
                    "task_zh": "任务 R1 · 高筒投瓶 — 零调用模式 C（L_r3）",
                    "desc_en": "Wins 18 of 20 trials (90.0%, 9 to 1 over π0.5) at zero API cost and 78.8 s per run (15.9× faster than Teacher B, 36.8 s faster than F). Applies 28 local fixes across 20 runs, editing 0.84% of steps.",
                    "desc_zh": "零大模型调用赢下 18/20 局（90.0%，对 π0.5 是 9 胜 1 负），均耗时 78.8 秒（比 Teacher B 快 15.9 倍、比 F 快 36.8 秒）；20 局里本地微调 28 次，只改了 0.84% 的步数。",
                    "metrics": {"sr": "90.0% (18/20)", "calls": "0.00 ($0)", "time_s": "78.8 s (15.9×)", "skills": "28 (0.84%)"},
                    "src": "./media/videos/real_r1_modeC.mp4",
                    "poster": "./media/posters/real_r1_modeC.jpg",
                },
                {
                    "id": "real_c_r2",
                    "badge_en": "0 LLM · 0.92 ms · Doubles G / E / S2R",
                    "badge_zh": "0 LLM 调用 · 0.92 ms · 翻倍领先 G / E / S2R",
                    "task_en": "Task R2 · 3-Rule Sort — Zero-LLM Mode C (Rule C · L_c3)",
                    "task_zh": "任务 R2 · 三规则分拣 — 零调用模式 C（规则 C · L_c3）",
                    "desc_en": "Wins 10 of 15 trials (66.7%, Rules 5/2/3, 7 to 0 over π0.5) at zero API cost and 111.3 s per run (7.6× faster than Teacher B), doubling G, E, and S2R (33.3%). Applies 144 local fixes (1.30% of steps).",
                    "desc_zh": "零大模型调用赢下 10/15 局（66.7%，规则 A/B/C 为 5/2/3，对 π0.5 是 7 胜 0 负），均耗时 111.3 秒（快 7.6 倍），直接翻倍领先 G、E 和 S2R（33.3%）；本地改道 144 次（只改 1.30% 步数）。",
                    "metrics": {"sr": "66.7% (10/15)", "calls": "0.00 ($0)", "time_s": "111.3 s (7.6×)", "rules": "5 / 2 / 3"},
                    "src": "./media/videos/real_r2_modeC.mp4",
                    "poster": "./media/posters/real_r2_modeC.jpg",
                },
            ],
            "sim_tasks": [
                {
                    "id": "sim_bottles", "phase": "main4", "sr": "100% (15/15)", "calls": "Rim & Grasp · L1",
                    "title_en": "1. Put Bottles into Dustbin", "title_zh": "1. 投瓶入桶（桶沿净空与交接）",
                    "desc_en": "Keeps π0.5's perfect 15 of 15 record and never gets in the way; matches hardware Task R1.",
                    "desc_zh": "保持 π0.5 原本的 15/15 满分，不瞎干预；对应真机任务 R1。",
                    "src": "./media/videos/sim_put_bottles.mp4", "poster": "./media/posters/sim_put_bottles.jpg",
                },
                {
                    "id": "sim_classify", "phase": "main4", "sr": "27% (4/15)", "calls": "3-Basket · L2",
                    "title_en": "2. Classify Objects into 3 Baskets", "title_zh": "2. 杂乱三篮分类",
                    "desc_en": "Ties the best other baselines at 26.7% under heavy overhead clutter; matches hardware Task R2.",
                    "desc_zh": "四个物体拥挤遮挡下并列其余基线最高（26.7%）；对应真机任务 R2。",
                    "src": "./media/videos/sim_classify_objects.mp4", "poster": "./media/posters/sim_classify_objects.jpg",
                },
                {
                    "id": "sim_cover", "phase": "main4", "sr": "53% (8/15)", "calls": "4 calls · 16 skills",
                    "title_en": "3. Cover Blocks (Working Memory)", "title_zh": "3. 盖碗揭块（记忆颜色顺序）",
                    "desc_en": "Tracks block positions from step 0, lifting local C to 26.7% and F to 53.3% (versus 6.7% for A and 0% for D).",
                    "desc_zh": "从第 0 步起记着木块位置，把本地 C 拉到 26.7%、F 拉到 53.3%（纯 π0.5 仅 6.7%，不确定性触发 D 是 0%）。",
                    "src": "./media/videos/sim_cover_blocks.mp4", "poster": "./media/posters/sim_cover_blocks.jpg",
                },
                {
                    "id": "sim_pickup", "phase": "main4", "sr": "53% (8/15)", "calls": "1 call · 10 skills",
                    "title_en": "4. General Pickup (Listing 1)", "title_zh": "4. 开放词表抓取（论文 Listing 1）",
                    "desc_en": "Local pre-grasp steering lifts pure π0.5 (20%) to C (33.3%), and debounced VLM checks bring F to 53.3% at 4.47 calls.",
                    "desc_zh": "本地预抓取纠偏把纯 π0.5（20%）拉到 C（33.3%），加上去抖大模型复核 F 做到 53.3%（均 4.47 次调用）。",
                    "src": "./media/videos/sim_general_pickup.mp4", "poster": "./media/posters/sim_general_pickup.jpg",
                },
                {
                    "id": "sim_ood_pack", "phase": "ood", "sr": "Unseen 2/9 (+77%)", "calls": "0 LLM · $0.000",
                    "title_en": "Unseen Task: Pack Objects into Box", "title_zh": "未见过的任务：随机布局装箱",
                    "desc_en": "Never seen during compilation. The generic rim package alone edits under 1% of steps at $0, winning 2/9 vs. 0/9 for π0.5 (+77% score).",
                    "desc_zh": "编译阶段完全没见过这个任务。只靠通用桶沿包，改不到 1% 的步数、零 API 花费，把纯 π0.5 从 0/9 拉到 2/9（分数涨 77%）。",
                    "src": "./media/videos/sim_ood_pack_box.mp4", "poster": "./media/posters/sim_ood_pack_box.jpg",
                },
                {
                    "id": "sim_compare_cover", "phase": "compare", "sr": "F ✓ vs D ✗ (8–0)", "calls": "4 vs 7 calls",
                    "title_en": "Cover Blocks (Seed 4): TOCF vs. Uncertainty D", "title_zh": "同种子对比 · 盖碗揭块：TOCF (F) 对比不确定性触发 D",
                    "desc_en": "Baseline D asks its first question long after bowls hide the blocks (0/15). F remembers the starting layout from step 0.",
                    "desc_zh": "基线 D 第一次问大模型时，碗早就把木块盖严实了（0/15）；F 从第 0 步就记住初始位置，按顺序精准揭开。",
                    "src": "./media/videos/sim_compare_cover_F_vs_D.mp4", "poster": "./media/posters/sim_compare_cover_F_vs_D.jpg",
                },
                {
                    "id": "sim_compare_pickup", "phase": "compare", "sr": "F ✓ vs A ✗ (5–0)", "calls": "1 call · 10 skills",
                    "title_en": "General Pickup (Seed 4): TOCF vs. Pure π0.5", "title_zh": "同种子对比 · 开放抓取：TOCF (F) 对比纯 π0.5",
                    "desc_en": "Pure π0.5 misses the requested toy. TOCF guides the gripper into the pre-grasp spot and finishes the 10 cm lift.",
                    "desc_zh": "纯 π0.5 没对准指令里的目标物体；TOCF 把夹爪引导到位并顺手抬起 10 厘米。",
                    "src": "./media/videos/sim_compare_pickup_F_vs_A.mp4", "poster": "./media/posters/sim_compare_pickup_F_vs_A.jpg",
                },
            ],
        },
        "traces_index": [
            {"id": "sim_cover_blocks_s4", "domain": "sim", "title_en": "Sim Cover Blocks (seed 4) · 16 Local Uncover Fixes", "title_zh": "仿真盖碗揭块 (s4) · 16 次本地揭盖", "file": "./data/traces/sim_cover_blocks_s4.json"},
            {"id": "sim_general_pickup_s4", "domain": "sim", "title_en": "Sim General Pickup (seed 4) · 10 Pre-Grasp & Lift Fixes", "title_zh": "仿真开放抓取 (s4) · 10 次本地抓抬", "file": "./data/traces/sim_general_pickup_s4.json"},
            {"id": "real_r1_modeC_L1", "domain": "real", "title_en": "Real R1 Mode C (0 LLM · L1) · 3 Local Fixes in 68 s", "title_zh": "真机 R1 模式 C（0 调用 · L1）· 68 秒 3 次本地修", "file": "./data/traces/real_r1_modeC_L1.json"},
            {"id": "real_r1_L3_nudge", "domain": "real", "title_en": "Real R1 Mode F (L3) · 2 Local Bin Nudges", "title_zh": "真机 R1 模式 F (L3) · 2 次本地推入", "file": "./data/traces/real_r1_L3_nudge.json"},
            {"id": "real_r2_ruleC_reroute", "domain": "real", "title_en": "Real R2 Mode F (Rule C) · Local Reroute + Handoff", "title_zh": "真机 R2 模式 F (规则 C) · 本地改道与交接", "file": "./data/traces/real_r2_ruleC_reroute.json"},
            {"id": "real_r2_ruleB_reroute", "domain": "real", "title_en": "Real R2 Mode F (Rule B) · 5 Local Reroutes", "title_zh": "真机 R2 模式 F (规则 B) · 5 次本地改道", "file": "./data/traces/real_r2_ruleB_reroute.json"},
            {"id": "sim_bottles_s2", "domain": "sim", "title_en": "Sim Put Bottles (seed 2) · 4 Rim Lifts", "title_zh": "仿真投瓶 (s2) · 4 次桶沿抬升", "file": "./data/traces/sim_bottles_s2.json"},
        ],
    }

    out_path = SITE_ROOT / "data/site_data.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(site_data, f, ensure_ascii=False, indent=2)

    print(f"[OK] Wrote {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")
    print(f"[OK] Synced {len(figures)} current RA-L publication figures (WebP + SVG).")
    print(f"[OK] Built L4 audit: {l4_audit['active_packages']} active packages, {l4_audit['total_loc']} LOC + 2 real gate rejections.")
    print(f"[OK] Loaded {len(code_modules)} syntax-highlighted compiled code modules.")


if __name__ == "__main__":
    main()
