// Bilingual (EN / ZH) static UI strings & helper
export const I18N = {
  en: {
    nav_overview: "Overview",
    nav_method: "Method",
    nav_race: "10.9× Race",
    nav_real: "Real Robot",
    nav_trace: "Trace Player",
    nav_sim: "Simulation",
    nav_code: "Compiled Code",
    nav_results: "Results",
    nav_bibtex: "BibTeX",

    btn_paper: "Paper (PDF Soon)",
    btn_video: "Watch 2-Min Overview",
    btn_code: "Compiled Library",
    btn_race: "10.9× Speed Race",
    btn_bibtex: "BibTeX",
    teaser_watch_full: "Watch Full 2-Min Overview",

    tldr_label: "TL;DR",
    tldr_body:
      "Instead of querying a slow VLM at every action-chunk boundary (where >85% of calls only confirm nominal VLA motion), GuardCompile distills online LLM supervision logs into auditable, sub-millisecond Python outcome/intent guards and parameterized bounded correction skills (≤5 cm, ≤0.35 rad) admitted via five anti-pollution gates — keeping the VLA frozen while matching continuous supervision at 5.6×–10.9× real-robot speedup.",
    abstract_title: "Abstract & Motivation",
    abstract_body:
      "Dual-system robot control pairs fast vision-language-action (VLA) policies (System 1, e.g., π0.5 at 0.17 s/chunk) with deliberative foundation-model supervisors (System 2, 14–20 s/review). Yet auditing every action boundary is prohibitively slow and expensive — up to 20.9 min/episode on hardware. GuardCompile harvests structured online teacher decision records as label-free supervision to compile only when to intervene and how to repair recurring failures locally. Across 909 live RoboDojo episodes and 231 unattended dual-arm AgileX PiPER X rollouts (176 paired blind trials, zero human interventions), GuardCompile achieves 100.0% on geometric bin-drop (R1) and 80.0% on 3-rule semantic sorting (R2), cutting LLM queries by 85.2%–96.3% and defeating Pure π0.5, Periodic Review, VLA-Corrector, and zero-shot Sim-to-Real with zero paired physical losses (p ≤ 0.00098).",

    paradigm_1_title: "Per-Chunk LLM Supervision",
    paradigm_1_sub: "e.g., GPT-as-Policy",
    paradigm_1_desc: "Audits every chunk boundary with heavy VLM calls. High ceiling, but 66–75 calls/ep and up to 20.9 min waiting time where >85% of reviews merely approve nominal motion.",
    paradigm_2_title: "Full-Policy Code Compilation",
    paradigm_2_sub: "e.g., RAX / CaP-X",
    paradigm_2_desc: "Synthesizes entire robot controllers from scratch. Re-derives contact-rich visuomotor dexterity at massive exploration cost without verified per-chunk guardrails.",
    paradigm_3_title: "GuardCompile (Ours)",
    paradigm_3_sub: "Supervision Compilation · Frozen VLA",
    paradigm_3_desc: "Keeps π0.5 frozen and compiles only sub-millisecond sensor-only guards + bounded local repairs admitted through 5 anti-pollution gates. Fast, auditable, rollback-ready.",

    method_kicker: "Interactive Method",
    method_title: "Three-Tier Online Loop & Five-Gate Offline Compiler",
    method_desc: "Explore how sub-millisecond sensor-only guards route every chunk boundary online, and how five validation gates prevent skill-library pollution offline.",
    method_tab_online: "Online Three-Tier Router",
    method_tab_offline: "Offline 5-Gate Compiler",
    method_tab_arch: "Full Architecture Diagram (Fig. 3)",

    race_kicker: "Wall-Clock Speedup",
    race_title: "10.9× Faster on Hardware · Zero Paired Losses",
    race_desc: "Side-by-side real-time comparison on the exact same physical layout (AgileX PiPER X, zero human interventions). GuardCompile finishes both bottles in 1:20 with 2 LLM calls while Always-Teacher spends 13:29 waiting on 52 per-chunk VLM calls.",
    quad_title: "Paired 4-Method Comparison (Pure π0.5 · VLA-Corrector · Periodic · GuardCompile)",
    quad_desc: "Switch physical layouts below. On Layout L3, all three baselines fail while GuardCompile resolves near-rim hovers locally via sk_nudge_into_bin.",

    real_kicker: "Physical Dual-Arm AgileX PiPER X",
    real_title: "176 Paired Blind Trials · 0 Human Interventions",
    real_desc: "Evaluated on a 0.29 mm ChArUco-calibrated dual-arm PiPER X workstation (30 Hz ROS 2 damped-IK, Head D435i + Dual Wrist D405). Comparing geometric R1 vs. 3-rule semantic R2 exposes the semantic blind spot of latent visual monitors.",
    r1_block_title: "Task R1: Geometric Bin-Drop (16 cm Rim) — 100.0% (20/20)",
    r1_block_desc: "0.59 ms median guard latency · 18/18 anomalies resolved locally (0 LLM) · 10.9× faster than Oracle B.",
    r2_block_title: "Task R2: 3-Rule Language Semantic Sort (11 cm Rim) — 80.0% (12/15)",
    r2_block_desc: "Rule-A habit slips look kinematically smooth: VLA-Corrector fires on only 2/661 segments (0.3%) and collapses to 33.3% (0/5 Rule C). GuardCompile compiles semantic guards in 3 write-back rounds to hit 80.0% with 98.5% local resolution.",
    s2r_block_title: "Zero-Shot Sim-to-Real Transfer (ARX-X5 Sim → PiPER X Real)",
    s2r_block_desc: "Sharing the exact sensor-only observation, URDF FK, and safety contract lets robodojo.v5 deploy zero-shot onto real hardware, lifting Task R1 by +30.0 pp to 80.0% (8/10) with zero real-robot compilation.",

    trace_kicker: "Interactive Multi-View Replay",
    trace_title: "Inspect Real Per-Segment Decision Records",
    trace_desc: "Scrub segment by segment through actual saved Head + Dual-Wrist observations, guard verdicts, compiled skill triggers, and cumulative LLM calls.",

    sim_kicker: "909 Live RoboDojo Episodes",
    sim_title: "Five Bimanual Benchmarks Across Physical & Semantic Regimes",
    sim_desc: "All three camera feeds (1920×360 sensors.mp4) recomposed with live decision-record timelines. Zero simulator ground truth — strictly sensor-only RGB + DINO 3D + URDF FK.",

    code_kicker: "Transparent Compilation · Zero Black Box",
    code_title: "Inspect Actual Compiled Python Guards, Skills & 5-Gate Audit",
    code_desc: "Every compiled guard and bounded correction skill is human-auditable Python. Inspect admitted modules from real & simulated libraries alongside a real candidate caught and blocked by Gate 2.",
    audit_table_title: "Autonomous v6 Compilation Audit Log (0 Human Code Edits in Simulation)",
    audit_table_desc: "Real automated compilation telemetry across 5 candidate clusters evaluated over 1,710 validation records. Gate 2 caught a broken rim-clearance v1 candidate before it could pollute the library; automatic re-synthesis produced v2 (15/15 unit tests passed).",

    results_kicker: "Quantitative Evaluation",
    results_title: "Main Results, Continual Write-Back & Latency Breakdown",
    results_desc: "Interactive publication charts and full paired benchmark tables covering 176 physical blind trials and 909 simulation episodes.",
    res_tab_charts: "Interactive Charts",
    res_tab_tables: "Publication Tables",
    res_tab_figs: "Paper Figures (Fig. 1–9)",

    lim_kicker: "Honest Scope & Boundaries",
    lim_title: "Limitations & Failure Modes",
    lim_desc: "Clear engineering boundaries identified across 1,140 total physical and simulated rollouts.",

    bib_kicker: "Citation & Resources",
    bib_title: "BibTeX & Reproducibility",
    bib_copy: "Copy BibTeX",
    bib_copied: "Copied!",
    footer_note:
      "GuardCompile Project Page · Built with zero external CDN dependencies for fast global access. Template inspired by CaP-X, CoPa, and RAX.",
  },

  zh: {
    nav_overview: "总览",
    nav_method: "方法",
    nav_race: "10.9× 竞速",
    nav_real: "真机实测",
    nav_trace: "轨迹回放",
    nav_sim: "仿真实验",
    nav_code: "编译真码",
    nav_results: "定量结果",
    nav_bibtex: "引用",

    btn_paper: "论文 PDF（待公开）",
    btn_video: "观看 2 分钟完整片",
    btn_code: "查看编译库真码",
    btn_race: "10.9× 挂钟竞速",
    btn_bibtex: "BibTeX 引用",
    teaser_watch_full: "观看 2 分钟完整总览视频",

    tldr_label: "核心速览 (TL;DR)",
    tldr_body:
      "在“快 VLA + 慢 VLM”双系统控制中，逐段调用大模型会导致超过 85% 的查询仅在确认正常动作，真机单局耗时高达 20.9 分钟。GuardCompile 保持 π0.5 权重完全冻结，将在线 LLM 审核日志离线编译为亚毫秒级纯 Python 结果/意图守卫与有界局部修复技能（≤5 cm、≤0.35 rad），并通过五道防污染门控严格准入——以 5.6×–10.9× 的真机挂钟提速打平逐段教师监督。",
    abstract_title: "摘要与研究动机",
    abstract_body:
      "双系统具身控制结合了快速视觉-语言-动作策略（System 1，如 π0.5，0.17 秒/段）与深思熟虑的大模型监督者（System 2，14–20 秒/次）。但逐段审核成本高昂且延迟爆炸。GuardCompile 将在线教师结构化决策日志作为免标注监督，仅编译“何时介入”的纯传感器守卫与“如何局部修复”的参数化有界技能；运行时正常段走零 LLM 快速通道，已知异常由 Tier-2 本地技能立即救回，仅在不确定、新异常、停滞或心跳（K=8）时才升级至带情景记忆的教师。在 909 局 RoboDojo 仿真与 231 局双臂 AgileX PiPER X 真机实测（176 局严格配对盲测、0 人工介入）中，GuardCompile 在几何投瓶 R1 达 100.0%、三规则语义分拣 R2 达 80.0%，LLM 调用降低 85.2%–96.3%，相对全部非 Oracle 基线实现零配对败场（p ≤ 0.00098）。",

    paradigm_1_title: "逐段 LLM 在线监督",
    paradigm_1_sub: "如 GPT-as-Policy",
    paradigm_1_desc: "每个动作块边界都调用重量级 VLM。成功率上限高，但单局需 66–75 次调用、真机等待长达 20.9 分钟，超过 85% 的调用仅仅在放行正常执行。",
    paradigm_2_title: "全策略程序编译",
    paradigm_2_sub: "如 RAX / CaP-X",
    paradigm_2_desc: "从零合成完整 Python 控制器。需要极高的在线探索预算重新造轮子去学习灵巧手动作，且内嵌检测逻辑缺少系统化保真度验证。",
    paradigm_3_title: "GuardCompile（本文）",
    paradigm_3_sub: "监督编译 · 冻结 VLA 策略",
    paradigm_3_desc: "保持 π0.5 灵巧动作完全冻结，只编译亚毫秒级传感器守卫 + 有界局部修复技能，并经五道防污染门控严格准入。极速、可审计、可一键回滚。",

    method_kicker: "交互式方法剖析",
    method_title: "在线三层控制回路 × 离线五门防污染编译",
    method_desc: "点击切换不同运行场景，直观观察亚毫秒级守卫如何动态分流动作块，以及五道准入门控如何拦截劣质候选、杜绝技能库污染。",
    method_tab_online: "在线三层路由沙盘",
    method_tab_offline: "离线五门编译流水线",
    method_tab_arch: "完整系统架构图（图 3）",

    race_kicker: "实拍挂钟竞速对比",
    race_title: "真机提速 10.9× · 全程零配对败场",
    race_desc: "同一物理布局（AgileX PiPER X，0 人工介入）双成功实拍同步竞速：GuardCompile 仅用 1 分 20 秒、2 次调用完成双瓶投桶；逐段教师监督耗时 13 分 29 秒、等待 52 次 VLM 调用。",
    quad_title: "四方法严格配对同屏对比（Pure π0.5 · VLA-Corrector · Periodic · GuardCompile）",
    quad_desc: "切换不同标定布局。在布局 L3 上三个对比基线全部失败，唯有 GuardCompile 本地触发 sk_nudge_into_bin 实现 100% 救回。",

    real_kicker: "双臂 AgileX PiPER X 实机验证",
    real_title: "176 局配对盲测 · 0 人工介入",
    real_desc: "部署于 0.29 mm 手眼标定精度的双臂 PiPER X 工位（30 Hz ROS 2 阻尼 IK，头部 D435i + 双腕 D405）。对比几何任务 R1 与三规则语义任务 R2，清晰揭示了潜空间视觉监控的语义盲区。",
    r1_block_title: "任务 R1：16 cm 高筒几何投瓶 — 100.0%（20/20）",
    r1_block_desc: "0.59 ms 中位守卫延迟 · 18/18 异常零 LLM 本地化解 · 较 Always-Teacher 提速 10.9×。",
    r2_block_title: "任务 R2：三篮三规则语言语义分拣 — 80.0%（12/15）",
    r2_block_desc: "规则 A 习惯错投在视觉上完全流畅：VLA-Corrector 在 661 段中仅触发 2 次（0.3%）并暴跌至 33.3%（规则 C 为 0/5）。GuardCompile 经 3 轮真机编译写回飙升至 80.0%，98.5% 异常本地化解。",
    s2r_block_title: "零样本 Sim-to-Real 跨构型迁移（仿真 ARX-X5 → 真机 PiPER X）",
    s2r_block_desc: "依托完全统一的纯传感器观测、URDF 运动学与安全契约，仿真编译库 robodojo.v5 零样本直上实体机械臂，零真机编译即把 R1 推升 +30.0 pp 至 80.0%（8/10）。",

    trace_kicker: "交互式多视角轨迹回放器",
    trace_title: "逐段透视真实决策记录（Decision Records）",
    trace_desc: "点击或拖动底部彩色段级时间轴，同步查看真实保存的头部 + 双腕三视角图像、守卫判定、有界技能参数与累计 LLM 调用。",

    sim_kicker: "909 局 RoboDojo 仿真全评测",
    sim_title: "覆盖物理形变与长视野语义的五大双臂基准",
    sim_desc: "将原始 1920×360 三视角 sensors.mp4 重组为 16:9 广播级画面，实时同步 records.jsonl 段级路由条。全程纯传感器输入，零仿真特权真值。",

    code_kicker: "彻底打破“编译黑盒”",
    code_title: "直接审阅真实编译出的 Python 守卫、技能源码与五门审计",
    code_desc: "所有编译产物均为可读可审的纯 Python 代码。这里直接开放真机与仿真库真码，并透明展示一个被 Gate 2 拦截拒收的真实反例。",
    audit_table_title: "仿真 v6 全自治编译审计日志（全程 0 人工改码）",
    audit_table_desc: "在 1,710 条验证段上对 5 个自动编译候选簇的真实五门审计结果：Gate 2 成功拦截了单测失败的通用桶沿守卫 v1，防止污染技能库；随后自动重编译 v2（15/15 单测全过）方予准入。",

    results_kicker: "定量实验与统计显著性",
    results_title: "主实验结果、持续写回防污染与三段延迟拆解",
    results_desc: "所有交互图表与出版级表格直接由单一真相源 JSON 自动生成，涵盖 176 局真机配对盲测与 909 局仿真回放。",
    res_tab_charts: "交互式图表",
    res_tab_tables: "出版级数据表",
    res_tab_figs: "论文高清原图（图 1–9）",

    lim_kicker: "诚实边界与失败案例",
    lim_title: "局限性与适用边界",
    lim_desc: "基于 1,140 局真机与仿真全量实验总结的系统能力边界与改进方向。",

    bib_kicker: "引用与开源资源",
    bib_title: "BibTeX 引用与复现说明",
    bib_copy: "复制 BibTeX",
    bib_copied: "已复制！",
    footer_note:
      "GuardCompile 科研项目主页 · 零外部 CDN 依赖，国内外快速直连。页面结构融汇 CaP-X、CoPa 与 RAX 学术主页之长。",
  },
};

export function pick(obj, lang) {
  if (!obj) return "";
  if (typeof obj === "string") return obj;
  return obj[lang] ?? obj.en ?? "";
}

export function t(key, lang) {
  return (I18N[lang] && I18N[lang][key]) || I18N.en[key] || key;
}
