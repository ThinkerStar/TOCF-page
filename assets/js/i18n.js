// Bilingual (EN / ZH) static UI strings synced to the final IEEE RA-L manuscript
export const I18N = {
  en: {
    nav_overview: "Overview",
    nav_method: "Method",
    nav_race: "15.9× Race",
    nav_real: "Real Robot",
    nav_trace: "Trace Player",
    nav_sim: "Simulation",
    nav_code: "Compiled Code",
    nav_results: "Results",
    nav_bibtex: "BibTeX",

    btn_paper: "Paper (Anonymous PDF)",
    btn_video: "Watch 2-Min Overview",
    btn_code: "Compiled L4 Code",
    btn_race: "15.9× Speed Race",
    btn_bibtex: "BibTeX",
    teaser_watch_full: "Watch Full 2-Min Overview",

    tldr_label: "TL;DR · System 2 / 1 / 0 Coordination",
    tldr_body:
      "GuardCompile decouples policy weights from supervision by inserting a deterministic System 0 layer between a frozen VLA (System 1, π0.5) and a slow multimodal teacher (System 2, stateful VLM). Offline, a sandboxed coding agent compiles recurring teacher reviews into auditable Python guards and bounded Cartesian skills (≤5 cm, ≤0.35 rad) gated by five anti-pollution checks (zero manual edits in simulation). Online, <1.4 ms guard logic + Tier 2 skills resolve known failures locally — reaching 90%/67% on hardware at 0 LLM calls (7.6–15.9× faster than continuous review) and 100%/80% with sparse Tier 3 escalation (−93–96% calls, 5.6–10.9× faster).",
    abstract_title: "Abstract & Motivation",
    abstract_body:
      "Dual-system robot controllers pair a fast vision-language-action (VLA) policy (System 1, 0.17 s/chunk) with a slower multimodal foundation model (System 2, 14–20 s/review). Yet continuous per-chunk review approves the student on 75.9% of calls while waiting up to 17.7 min (sim) and 20.9 min (hardware) per episode. Across four rigid-body RoboDojo tasks (n=60/method, unified stateful GPT-6.3 Astra medium), GuardCompile (frozen L4: 22 guards, 11 skills) reaches 58.3% success — exceeding pure π0.5 (35.0%, +23.3 pp, two-sided p=0.0005) and five active baselines (41.7%–45.0%, +13.3–16.7 pp) with 85.5% fewer calls and 14.9× less wait than continuous review. On a dual-arm AgileX PiPER X (211 blind trials, zero human interventions), standalone zero-LLM local mode (C) hits 90.0% (R1) and 66.7% (R2) at 7.6–15.9× speedup, while three-tier GuardCompile (F) reaches 100% and 80% with zero paired losses to three baselines (pooled p<0.001) and pays back exploration calls in 2–3 episodes.",

    paradigm_1_title: "Per-Chunk VLM Review (System 2 Only)",
    paradigm_1_sub: "e.g., GPT-as-Policy",
    paradigm_1_desc: "Audits every chunk boundary with heavy VLM calls. High ceiling (83.3% sim, 100% real), but 75.9% of calls merely approve the student — spending 17.7–20.9 min/episode waiting.",
    paradigm_2_title: "Full-Policy Code Synthesis",
    paradigm_2_sub: "e.g., RAX / CaP-X",
    paradigm_2_desc: "Synthesizes entire robot controllers from scratch. Discards π0.5's contact-rich dexterity at massive exploration cost (>$100k) and rarely gates updates against regressions.",
    paradigm_3_title: "GuardCompile (System 2 · 1 · 0)",
    paradigm_3_sub: "Supervision Compilation · Frozen VLA",
    paradigm_3_desc: "Decoupled coordination interface atop 868-LOC shared sensor primitives: compiles only 1.36 ms guards + bounded skills admitted via 5 gates (3,829 LOC, 0 sim manual edits). Scales as stronger VLAs/VLMs plug in.",

    method_kicker: "Interactive System 2 · 1 · 0 Method",
    method_title: "Three-Tier Online Loop & Five-Gate Offline Compiler",
    method_desc: "Explore how System 0 guards (1.36 ms logic atop parallelized Grounding DINO-tiny) route every chunk with debounced uncertainty escalation (N_unc=3), and how five admission gates (including cross-task scope hygiene G3 & full-suite validation G4) prevent library pollution.",
    method_tab_online: "Online System 2/1/0 Router",
    method_tab_offline: "Offline 5-Gate Compiler",
    method_tab_arch: "Full Offline Pipeline (Fig. 2)",

    race_kicker: "Wall-Clock Speedup",
    race_title: "Up to 15.9× Faster on Hardware · 2–3 Episode Break-Even",
    race_desc: "Side-by-side real-time comparison on the exact same physical Layout L0 (AgileX PiPER X, zero human interventions). Switch below between 3-tier F (1:20, 2 routine calls, 10.9× mean) and zero-LLM Mode C (1:04, 0 calls, 15.9× mean) vs. Always-Teacher Oracle B (13:29, 52 VLM calls).",
    quad_title: "Paired 4-Method Comparison (Pure π0.5 · VLA-Corrector · Periodic · GuardCompile)",
    quad_desc: "Switch physical layouts below. On Layout L3, all three baselines fail while GuardCompile resolves near-rim hovers locally via bounded sk_nudge_into_bin.",

    real_kicker: "Physical Dual-Arm AgileX PiPER X",
    real_title: "211 Paired Blind Trials · Zero Human Interventions",
    real_desc: "Evaluated on a 0.29 mm ChArUco-calibrated dual-arm PiPER X workstation (266 total rollouts, 30 Hz ROS 2 damped-IK, 82 passing tests). Zero-LLM Mode C reaches 90.0% (R1) and 66.7% (R2) at 7.6–15.9× speedup; 3-Tier F hits 100% & 80% with zero paired losses vs. A (19–0), E (12–0), and G (11–0) and pays back exploration in 2–3 episodes.",
    r1_block_title: "Task R1: Geometric Bin-Drop (16 cm Rim) — F: 100.0% (20/20) · C: 90.0% (18/20)",
    r1_block_desc: "0.57–0.59 ms guard logic · F fixes 18/18 anomalies locally (0.4% steps, 0 teacher edits, 10.9× faster); standalone 0-LLM C fixes 28 anomalies locally (0.84% steps, 15.9× faster).",
    r2_block_title: "Task R2: 3-Rule Language Semantic Sort (11 cm Rim) — F: 80.0% (12/15) · C: 66.7% (10/15)",
    r2_block_desc: "Rule-A habit slips look kinematically smooth: VLA-Corrector fires on only 2/661 segments (0.3%) and collapses to 33.3% (0/5 Rule C). Zero-LLM C doubles G/E/S2R to 66.7% (Rules 5/2/3, 7.6× faster), while 3-Tier F reaches 80.0% (Rules 5/3/4, 98.5% local).",
    s2r_block_title: "Zero-Shot Sim-to-Real Transfer (ARX-X5 Sim → PiPER X Real)",
    s2r_block_desc: "Sharing the exact sensor-only observation, URDF FK, and safety contract lets L_sim deploy zero-shot onto real hardware, lifting Task R1 by +30.0 pp to 80.0% (8/10) with zero real-robot compilation.",
    real_c_block_title: "Zero-LLM Standalone Hardware Mode C (GuardCompile-Local · 0 API Calls)",
    real_c_block_desc: "Disabling the K=8 heartbeat completely (0.00 LLM calls, $0.00 API cost), compiled System 0 code alone wins 28/35 paired trials (80.0% pooled; 16–1 vs. π0.5 p=0.00028) and runs 38.1 s faster per trial than F (p=1.0×10⁻⁶), proving compiled code supplies most of the gain while sparse Tier 3 adds the final +11.4 pp safety margin.",

    trace_kicker: "Interactive Multi-View Replay",
    trace_title: "Inspect Real Per-Segment Decision Records",
    trace_desc: "Scrub segment by segment through saved Head + Dual-Wrist observations from the new 4-task L4 benchmark (Cover Blocks, General Pickup, Bottles) and AgileX PiPER X real trials.",

    sim_kicker: "Four-Task Rigid-Body Benchmark (n=60) & Zero-Shot OOD",
    sim_title: "58.3% Success Across 4 Distinct Regimes + Zero-Shot OOD Box Packing",
    sim_desc: "All three RoboDojo camera feeds (1920×360 sensors.mp4) recomposed with live Decision Record timelines. Every LLM baseline shares the exact same stateful GPT-6.3 Astra (medium) teacher.",

    code_kicker: "Transparent Compilation · Zero Black Box",
    code_title: "Inspect Actual Frozen L4 & Hardware Python Code (3,829 LOC · 0 Sim Manual Edits)",
    code_desc: "Atop a compact one-time shared sensor-primitives layer (868 sim / 286 real LOC), the sandboxed coding agent synthesized all 11 active L4 packages (3,829 LOC, zero manual edits). Inspect Paper Listing 1, Cover Blocks working memory, generic OOD rim v2, hardware packages, and real Gate 2 & Gate 4 rejections.",

    results_kicker: "Quantitative Evaluation & Amortization",
    results_title: "Main Tables, 420-Ep 7-Variant Ablations, Amortization & Latency",
    results_desc: "Interactive SVG charts, full publication tables (including completed 0-LLM Real Mode C results), offline cost break-even ledger, and the 5 latest RA-L figures.",
    res_tab_charts: "Interactive Charts",
    res_tab_tables: "Publication Tables",
    res_tab_figs: "Paper Figures (Fig. 1–5)",

    lim_kicker: "Honest Scope & Boundaries",
    lim_title: "Limitations & Future Work",
    lim_desc: "Clear boundaries identified across 444 paired sim evals, 420 aligned ablations, 345 unique write-back runs, and 266 physical rollouts.",

    bib_kicker: "Citation & Reproducibility",
    bib_title: "BibTeX & Official IEEE RA-L Keywords",
    bib_copy: "Copy BibTeX",
    bib_copied: "Copied!",
    footer_note:
      "GuardCompile Anonymous Project Companion Page · Zero external CDN dependencies for fast global access. Inspired by CaP-X, CoPa, and RAX.",
  },

  zh: {
    nav_overview: "总览",
    nav_method: "方法",
    nav_race: "15.9× 竞速",
    nav_real: "真机实测",
    nav_trace: "轨迹回放",
    nav_sim: "仿真实验",
    nav_code: "编译真码",
    nav_results: "定量结果",
    nav_bibtex: "引用",

    btn_paper: "论文（双盲审稿版）",
    btn_video: "观看 2 分钟完整片",
    btn_code: "查看 L4 编译真码",
    btn_race: "15.9× 挂钟竞速",
    btn_bibtex: "BibTeX 引用",
    teaser_watch_full: "观看 2 分钟完整总览视频",

    tldr_label: "核心速览 · System 2 / 1 / 0 解耦协同",
    tldr_body:
      "GuardCompile 在冻结 VLA（System 1，π0.5）与慢速多模态教师（System 2，有状态 VLM）之间插入确定性 System 0 层：离线由沙箱编程代理将重复教师审核编译为可审计 Python 守卫与有界局部修复技能（≤5 cm、≤0.35 rad），经五道防污染门控准入（仿真 0 人工改码）；在线以 <1.4 ms 守卫逻辑 + Tier 2 技能本地化解已知失败——真机零 LLM 模式 C 独立运行即达 90%/67%（较逐段教师快 7.6–15.9×），叠加稀疏 Tier 3 升级达 100%/80%（调用压降 93–96%，提速 5.6–10.9×）。",
    abstract_title: "摘要与研究动机",
    abstract_body:
      "双系统具身控制将快速 VLA 策略（System 1，0.17 秒/段）与多模态大模型监督者（System 2，14–20 秒/次）配对，但逐段审核有 75.9% 的调用仅在批准正常动作，单局等待高达 17.7 分钟（仿真）至 20.9 分钟（真机）。在四大刚体 RoboDojo 基准（n=60/组，全基线统一有状态 GPT-6.3 Astra medium）上，GuardCompile（冻结库 L4：22 守卫、11 技能）达到 58.3% 成功率——显著超越纯 π0.5（35.0%，+23.3 pp，双侧 p=0.0005）及五项活跃基线（41.7%–45.0%，+13.3–16.7 pp），较逐段教师减少 85.5% 调用与 14.9× 等待；在双臂 AgileX PiPER X（211 局盲测、0 人工介入）上，零 LLM 本地模式 C 独立达到 90.0%（R1）与 66.7%（R2）（快 7.6–15.9×），三层模式 F 达 100% 与 80%，相对三项基线零配对败场（p<0.001），真机探索调用仅需 2–3 局即可回本。",

    paradigm_1_title: "逐段 VLM 监督（纯 System 2）",
    paradigm_1_sub: "如 GPT-as-Policy",
    paradigm_1_desc: "每个动作块边界都查询 VLM。天花板高（仿真 83.3%，真机 100%），但 75.9% 的调用只是放行正常动作，单局等待 17.7–20.9 分钟。",
    paradigm_2_title: "全策略程序合成",
    paradigm_2_sub: "如 RAX / CaP-X",
    paradigm_2_desc: "从零生成整套控制器，丢弃了 π0.5 的接触灵巧性，探索成本高昂（>$100k），且缺少防回归准入门控。",
    paradigm_3_title: "GuardCompile（System 2 · 1 · 0）",
    paradigm_3_sub: "监督编译 · 冻结 VLA 权重",
    paradigm_3_desc: "构建于一次性共享感知原语（仿真 868 行 / 真机 286 行）之上，全自动编译 1.36 ms 守卫与有界技能（L4 含 3,829 行，仿真 0 人工改码），随更强 VLA/VLM 无缝升级。",

    method_kicker: "交互式 System 2 · 1 · 0 方法",
    method_title: "在线三层协同回路 × 离线五门防污染编译",
    method_desc: "点击体验 System 0 守卫（1.36 ms 逻辑 + 并发 Grounding DINO-tiny）如何结合去抖不确定升级（N_unc=3）动态分流，以及含跨任务作用域检查（G3）与全套验证（G4）的五道准入门控。",
    method_tab_online: "在线 System 2/1/0 路由沙盘",
    method_tab_offline: "离线五门防污染编译",
    method_tab_arch: "完整离线编译流程（图 2）",

    race_kicker: "真机实拍挂钟竞速",
    race_title: "真机最高提速 15.9× · 仅需 2–3 局即可回本",
    race_desc: "同一物理布局 L0（AgileX PiPER X，0 人工介入）双成功实拍同步竞速：点击下方切换三层 F（1 分 20 秒、2 次心跳、均值提速 10.9×）与零 LLM 模式 C（1 分 04 秒、0 次调用、均值提速 15.9×）对比逐段教师 B（13 分 29 秒、52 次 VLM 调用）。",
    quad_title: "四方法严格配对同屏对比（Pure π0.5 · VLA-Corrector · Periodic · GuardCompile）",
    quad_desc: "切换标定布局：在布局 L3 上三个基线全部失败，唯有 GuardCompile 本地触发 sk_nudge_into_bin 实现 100% 救回。",

    real_kicker: "双臂 AgileX PiPER X 真机验证",
    real_title: "211 局配对盲测 · 零人工介入",
    real_desc: "部署于 0.29 mm ChArUco 标定双臂工位（共 266 局零介入，30 Hz ROS 2 阻尼 IK，82 项单测通过）。零 LLM 模式 C 独立达 90.0%（R1）与 66.7%（R2）（提速 7.6–15.9×）；三层 F 达 100%/80%，合并 35 局对 A（19–0）、E（12–0）、G（11–0）零败场，2–3 局即可回本。",
    r1_block_title: "任务 R1：16 cm 高筒几何投瓶 — F: 100.0%（20/20）· C: 90.0%（18/20）",
    r1_block_desc: "0.57–0.59 ms 守卫逻辑 · 三层 F 本地化解 18/18 异常（改步 0.4%、0 教师编辑、提速 10.9×）；零 LLM 模式 C 本地化解 28 次异常（改步 0.84%、提速 15.9×）。",
    r2_block_title: "任务 R2：三篮三规则语义分拣 — F: 80.0%（12/15）· C: 66.7%（10/15）",
    r2_block_desc: "规则 A 习惯错投在视觉上完全流畅：VLA-Corrector 在 661 段中仅触发 2 次（0.3%）并跌至 33.3%（规则 C 为 0/5）。零 LLM 模式 C 零成本翻倍至 66.7%（规则 5/2/3，快 7.6×），三层 F 进一步达 80.0%（规则 5/3/4，98.5% 本地化解）。",
    s2r_block_title: "零样本 Sim-to-Real 跨构型迁移（仿真 ARX-X5 → 真机 PiPER X）",
    s2r_block_desc: "依托统一的纯传感器观测、URDF 运动学与安全契约，仿真库 L_sim 零样本直上实体机械臂，零真机编译即将 R1 提升 +30.0 pp 至 80.0%（8/10）。",
    real_c_block_title: "真机零 LLM 模式 C 实拍（GuardCompile-Local · 0 次 API 调用）",
    real_c_block_desc: "彻底关闭 K=8 心跳后（严格 0.00 次 LLM 调用、$0 成本），仅靠编译后的 System 0 代码即在合并 35 局配对中胜出 28 局（80.0%，对 π0.5 16–1 p=0.00028），且单局比 F 快 38.1 秒（p=1.0×10⁻⁶），实证编译代码贡献了主体增益，稀疏 Tier 3 提供最后 +11.4 pp 的安全冗余。",

    trace_kicker: "交互式多视角轨迹回放器",
    trace_title: "逐段透视真实决策记录（Decision Records）",
    trace_desc: "拖动底部段级时间轴，同步检视新版四任务仿真（Cover Blocks、General Pickup、Bottles）与双臂 PiPER X 真机的头部 + 双腕三视角画面与守卫日志。",

    sim_kicker: "四任务刚体仿真基准（n=60）与零样本 OOD",
    sim_title: "四类典型失效机制达 58.3% + 零样本随机装箱迁移",
    sim_desc: "所有 RoboDojo 三视角录像（1920×360 sensors.mp4）重组为 16:9 画面并同步实时决策时间轴。所有带 LLM 基线共用完全相同的有状态 GPT-6.3 Astra (medium) 教师。",

    code_kicker: "彻底打破“编译黑盒”",
    code_title: "审阅冻结 L4 与真机真实 Python 源码（3,829 行 · 仿真 0 人工改码）",
    code_desc: "在紧凑的一次性共享感知原语（仿真 868 行 / 真机 286 行）之上，沙箱编程代理全自动合成了冻结 L4 的全部 11 个活跃包（3,829 行，0 人工改码）。此处开放论文 Listing 1、工作记忆揭盖、零样本通用桶沿 v2、真机库及 Gate 2 / Gate 4 真实拒收反例。",

    results_kicker: "定量结果、对齐消融与成本摊销",
    results_title: "主实验表格、420 局 7 变体消融、成本回本与延迟拆解",
    results_desc: "交互式矢量 SVG 图表、完整出版级数据表（含已完成的零 LLM 真机模式 C 结果）、离线编译回本账本及最新版论文图 1–5。",
    res_tab_charts: "交互式图表",
    res_tab_tables: "出版级数据表",
    res_tab_figs: "论文高清插图（图 1–5）",

    lim_kicker: "诚实边界与未来方向",
    lim_title: "局限性与适用边界",
    lim_desc: "基于 444 局配对仿真评测、420 局 7 变体对齐消融、345 局持续写回与 266 局真机实测总结的能力边界。",

    bib_kicker: "引用与关键词",
    bib_title: "BibTeX 引用与 IEEE RA-L 官方关键词",
    bib_copy: "复制 BibTeX",
    bib_copied: "已复制！",
    footer_note:
      "GuardCompile 双盲投稿项目主页 · 零外部 CDN 依赖，国内外快速直连。版式融合 CaP-X、CoPa 与 RAX 学术主页之长。",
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
