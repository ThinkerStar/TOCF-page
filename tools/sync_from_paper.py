#!/usr/bin/env python3
"""
sync_from_paper.py — Single-source-of-truth data sync for the GuardCompile website.

Reads canonical paper stats, real-robot summaries, simulation metrics, latency benchmarks,
v6 compilation audit logs, and real compiled Python guard/skill source files, then outputs:
  - data/site_data.json  (full EN/ZH bilingual structured data + pre-tokenized Python HTML)
  - media/figures/*.webp (optimized high-res WebP copies of paper figures)

Usage:
  python3 tools/sync_from_paper.py --mode v5
  python3 tools/sync_from_paper.py --mode v6   # after d7ae94e7 Plan B finishes n=60
"""

from __future__ import annotations

import argparse
import html
import io
import json
import os
import re
import tokenize
from pathlib import Path
from typing import Any

from PIL import Image

SITE_ROOT = Path(__file__).resolve().parent.parent
GZH_ROOT = Path("/home/user/gzh")

PIPER_SUMMARY = GZH_ROOT / "piper/results/paper_real_robot/summary_combined.json"
LATENCY_BENCH = GZH_ROOT / "algosim/logs/ssd_stage/planB_20261217/latency_benchmark.json"
V6_AUDIT_PATH = GZH_ROOT / "algosim/logs/ssd_stage/planB_20261217/compile_v6_audit.json"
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
            # emit remaining text on previous lines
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


def extract_snippet(path: Path, patterns: list[str], max_lines: int = 58) -> tuple[str, int]:
    """Extract a clean, readable representative excerpt from a real compiled Python file."""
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
        excerpt_lines.append("    # ... (full module available in compiled library release)")
    return "\n".join(excerpt_lines), total_loc


def optimize_figures() -> list[dict[str, Any]]:
    """Convert high-res paper PNGs to sharp WebP (<400KB each) and remove redundant heavy PNGs."""
    fig_out = SITE_ROOT / "media/figures"
    fig_out.mkdir(parents=True, exist_ok=True)
    # Remove heavy raw PNGs in project page to keep repo compact
    for png in fig_out.glob("*.png"):
        png.unlink()

    figures_meta = [
        {
            "id": "fig1",
            "stem": "fig1_teaser_overview",
            "en": "Fig. 1 — Overview of GuardCompile: Offline 5-Gate Compilation & Online Three-Tier Runtime",
            "zh": "图 1 — GuardCompile 总览：离线五门编译与在线三层控制回路",
        },
        {
            "id": "fig2",
            "stem": "fig2_paradigm_comparison",
            "en": "Fig. 2 — Paradigm Comparison: Per-Chunk LLM Supervision vs. GuardCompile",
            "zh": "图 2 — 范式对比：逐段 LLM 监督 vs. GuardCompile 三层架构",
        },
        {
            "id": "fig3",
            "stem": "fig3_system_architecture",
            "en": "Fig. 3 — Closed-Loop Architecture Across RoboDojo & Dual-Arm AgileX PiPER X",
            "zh": "图 3 — 覆盖 RoboDojo 仿真与双臂 AgileX PiPER X 真机的闭环系统架构",
        },
        {
            "id": "fig4",
            "stem": "fig4_sim_process_rollout",
            "en": "Fig. 4 — Long-Horizon Multi-View Rollout & Per-Segment Tier Routing",
            "zh": "图 4 — 长视野多视角执行过程与逐段三层路由剖析",
        },
        {
            "id": "fig5",
            "stem": "fig5_qualitative_recovery",
            "en": "Fig. 5 — Qualitative Failure Interception & Bounded Recovery Across 4 Tasks",
            "zh": "图 5 — 四个任务上的定性失效拦截与有界局部修复案例",
        },
        {
            "id": "fig6",
            "stem": "fig6_guard_fidelity",
            "en": "Fig. 6 — Monotonic Guard Fidelity Growth, Confusion Matrices & Interception Delay",
            "zh": "图 6 — 守卫保真度单调增长、混淆矩阵与拦截延迟分布",
        },
        {
            "id": "fig7",
            "stem": "fig7_pareto_and_regimes",
            "en": "Fig. 7 — Cost–Success Frontier & Per-Task Regime Breakdown",
            "zh": "图 7 — 成本-成功率帕累托前沿与跨任务物理/语义分层表现",
        },
        {
            "id": "fig8",
            "stem": "fig8_continual_and_ablation",
            "en": "Fig. 8 — Continual 5-Gate Write-Back (Anti-Pollution) & Component Ablations",
            "zh": "图 8 — 五门持续写回防污染曲线与六项组件消融实验",
        },
        {
            "id": "fig9",
            "stem": "fig9_real_robot",
            "en": "Fig. 9 — Dual-Arm AgileX PiPER X Physical Evaluation (176 Paired Blind Trials)",
            "zh": "图 9 — 双臂 AgileX PiPER X 真机双任务评测（176 局配对盲测）",
        },
    ]

    result = []
    for fm in figures_meta:
        src_png = PAPER_FIG_PNG_DIR / f"{fm['stem']}.png"
        dst_webp = fig_out / f"{fm['stem']}.webp"
        if src_png.exists():
            im = Image.open(src_png).convert("RGB")
            if im.width > 2200:
                ratio = 2200 / im.width
                im = im.resize((2200, int(im.height * ratio)), Image.LANCZOS)
            im.save(dst_webp, "WEBP", quality=88, method=6)
        svg_exists = (fig_out / f"{fm['stem']}.svg").exists()
        result.append({
            "id": fm["id"],
            "stem": fm["stem"],
            "webp": f"./media/figures/{fm['stem']}.webp",
            "svg": f"./media/figures/{fm['stem']}.svg" if svg_exists else None,
            "caption": {"en": fm["en"], "zh": fm["zh"]},
        })

    # Also convert setup photos to WebP for faster loading
    setup_dir = SITE_ROOT / "media/setup"
    for jpg in list(setup_dir.glob("*.jpg")):
        im = Image.open(jpg).convert("RGB")
        if im.width > 1280:
            ratio = 1280 / im.width
            im = im.resize((1280, int(im.height * ratio)), Image.LANCZOS)
        im.save(jpg.with_suffix(".webp"), "WEBP", quality=85, method=6)
        jpg.unlink()

    return result


def load_v6_audit() -> dict[str, Any]:
    """Parse real autonomous compilation audit from d7ae94e7 compile_v6_audit.json."""
    if not V6_AUDIT_PATH.exists():
        return {"available": False, "rows": []}
    raw = json.load(open(V6_AUDIT_PATH, encoding="utf-8"))
    rows = []
    for c in raw.get("candidates", []):
        wb = c.get("writeback_report", {})
        gates = wb.get("gates", {})
        g1 = gates.get("gate1_provenance", {})
        g2 = gates.get("gate2_unit_tests", {})
        g3 = gates.get("gate3_offline_replay", {})
        codex = c.get("codex", {})
        # Extract test count from pytest dot output if present
        detail = str(g2.get("detail", ""))
        dots = len(re.findall(r"\.", detail.split("|")[-1])) if "|" in detail else 0
        m_num = re.search(r"(\d+)\s+passed", detail)
        tests_passed = int(m_num.group(1)) if m_num else dots

        accepted = bool(wb.get("accepted"))
        rejected_gate = None
        if not accepted:
            for gname, gkey in [("Gate 1", "gate1_provenance"), ("Gate 2", "gate2_unit_tests"), ("Gate 3", "gate3_offline_replay"), ("Gate 4", "gate4_mini_val"), ("Gate 5", "gate5_diff_audit")]:
                if gkey in gates and not gates[gkey].get("passed", True):
                    rejected_gate = gname
                    break

        prev_rec = g3.get("prev_recall")
        cand_rec = g3.get("cand_recall")
        delta_far_pp = None
        if "cand_hard_far" in g3 and "prev_hard_far" in g3:
            delta_far_pp = round((g3["cand_hard_far"] - g3["prev_hard_far"]) * 100, 2)
        elif "cand_far" in g3 and "prev_far" in g3:
            delta_far_pp = round((g3["cand_far"] - g3["prev_far"]) * 100, 2)

        rows.append({
            "cluster_id": c.get("cluster_id"),
            "task_id": c.get("task_id"),
            "failure_type": c.get("failure_type"),
            "support": c.get("support"),
            "trusted_support": c.get("trusted_support"),
            "loc": codex.get("candidate_loc"),
            "wall_time_min": round((codex.get("wall_time_s") or 0) / 60.0, 1),
            "human_edits": codex.get("human_edits", 0),
            "whitelist_ok": codex.get("whitelist_ok", True),
            "tests_passed": tests_passed,
            "accepted": accepted,
            "rejected_gate": rejected_gate,
            "g1": bool(g1.get("passed", True)),
            "g2": bool(g2.get("passed", True)),
            "g3": bool(g3.get("passed", True)),
            "prev_recall_pct": round(prev_rec * 100, 1) if isinstance(prev_rec, (int, float)) else None,
            "cand_recall_pct": round(cand_rec * 100, 1) if isinstance(cand_rec, (int, float)) else None,
            "delta_far_pp": delta_far_pp,
            "detail": detail[:120],
        })

    base_v = raw.get("base_val_eval", {})
    final_v = raw.get("final_val_eval", {})
    return {
        "available": True,
        "records_evaluated": base_v.get("records_evaluated", 1710),
        "total_candidates": len(rows),
        "admitted_count": sum(1 for r in rows if r["accepted"]),
        "rejected_count": sum(1 for r in rows if not r["accepted"]),
        "human_edits_total": sum(r["human_edits"] for r in rows),
        "outcome_recall_before_pct": round((base_v.get("outcome", {}).get("recall", 0)) * 100, 1),
        "outcome_recall_after_pct": round((final_v.get("outcome", {}).get("recall", 0)) * 100, 1),
        "intent_recall_before_pct": round((base_v.get("intent", {}).get("recall", 0)) * 100, 1),
        "intent_recall_after_pct": round((final_v.get("intent", {}).get("recall", 0)) * 100, 1),
        "rows": rows,
    }


def build_code_modules() -> list[dict[str, Any]]:
    """Load real compiled Python guards & bounded correction skills with stdlib syntax highlighting."""
    specs = [
        {
            "id": "real_r1_nudge",
            "category": "real_r1",
            "badge_en": "Real R1 · lib.r3 · Admitted",
            "badge_zh": "真机 R1 · lib.r3 · 已准入",
            "status": "admitted",
            "title_en": "Active Bin-Centering Guard & Bounded Nudge Skill",
            "title_zh": "高筒边缘悬停意图守卫与有界居中推入技能",
            "subtitle_en": "Resolves 18/18 (100%) real R1 anomalies locally at 0.59 ms median latency",
            "subtitle_zh": "以 0.59 ms 中位延迟本地化解 18/18（100%）真机 R1 异常",
            "human_policy_en": "Auto-compiled + Gate 5 Hardware Safety Sign-off",
            "human_policy_zh": "自动编译 + Gate 5 真机安全签核",
            "guard_file": GZH_ROOT / "piper/skill_library/candidates/cl_r3_bottles_guards/guards_r3.py",
            "guard_patterns": [r"class\s+\w+Guard", r"def\s+evaluate"],
            "skill_file": GZH_ROOT / "piper/skill_library/candidates/cl_r3_bottles_guards/skills_r3.py",
            "skill_patterns": [r"class\s+\w+Nudge", r"class\s+\w+Skill", r"def\s+act"],
            "gates": {"g1": True, "g2": True, "g3": True, "g4": True, "g5": True},
            "metrics": {"latency_ms": 0.59, "local_rate": "18/18 (100%)", "bounds": "||Δp|| ≤ 3.2 cm, steps ≤ 2"},
        },
        {
            "id": "real_r2_semantic",
            "category": "real_r2",
            "badge_en": "Real R2 · lib.c3 · Admitted",
            "badge_zh": "真机 R2 · lib.c3 · 已准入",
            "status": "admitted",
            "title_en": "Language-Conditioned Semantic Basket Routing & High-Clearance Handoff",
            "title_zh": "语言条件三篮语义路由守卫与高位净空改道技能",
            "subtitle_en": "Closes the semantic blind spot (33.3% → 80.0% SR; 130/132 alarms handled locally)",
            "subtitle_zh": "击穿视觉监控语义盲区（成功率 33.3% → 80.0%；130/132 报警零 LLM 本地修复）",
            "human_policy_en": "Auto-compiled + Gate 5 Hardware Safety Sign-off",
            "human_policy_zh": "自动编译 + Gate 5 真机安全签核",
            "guard_file": GZH_ROOT / "piper/skill_library/candidates/cl_c3_classify_guards/guards_c3.py",
            "guard_patterns": [r"class\s+\w+Semantic", r"class\s+\w+Guard"],
            "skill_file": GZH_ROOT / "piper/skill_library/candidates/cl_c3_classify_guards/skills_c3.py",
            "skill_patterns": [r"class\s+\w+Reroute", r"class\s+\w+Handoff", r"class\s+\w+Skill"],
            "gates": {"g1": True, "g2": True, "g3": True, "g4": True, "g5": True},
            "metrics": {"latency_ms": 0.94, "local_rate": "130/132 (98.5%)", "bounds": "||Δp|| ≤ 4.6 cm, z ≥ 155 mm"},
        },
        {
            "id": "sim_v5_rim",
            "category": "sim_v5",
            "badge_en": "Sim · robodojo.v5 · Admitted (0 Human Edits)",
            "badge_zh": "仿真 · robodojo.v5 · 已准入（0 人工改码）",
            "status": "admitted",
            "title_en": "Sensor-Only Dustbin Rim-Clearance Intent Guard & Lift Repair",
            "title_zh": "纯传感器桶沿净空意图守卫与 +2.5 cm 抬升修复技能",
            "subtitle_en": "Transfers zero-shot from simulation to physical PiPER X (+30.0 pp on Task R1)",
            "subtitle_zh": "支持零样本 Sim-to-Real 直接迁移至实体 PiPER X（Task R1 提升 +30.0 pp）",
            "guard_file": GZH_ROOT / "algosim/skill_library/candidates/cl_000_put_bottles_into_dustbin_unsafe_rim_crossing/guards.py",
            "guard_patterns": [r"class\s+DustbinRimIntentGuard", r"class\s+\w+Guard"],
            "skill_file": GZH_ROOT / "algosim/skill_library/candidates/cl_000_put_bottles_into_dustbin_unsafe_rim_crossing/correction.py",
            "skill_patterns": [r"class\s+DustbinRimCorrectionSkill", r"class\s+\w+Skill"],
            "human_policy_en": "100% Autonomous Codex CLI Compilation (0 Human Edits)",
            "human_policy_zh": "100% 自治编程代理编译（0 人工改码）",
            "gates": {"g1": True, "g2": True, "g3": True, "g4": True, "g5": True},
            "metrics": {"latency_ms": 0.64, "local_rate": "96.0% pre-irrec.", "bounds": "Δz = +2.5 cm, steps = 1"},
        },
        {
            "id": "sim_v6_openvocab",
            "category": "sim_v6",
            "badge_en": "Sim · robodojo.v6 · Admitted (44/44 Pytest)",
            "badge_zh": "仿真 · robodojo.v6 · 已准入（44/44 单测）",
            "status": "admitted",
            "title_en": "Open-Vocabulary Dynamic Basket Routing Guard & Skill (Autonomous v6)",
            "title_zh": "开放词表动态指令分拣守卫与改道技能（v6 自治编译）",
            "subtitle_en": "Parses arbitrary '<object> → <left/middle/right> basket' language rules with 0 human edits",
            "subtitle_zh": "动态解析任意「物体 → 左/中/右篮」自然语言指令，全程 0 人工改码",
            "guard_file": GZH_ROOT / "algosim/skill_library/candidates/cl_v6_open_vocab_basket_routing/routing.py",
            "guard_patterns": [r"class\s+\w+IntentGuard", r"class\s+\w+Guard"],
            "skill_file": GZH_ROOT / "algosim/skill_library/candidates/cl_v6_open_vocab_basket_routing/routing.py",
            "skill_patterns": [r"class\s+\w+Skill", r"class\s+\w+Correction"],
            "human_policy_en": "100% Autonomous Codex CLI (387 LOC · 44/44 pytest · 0 Human Edits)",
            "human_policy_zh": "100% 自治编译（387 行 · 44/44 单测通过 · 0 人工改码）",
            "gates": {"g1": True, "g2": True, "g3": True, "g4": True, "g5": True},
            "metrics": {"latency_ms": 0.63, "local_rate": "Support=69, Trusted=22", "bounds": "||Δp|| ≤ 5.0 cm, steps ≤ 5"},
        },
        {
            "id": "sim_v6_rejected",
            "category": "rejected",
            "badge_en": "REJECTED BY GATE 2 · Anti-Pollution Proof",
            "badge_zh": "被 Gate 2 拦截拒收 · 防污染实证反例",
            "status": "rejected",
            "title_en": "Rejected Candidate: Generic Rim Clearance v1 (Caught by Gate 2)",
            "title_zh": "真实拒收反例：通用容器桶沿守卫 v1（被 Gate 2 单测门拦截）",
            "subtitle_en": "Failed automated sandbox test verification (rc=1); blocked before touching the library and automatically re-synthesized as v2 (15/15 passed)",
            "subtitle_zh": "沙箱自动化单测未通过（rc=1）；五门机制将其拦在库外防止污染，随后自动重编译 v2（15/15 通过）后才准入",
            "guard_file": GZH_ROOT / "algosim/skill_library/candidates/cl_v6_generic_container_rim_clearance/rim_clearance.py",
            "guard_patterns": [r"class\s+\w+IntentGuard", r"class\s+\w+Guard"],
            "skill_file": GZH_ROOT / "algosim/skill_library/candidates/cl_v6_generic_container_rim_clearance/rim_clearance.py",
            "skill_patterns": [r"class\s+\w+Lift", r"class\s+\w+Skill"],
            "human_policy_en": "Auto-Rejected by Gate 2 → Prevents −10.0 pp Ungated Pollution Collapse",
            "human_policy_zh": "被 Gate 2 自动拦截 → 避免无门控写回造成的 −10.0 pp 成功率雪崩",
            "gates": {"g1": True, "g2": False, "g3": True, "g4": False, "g5": False},
            "metrics": {"latency_ms": 0.63, "local_rate": "Blocked (codex rc=1)", "bounds": "Superseded by v2 (15/15 OK)"},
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
    parser.add_argument("--mode", choices=["v5", "v6"], default="v5")
    parser.add_argument("--anonymous", action="store_true", default=True)
    args = parser.parse_args()

    figures = optimize_figures()
    v6_audit = load_v6_audit()
    code_modules = build_code_modules()

    latency_raw = {}
    if LATENCY_BENCH.exists():
        latency_raw = json.load(open(LATENCY_BENCH, encoding="utf-8"))

    # Canonical Real-Robot Stats (synced to latest 05_experiments.tex — R1 B updated to 5/5 100%, 75.20 calls, 1254.6 s)
    real_r1 = [
        {"grp": "A", "name_en": "Pure π0.5 (LoRA)", "name_zh": "纯 π0.5 策略", "sr": 50.0, "ci": [29.9, 70.1], "count": "10/20", "score": 76.2, "calls": 0.00, "time_s": 70.8, "p_vs_f": "0.0020", "color": "#64748B"},
        {"grp": "G", "name_en": "VLA-Corrector (LVM)", "name_zh": "VLA-Corrector (视觉监控)", "sr": 80.0, "ci": [58.4, 91.9], "count": "16/20", "score": 87.5, "calls": 0.00, "time_s": 68.8, "p_vs_f": "0.1250", "color": "#8B5CF6"},
        {"grp": "E", "name_en": "Periodic Review (k=8)", "name_zh": "等预算定期审核 (k=8)", "sr": 75.0, "ci": [53.1, 88.8], "count": "15/20", "score": 83.8, "calls": 2.70, "time_s": 114.5, "p_vs_f": "0.0625", "color": "#F59E0B"},
        {"grp": "S2R", "name_en": "Sim-to-Real (Zero-Shot)", "name_zh": "零样本 Sim-to-Real", "sr": 80.0, "ci": [49.0, 94.3], "count": "8/10", "score": 90.0, "calls": 3.30, "time_s": 136.4, "p_vs_f": "—", "color": "#14B8A6"},
        {"grp": "F", "name_en": "GuardCompile (Ours)", "name_zh": "GuardCompile（本文）", "sr": 100.0, "ci": [83.9, 100.0], "count": "20/20", "score": 100.0, "calls": 2.75, "time_s": 115.6, "p_vs_f": "—", "color": "#245FA0", "ours": True},
        {"grp": "B", "name_en": "Always-Teacher (Oracle)", "name_zh": "逐段教师监督 (Oracle)", "sr": 100.0, "ci": [56.6, 100.0], "count": "5/5", "score": 100.0, "calls": 75.20, "time_s": 1254.6, "p_vs_f": "—", "color": "#BC3434", "oracle": True},
    ]

    real_r2 = [
        {"grp": "A", "name_en": "Pure π0.5 (LoRA)", "name_zh": "纯 π0.5 策略", "sr": 20.0, "ci": [7.0, 45.2], "count": "3/15", "rules": "3 / 0 / 0", "score": 46.0, "calls": 0.00, "time_s": 88.6, "p_vs_f": "0.0039", "color": "#64748B"},
        {"grp": "G", "name_en": "VLA-Corrector (LVM)", "name_zh": "VLA-Corrector (视觉监控)", "sr": 33.3, "ci": [15.2, 58.3], "count": "5/15", "rules": "4 / 1 / 0", "score": 55.3, "calls": 0.00, "time_s": 88.9, "p_vs_f": "0.0156", "color": "#8B5CF6"},
        {"grp": "E", "name_en": "Periodic Review (k=8)", "name_zh": "等预算定期审核 (k=8)", "sr": 33.3, "ci": [15.2, 58.3], "count": "5/15", "rules": "4 / 1 / 0", "score": 53.3, "calls": 4.27, "time_s": 140.6, "p_vs_f": "0.0156", "color": "#F59E0B"},
        {"grp": "S2R", "name_en": "Sim-to-Real (Zero-Shot)", "name_zh": "零样本 Sim-to-Real", "sr": 33.3, "ci": [15.2, 58.3], "count": "5/15", "rules": "4 / 1 / 0", "score": 55.3, "calls": 4.60, "time_s": 148.5, "p_vs_f": "0.0156", "color": "#14B8A6"},
        {"grp": "F", "name_en": "GuardCompile (Ours)", "name_zh": "GuardCompile（本文）", "sr": 80.0, "ci": [54.8, 93.0], "count": "12/15", "rules": "5 / 3 / 4", "score": 90.0, "calls": 4.67, "time_s": 151.2, "p_vs_f": "—", "color": "#245FA0", "ours": True},
        {"grp": "B", "name_en": "Always-Teacher (Oracle)", "name_zh": "逐段教师监督 (Oracle)", "sr": 100.0, "ci": [61.0, 100.0], "count": "6/6", "rules": "2 / 2 / 2", "score": 100.0, "calls": 66.83, "time_s": 841.4, "p_vs_f": "—", "color": "#BC3434", "oracle": True},
    ]

    # Canonical Simulation 5-Task Table II (v5; Phase B --mode v6 will override from audit_paper_stats.json)
    sim_main = [
        {"grp": "A", "name_en": "Pure π0.5 (Student Only)", "name_zh": "纯 π0.5 策略", "sr": 36.7, "ci": [21.9, 54.5], "score": 42.8, "calls": 0.00, "skills": 0.00, "override": 0.0, "wait_s": 0.0, "cost": 0.000, "p1_sr": 55.6, "p2_sr": 8.3, "tasks": [100, 50, 17, 17, 0]},
        {"grp": "B'", "name_en": "Stateless Teacher (Per-Chunk)", "name_zh": "无状态逐段教师", "sr": 33.3, "ci": [19.2, 51.2], "score": 41.0, "calls": 75.27, "skills": 0.00, "override": 17.3, "wait_s": 1022.2, "cost": 1.568, "p1_sr": 44.4, "p2_sr": 16.7, "tasks": [83, 50, 0, 17, 17]},
        {"grp": "C", "name_en": "Compiled Guards+Skills (0 LLM)", "name_zh": "零 LLM 编译守卫+技能", "sr": 40.0, "ci": [24.6, 57.7], "score": 43.2, "calls": 0.00, "skills": 0.33, "override": 0.0, "wait_s": 0.0, "cost": 0.000, "p1_sr": 55.6, "p2_sr": 16.7, "tasks": [100, 33, 33, 33, 0]},
        {"grp": "G", "name_en": "VLA-Corrector (LVM Only)", "name_zh": "VLA-Corrector (纯视觉监控)", "sr": 43.3, "ci": [27.4, 60.8], "score": 50.2, "calls": 0.00, "skills": 0.00, "override": 13.1, "wait_s": 0.0, "cost": 0.000, "p1_sr": 66.7, "p2_sr": 8.3, "tasks": [100, 83, 17, 17, 0]},
        {"grp": "D", "name_en": "Uncertainty Trigger (N=5)", "name_zh": "不确定性触发 (N=5)", "sr": 33.3, "ci": [19.2, 51.2], "score": 39.2, "calls": 5.20, "skills": 0.00, "override": 0.8, "wait_s": 46.3, "cost": 0.231, "p1_sr": 44.4, "p2_sr": 16.7, "tasks": [100, 33, 0, 33, 0]},
        {"grp": "E", "name_en": "Periodic Review (Equal Budget)", "name_zh": "等预算定期审核", "sr": 43.3, "ci": [27.4, 60.8], "score": 47.8, "calls": 7.47, "skills": 0.00, "override": 0.8, "wait_s": 88.7, "cost": 0.360, "p1_sr": 61.1, "p2_sr": 16.7, "tasks": [100, 50, 33, 33, 0]},
        {"grp": "G+", "name_en": "VLA-Corrector + Teacher", "name_zh": "VLA-Corrector + 教师", "sr": 43.3, "ci": [27.4, 60.8], "score": 49.2, "calls": 11.93, "skills": 0.00, "override": 2.5, "wait_s": 105.9, "cost": 0.564, "p1_sr": 66.7, "p2_sr": 8.3, "tasks": [100, 83, 17, 17, 0]},
        {"grp": "F", "name_en": "GuardCompile (Ours, K=8)", "name_zh": "GuardCompile（本文，K=8）", "sr": 46.7, "ci": [30.2, 63.9], "score": 51.3, "calls": 9.87, "skills": 0.57, "override": 3.1, "wait_s": 123.1, "cost": 0.520, "p1_sr": 61.1, "p2_sr": 25.0, "tasks": [100, 67, 17, 50, 0], "ours": True},
        {"grp": "B", "name_en": "GPT-as-Policy (Per-Chunk Oracle)", "name_zh": "GPT-as-Policy（逐段教师）", "sr": 46.7, "ci": [30.2, 63.9], "score": 55.8, "calls": 66.57, "skills": 0.00, "override": 15.6, "wait_s": 1052.2, "cost": 2.876, "p1_sr": 50.0, "p2_sr": 41.7, "tasks": [67, 50, 33, 50, 33], "oracle": True},
    ]

    guard_fidelity = [
        {"label_en": "Combined (L0, built-in)", "label_zh": "组合守卫 (L0 内置)", "rec": 0.0, "prec": 0.0, "far": 0.1, "pre_irrec": 8.3, "delay": 20.0, "lat_ms": 0.04},
        {"label_en": "Combined (L2)", "label_zh": "组合守卫 (L2)", "rec": 3.4, "prec": 73.5, "far": 0.7, "pre_irrec": 44.0, "delay": 8.9, "lat_ms": 0.15},
        {"label_en": "Combined (L4)", "label_zh": "组合守卫 (L4)", "rec": 9.2, "prec": 77.5, "far": 1.6, "pre_irrec": 76.0, "delay": 10.6, "lat_ms": 0.35},
        {"label_en": "Outcome Guards (L5)", "label_zh": "结果守卫 (L5)", "rec": 12.7, "prec": 18.5, "far": 3.5, "pre_irrec": None, "delay": 7.3, "lat_ms": 0.64},
        {"label_en": "Intent Guards (L5)", "label_zh": "意图守卫 (L5)", "rec": 25.8, "prec": 65.1, "far": 7.7, "pre_irrec": None, "delay": 7.3, "lat_ms": 0.64},
        {"label_en": "Combined (L5, esc.-incl.)", "label_zh": "组合守卫 (L5 含升级)", "rec": 29.8, "prec": 67.6, "far": 8.6, "pre_irrec": 96.0, "delay": 7.3, "lat_ms": 0.64, "ours": True},
        {"label_en": "Combined (L5, hard-only)", "label_zh": "组合守卫 (L5 仅硬报警)", "rec": 19.0, "prec": 83.0, "far": 2.3, "pre_irrec": 96.0, "delay": 7.3, "lat_ms": 0.64},
        {"label_en": "Live Shadow Audit (709 segs)", "label_zh": "在线影子教师审计 (709 段)", "rec": 40.8, "prec": 95.6, "far": 1.6, "pre_irrec": 88.9, "delay": None, "lat_ms": 1.78},
    ]

    site_data = {
        "meta": {
            "dataset_version": f"v5-with-v6-audit" if args.mode == "v5" else "v6-final",
            "anonymous_mode": True,
            "venue": {"en": "IEEE RA-L 2026 · Project Companion Page", "zh": "IEEE RA-L 2026 · 科研项目主页"},
            "title": {
                "short": "Teach Once, Compile Forever",
                "main_en": "Teach Once, Compile Forever",
                "sub_en": "Compiling LLM Supervision of VLA Policies into Executable Guards and Bounded Correction Skills",
                "main_zh": "一次教导，永久编译",
                "sub_zh": "将 VLA 策略的 LLM 在线监督编译为可执行守卫与有界局部修复技能",
            },
            "method_name": "GuardCompile",
            "authors": [
                {"name_en": "Anonymous Author 1*", "name_zh": "匿名作者 1*", "affil": "1"},
                {"name_en": "Anonymous Author 2*", "name_zh": "匿名作者 2*", "affil": "1"},
                {"name_en": "Anonymous Author 3", "name_zh": "匿名作者 3", "affil": "1"},
            ],
            "affiliations": [
                {"id": "1", "en": "Affiliation Withheld for Review (Placeholder)", "zh": "审稿阶段单位占位（后续一键替换为正式单位）"},
            ],
            "links": {
                "paper": "#bibtex",
                "code_sim": "#compiler-audit",
                "code_real": "#compiler-audit",
                "video": "#overview-modal",
                "github_placeholder": True,
            },
            "bibtex": (
                "@article{guardcompile2026,\n"
                "  title   = {Teach Once, Compile Forever: Compiling LLM Supervision of VLA Policies\n"
                "             into Executable Guards and Bounded Correction Skills},\n"
                "  author  = {Author, First and Author, Second and Author, Senior},\n"
                "  journal = {IEEE Robotics and Automation Letters (RA-L)},\n"
                "  year    = {2026},\n"
                "  note    = {Under Review}\n"
                "}"
            ),
        },
        "headline_stats": [
            {"value": "100% / 80%", "label_en": "Real-Robot SR (R1 / R2)", "label_zh": "真机成功率 (R1 / R2)", "sub_en": "176 blind trials · 0 paired losses", "sub_zh": "176 局盲测 · 0 配对败场", "accent": "blue"},
            {"value": "−85% ~ −96%", "label_en": "LLM Calls Reduced", "label_zh": "LLM 调用压缩幅度", "sub_en": "vs. Per-Chunk Oracle Supervision", "sub_zh": "对比逐段 VLM 监督", "accent": "green"},
            {"value": "5.6× – 10.9×", "label_en": "Physical Speedup", "label_zh": "真机挂钟提速", "sub_en": "20.9 min → 1.9 min / ep (R1)", "sub_zh": "20.9 分 → 1.9 分 / 局 (R1)", "accent": "amber"},
            {"value": "0.59–0.94 ms", "label_en": "Deterministic Guard", "label_zh": "纯 Python 守卫耗时", "sub_en": "98.5%–100% real alarms fixed locally", "sub_zh": "98.5%–100% 真机异常零 LLM 本地修复", "accent": "violet"},
        ],
        "real_robot": {
            "total_rollouts": 231,
            "eval_trials": 176,
            "explore_trials": 55,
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
                {"vs": "Sim-to-Real on R2", "record": "7–0", "p": "0.0156"},
            ],
            "r1": real_r1,
            "r2": real_r2,
            "writeback_r1": [
                {"round": "R0 (lib.r0)", "n": 9, "sr": 77.8, "ci": [45.3, 93.7], "calls": 2.67, "time_s": 130.6},
                {"round": "R1 (lib.r1)", "n": 8, "sr": 75.0, "ci": [40.9, 92.9], "calls": 6.38, "time_s": 197.2},
                {"round": "R2 (lib.r2)", "n": 8, "sr": 100.0, "ci": [67.6, 100.0], "calls": 3.38, "time_s": 131.6},
                {"round": "Eval (lib.r3)", "n": 20, "sr": 100.0, "ci": [83.9, 100.0], "calls": 2.75, "time_s": 115.6},
            ],
            "writeback_r2": [
                {"round": "R0 (lib.r0)", "n": 12, "sr": 25.0, "ci": [8.9, 53.2], "calls": 5.50, "time_s": 164.9},
                {"round": "R1 (lib.c1)", "n": 9, "sr": 66.7, "ci": [35.4, 87.9], "calls": 5.22, "time_s": 196.7},
                {"round": "R2 (lib.c2)", "n": 9, "sr": 88.9, "ci": [56.5, 98.0], "calls": 5.11, "time_s": 171.4},
                {"round": "Eval (lib.c3)", "n": 15, "sr": 80.0, "ci": [54.8, 93.0], "calls": 4.67, "time_s": 151.2},
            ],
        },
        "simulation": {
            "total_episodes": 909,
            "n_per_group": 30,
            "task_names_en": ["Bottles (P1)", "Clothes (P1)", "Tower (P1)", "Classify (P2)", "Swap (P2)"],
            "task_names_zh": ["高筒投瓶 (P1)", "折叠衣物 (P1)", "木块搭塔 (P1)", "三篮分拣 (P2)", "交换木块 (P2)"],
            "main_table": sim_main,
            "guard_fidelity": guard_fidelity,
            "writeback_sim": {
                "rounds": ["r=0 (L0)", "r=1 (L1)", "r=2 (L2)", "r=3 (L3)", "r=4 (L4)", "r=5 (L5)"],
                "gated_sr": [30.0, 35.0, 45.0, 50.0, 50.0, 45.0],
                "ungated_sr": [30.0, 30.0, 35.0, 45.0, 35.0, 45.0],
                "gated_calls": [9.55, 7.65, 8.95, 7.60, 7.75, 8.90],
                "ungated_calls": [9.55, 7.75, 11.15, 8.90, 9.00, 12.70],
            },
            "ablations": [
                {"label_en": "− Outcome Guards", "label_zh": "去掉结果守卫", "delta_sr": 0.0, "delta_score": -1.0, "note_en": "46.7% SR · −1.0 Score", "note_zh": "46.7% SR · −1.0 分"},
                {"label_en": "− Heartbeat (K=∞)", "label_zh": "去掉心跳 (K=∞)", "delta_sr": -3.4, "delta_score": -2.8, "note_en": "43.3% SR · 1.9 calls/ep", "note_zh": "43.3% SR · 1.9 次/局"},
                {"label_en": "− Intent Guards", "label_zh": "去掉意图守卫", "delta_sr": -6.7, "delta_score": -4.6, "note_en": "40.0% SR · −4.6 Score", "note_zh": "40.0% SR · −4.6 分"},
                {"label_en": "− Tier-2 Skills", "label_zh": "去掉有界技能", "delta_sr": -6.7, "delta_score": -5.3, "note_en": "40.0% SR · +46% wait", "note_zh": "40.0% SR · 等待 +46%"},
                {"label_en": "− 5-Gate Filter", "label_zh": "去掉五门过滤", "delta_sr": -10.0, "delta_score": -8.9, "note_en": "36.7% SR · +55% wait", "note_zh": "36.7% SR · 等待 +55%"},
                {"label_en": "− Stateful Memory", "label_zh": "去掉情景记忆 (B')", "delta_sr": -13.4, "delta_score": -10.3, "note_en": "33.3% SR · κ=0.14", "note_zh": "33.3% SR · κ=0.14"},
            ],
        },
        "latency_breakdown": {
            "real_guard_r1_ms": 0.59,
            "real_guard_r2_ms": 0.94,
            "real_pi05_ms": 166.0,
            "real_dino_ms": 148.0,
            "real_llm_s": 17.0,
            "sim_bench": latency_raw,
        },
        "v6_audit": v6_audit,
        "code_modules": code_modules,
        "figures": figures,
        "videos": {
            "hero_teaser": {"src": "./media/videos/hero_teaser.mp4", "poster": "./media/posters/hero_teaser.jpg"},
            "overview_full": {"src": "./media/videos/overview_full.mp4", "poster": "./media/posters/overview_full.jpg"},
            "r1_race": {"src": "./media/videos/real_r1_race_F_vs_B.mp4", "poster": "./media/posters/real_r1_race_F_vs_B.jpg"},
            "r1_spotlight": {"src": "./media/videos/real_r1_spotlight_F.mp4", "poster": "./media/posters/real_r1_spotlight_F.jpg"},
            "r1_quads": [
                {"id": "L3", "label_en": "Layout L3 (All 3 Baselines Fail → Ours 100%)", "label_zh": "布局 L3（三基线全败 → 本文 100% 救回）", "src": "./media/videos/real_r1_quad_L3.mp4", "poster": "./media/posters/real_r1_quad_L3.jpg"},
                {"id": "L4", "label_en": "Layout L4 (Empty Grasp Reopen + Nudge)", "label_zh": "布局 L4（空抓重开 + 居中推入双技能）", "src": "./media/videos/real_r1_quad_L4.mp4", "poster": "./media/posters/real_r1_quad_L4.jpg"},
                {"id": "L3_b2", "label_en": "Block 2 · Layout L3 (Paired Replication)", "label_zh": "区组 2 · 布局 L3（严格配对复现）", "src": "./media/videos/real_r1_quad_b2L3.mp4", "poster": "./media/posters/real_r1_quad_b2L3.jpg"},
            ],
            "r2_rules": [
                {
                    "id": "ruleA", "rule": "Rule A", "status": "success",
                    "title_en": "Rule A · Nominal Semantic Sorting",
                    "title_zh": "规则 A · 标准语义三篮分拣",
                    "mapping_en": "Carton → Blue · Bottle → Red · Block → Yellow",
                    "mapping_zh": "酸奶盒 → 蓝篮 · 益力多 → 红篮 · 木块 → 黄篮",
                    "desc_en": "5/5 (100%) success. Sub-millisecond guards verify every bin corridor with zero LLM overhead on nominal segments.",
                    "desc_zh": "5/5（100%）成功率。亚毫秒级守卫校验每个篮口走廊，正常段零 LLM 耗时直接放行。",
                    "src": "./media/videos/real_r2_ruleA.mp4", "poster": "./media/posters/real_r2_ruleA.jpg",
                },
                {
                    "id": "ruleB", "rule": "Rule B", "status": "success",
                    "title_en": "Rule B · Carton ↔ Bottle Swapped (Tier-2 Reroute)",
                    "title_zh": "规则 B · 酸奶盒与瓶子目标互换（Tier-2 改道）",
                    "mapping_en": "Carton → Red · Bottle → Blue · Block → Yellow",
                    "mapping_zh": "酸奶盒 → 红篮 · 益力多 → 蓝篮 · 木块 → 黄篮",
                    "desc_en": "Pure π0.5 gets 0/5 due to Rule-A habit bias. GuardCompile intercepts wrong-basket trajectories in 0.94 ms and executes bounded local rerouting.",
                    "desc_zh": "纯 π0.5 受规则 A 习惯偏置影响仅 0/5。GuardCompile 以 0.94 ms 拦截错篮轨迹并本地有界改道。",
                    "src": "./media/videos/real_r2_ruleB.mp4", "poster": "./media/posters/real_r2_ruleB.jpg",
                },
                {
                    "id": "ruleC", "rule": "Rule C", "status": "success",
                    "title_en": "Rule C · Bottle ↔ Block Swapped (4/5 vs. 0/5 All Baselines)",
                    "title_zh": "规则 C · 瓶子与木块互换（4/5 vs 全基线 0/5）",
                    "mapping_en": "Carton → Blue · Bottle → Yellow · Block → Red",
                    "mapping_zh": "酸奶盒 → 蓝篮 · 益力多 → 黄篮 · 木块 → 红篮",
                    "desc_en": "Every non-oracle baseline (A, G, E, S2R) scores 0/5 on Rule C. GuardCompile reaches 80% (4/5) with 98.5% of alarms resolved locally.",
                    "desc_zh": "全部非 Oracle 基线（A/G/E/S2R）在规则 C 均为 0/5。本文达 80%（4/5），98.5% 异常零 LLM 化解。",
                    "src": "./media/videos/real_r2_ruleC.mp4", "poster": "./media/posters/real_r2_ruleC.jpg",
                },
            ],
            "r2_extra": [
                {
                    "id": "r2_fast_A", "tag_en": "Rule A · Fast Path (69 s)", "tag_zh": "规则 A · 快速通道 (69 s)",
                    "title_en": "Uninterrupted Dual-Arm Nominal Execution",
                    "title_zh": "流畅双臂零干扰分拣实拍",
                    "src": "./media/videos/real_r2_extra_fastA.mp4", "poster": "./media/posters/real_r2_extra_fastA.jpg",
                },
                {
                    "id": "r2_slip_fail", "tag_en": "Baseline Blind Spot", "tag_zh": "基线语义盲区实证",
                    "title_en": "Why Visual Monitors Fail: Smooth Rule-A Habit Slip (Both in Blue)",
                    "title_zh": "视觉监控为何失效：动作流畅却双双投入错篮",
                    "src": "./media/videos/real_r2_baseline_slip.mp4", "poster": "./media/posters/real_r2_baseline_slip.jpg",
                },
            ],
            "s2r": [
                {
                    "id": "s2r_L0", "title_en": "Zero-Shot Sim-to-Real · Layout L0", "title_zh": "零样本 Sim-to-Real · 布局 L0",
                    "desc_en": "Simulation library robodojo.v5 deployed directly onto PiPER X with 0 real demos/compilation (+30 pp over pure π0.5).",
                    "desc_zh": "仿真编译库 robodojo.v5 零样本直上 PiPER X（较纯 π0.5 提升 +30 pp 至 80%）。",
                    "src": "./media/videos/real_s2r_L0.mp4", "poster": "./media/posters/real_s2r_L0.jpg",
                },
                {
                    "id": "s2r_L2", "title_en": "Zero-Shot Sim-to-Real · Layout L2", "title_zh": "零样本 Sim-to-Real · 布局 L2",
                    "desc_en": "Shared observation/FK/safety contract enables direct rim-clearance transfer across different bimanual embodiments.",
                    "desc_zh": "统一观测/运动学/安全契约实现跨构型双臂（ARX-X5 → PiPER X）直接迁移。",
                    "src": "./media/videos/real_s2r_L2.mp4", "poster": "./media/posters/real_s2r_L2.jpg",
                },
            ],
            "sim_tasks": [
                {
                    "id": "sim_bottles", "phase": "phase1", "sr": "100%", "calls": "5 calls · 4 skills",
                    "title_en": "Put Bottles into Dustbin", "title_zh": "高筒投瓶（物理几何）",
                    "desc_en": "Tier-1 intent guard intercepts low bin-rim crossings and triggers local +2.5 cm rim-lift repairs (0 LLM).",
                    "desc_zh": "意图守卫拦截低净空桶沿穿越，本地触发 +2.5 cm 抬升修复（0 LLM 调用）。",
                    "src": "./media/videos/sim_put_bottles.mp4", "poster": "./media/posters/sim_put_bottles.jpg",
                },
                {
                    "id": "sim_classify", "phase": "phase2", "sr": "50% (=Oracle)", "calls": "15 calls · 2 skills",
                    "title_en": "Classify Objects into 3 Baskets", "title_zh": "长视野三篮分类（语义/记忆）",
                    "desc_en": "Matches Oracle B at 5.4× fewer calls; handles 74% of segments locally while G+ collapses to 17%.",
                    "desc_zh": "以 5.4× 更少调用打平 Oracle B；74% 段数本地快速放行，而 G+ 仅 17%。",
                    "src": "./media/videos/sim_classify_objects.mp4", "poster": "./media/posters/sim_classify_objects.jpg",
                },
                {
                    "id": "sim_clothes", "phase": "phase1", "sr": "67%", "calls": "2 calls",
                    "title_en": "Fold Clothes Neatly", "title_zh": "柔性衣物折叠（形变物体）",
                    "desc_en": "Deformable bimanual folding accelerated via sparse heartbeat checks (only 2 LLM calls vs. 52 for Oracle B).",
                    "desc_zh": "柔性双臂折衣任务仅需 2 次稀疏 LLM 心跳检查即可完成（Oracle B 需 52 次）。",
                    "src": "./media/videos/sim_fold_clothes.mp4", "poster": "./media/posters/sim_fold_clothes.jpg",
                },
                {
                    "id": "sim_tower", "phase": "phase1", "sr": "17% (seed 4)", "calls": "5 calls",
                    "title_en": "Build a Tower", "title_zh": "精密木块搭塔（高接触精度）",
                    "desc_en": "Compiled grasp and proposal-freeze guards catch stalls and verify upper-plank alignment before roof placement.",
                    "desc_zh": "抓取与提案冻结守卫捕获停滞并校验上层木板对准，确保塔身稳定落位。",
                    "src": "./media/videos/sim_build_tower.mp4", "poster": "./media/posters/sim_build_tower.jpg",
                },
                {
                    "id": "sim_swap", "phase": "phase2", "sr": "Event-Audit", "calls": "9 calls vs 67.5 B",
                    "title_en": "Swap Blocks Across Mats", "title_zh": "垫间木块交换（短视野相位边界）",
                    "desc_en": "Opt-in proprioceptive pre-release audit detects jaw-opening transitions before premature drops (−86% calls vs. B).",
                    "desc_zh": "本体感觉预释放审计在夹爪过早张开前精准介入，较 Oracle B 减少 86% 调用。",
                    "src": "./media/videos/sim_swap_blocks.mp4", "poster": "./media/posters/sim_swap_blocks.jpg",
                },
                {
                    "id": "sim_compare", "phase": "compare", "sr": "F ✓ vs G+ ✗", "calls": "10 vs 27 calls",
                    "title_en": "Paired Compare: GuardCompile vs. VLA-Corrector+",
                    "title_zh": "同种子配对对比：GuardCompile vs. VLA-Corrector+",
                    "desc_en": "Exact same held-out seed (Classify Objects seed 5): GuardCompile succeeds with 10 calls; G+ fails despite 27 calls.",
                    "desc_zh": "同一未见测试种子（三篮分类 seed 5）：GuardCompile 仅 10 次调用成功，G+ 耗费 27 次仍失败。",
                    "src": "./media/videos/sim_compare_F_vs_Gplus.mp4", "poster": "./media/posters/sim_compare_F_vs_Gplus.jpg",
                },
            ],
        },
        "traces_index": [
            {"id": "real_r1_L3_nudge", "domain": "real", "title_en": "Real R1 (L3) · Double Tier-2 Nudge Rescue", "title_zh": "真机 R1 (L3) · 双次 Tier-2 推入救回", "file": "./data/traces/real_r1_L3_nudge.json"},
            {"id": "real_r1_L4_combo", "domain": "real", "title_en": "Real R1 (L4) · Empty-Grasp Reopen + Nudge", "title_zh": "真机 R1 (L4) · 空抓重开 + 推入组合", "file": "./data/traces/real_r1_L4_combo.json"},
            {"id": "real_r2_ruleC_reroute", "domain": "real", "title_en": "Real R2 (Rule C) · 9× Semantic Reroute + Handoff", "title_zh": "真机 R2 (规则 C) · 9 次语义改道 + 跨臂交接", "file": "./data/traces/real_r2_ruleC_reroute.json"},
            {"id": "real_r2_ruleB_reroute", "domain": "real", "title_en": "Real R2 (Rule B) · 5× Local Semantic Reroute", "title_zh": "真机 R2 (规则 B) · 5 次本地语义改道", "file": "./data/traces/real_r2_ruleB_reroute.json"},
            {"id": "sim_bottles_s2", "domain": "sim", "title_en": "Sim Bottles (seed 2) · 4× Rim-Clearance Lift", "title_zh": "仿真投瓶 (seed 2) · 4 次桶沿净空抬升", "file": "./data/traces/sim_bottles_s2.json"},
        ],
    }

    out_path = SITE_ROOT / "data/site_data.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(site_data, f, ensure_ascii=False, indent=2)
    print(f"[OK] Wrote {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")
    print(f"[OK] Optimized {len(figures)} paper figures to WebP; loaded {len(code_modules)} real compiled code modules.")
    print(f"[OK] Loaded v6 audit: {v6_audit.get('total_candidates', 0)} candidates ({v6_audit.get('admitted_count', 0)} admitted, {v6_audit.get('rejected_count', 0)} rejected).")


if __name__ == "__main__":
    main()
