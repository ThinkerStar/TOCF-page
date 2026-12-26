// Bilingual (EN / ZH) copy aligned with main_g5.pdf (TOCF) — plain, clear, natural prose
export const I18N = {
  en: {
    nav_overview: "Overview",
    nav_method: "Method",
    nav_race: "Speed Race",
    nav_real: "Real Robot",
    nav_trace: "Trace Player",
    nav_sim: "Simulation",
    nav_code: "Compiled Code",
    nav_results: "Results",
    nav_bibtex: "BibTeX",

    btn_paper: "Paper (PDF Soon)",
    btn_video: "Watch 2-Min Video",
    btn_code: "Inspect Compiled Code",
    btn_race: "Watch Speed Race",
    btn_bibtex: "BibTeX",
    teaser_watch_full: "Watch Full 2-Min Overview",
    teaser_sound_off: "Music Off",
    teaser_sound_on: "Music On",

    tldr_label: "TL;DR",
    tldr_body:
      "Reviewing every action chunk of a fast VLA policy with a VLM wastes most of the runtime on unnecessary API calls. TOCF (Teach Once, Compile Forever) places a deterministic System 0 layer of compiled Python guards and bounded skills between frozen π0.5 (System 1) and the VLM teacher (System 2), with the policy weights left unchanged. Known mistakes are fixed locally in under 2 ms at zero API cost, while Tier 3 invokes the VLM only when uncertainty persists, progress stalls, or a sparse heartbeat expires. On hardware (211 blind trials), zero-LLM local mode reaches 90% and 67% at up to 15.9× the speed of always-on review, and enabling Tier 3 raises success to 100% and 80%.",
    abstract_title: "Abstract & Motivation",
    abstract_body:
      "Reviewing every action chunk of a fast vision-language-action (VLA) policy with a vision-language model (VLM) wastes most of the runtime on unnecessary API calls. In our always-on baseline, 75.9% of VLM calls merely confirm what π0.5 already proposed, wasting 17.7 min per simulated episode and up to 20.9 min on hardware. We therefore ask whether the corrections a teacher repeats episode after episode can be compiled into local Python code, with the policy weights left unchanged. To this end, we present TOCF (Teach Once, Compile Forever): offline, a sandboxed Codex agent synthesizes guards and bounded Cartesian skills (at most 5 cm and 0.35 rad) from review logs and admits an update only after five checks covering provenance, unit tests, scoped replay, full-suite validation, and safety. On four bimanual RoboDojo tasks (60 runs per method), TOCF reaches 58.3% success, outperforming pure π0.5 (35.0%) and five active baselines (41.7% to 45.0%) while reducing teacher calls by 85.5% and LLM wait by 14.9× compared with per-chunk review. In 211 blind trials on a dual-arm AgileX PiPER X, zero-LLM local execution reaches 90% and 67% at up to 15.9× the speed of always-on review, and enabling Tier 3 raises success to 100% and 80% while cutting teacher calls by over 93%.",

    paradigm_1_title: "Always-On VLM Review",
    paradigm_1_sub: "e.g., GPT-as-Policy (Teacher B)",
    paradigm_1_desc: "Checks every action chunk with a VLM. Accuracy is high (83.3% in sim, 100% on hardware), but 75.9% of calls merely confirm π0.5 and waste 17.7 to 20.9 minutes waiting per run.",
    paradigm_2_title: "Full-Policy Code Synthesis",
    paradigm_2_sub: "e.g., RAX / CaP-X",
    paradigm_2_desc: "Asks a coding agent to write the whole robot controller from scratch. That discards π0.5's dexterity, costs heavy compute (over $100k in RAX), and rarely checks updates for regressions.",
    paradigm_3_title: "TOCF (Ours)",
    paradigm_3_sub: "Compile Supervision · Keep π0.5 Frozen",
    paradigm_3_desc: "Keeps π0.5 frozen and compiles recurring teacher fixes into sub-2 ms Python guards and short bounded skills, vetted by five checks and reused online. Stronger future VLAs and VLMs plug straight in.",

    method_kicker: "How It Works",
    method_title: "Three-Tier Online Loop & Five-Gate Offline Compiler",
    method_desc: "Click through how System 0 routes each chunk locally or to the VLM teacher, and how five offline gates stop bad patches from polluting the library before online reuse.",
    method_tab_online: "Online Three-Tier Loop",
    method_tab_offline: "Offline Five-Gate Check",
    method_tab_arch: "Full Pipeline (Fig. 2)",

    race_kicker: "Wall-Clock Speedup",
    race_title: "Up to 15.9× Faster on Hardware",
    race_desc: "Same physical layout L0 on the AgileX PiPER X, with zero human help. Switch below between three-tier F (1:20, 2 routine checks) and zero-LLM mode C (1:04, 0 calls) running side by side against always-on Teacher B (13:29, 52 VLM calls). Unmute any video to hear the background soundtrack.",
    quad_title: "Four Methods on the Same Physical Layout",
    quad_desc: "Switch layouts below. On Layout L3, pure π0.5, VLA-Corrector, and periodic review all fail, while TOCF nudges the bottle over the 16 cm rim locally.",

    real_kicker: "Dual-Arm AgileX PiPER X",
    real_title: "211 Blind Trials, Zero Human Interventions",
    real_desc: "Tested on a calibrated dual-arm PiPER X workstation (266 total runs including write-back, 30 Hz ROS 2 damped IK). Zero-LLM mode C wins 90% on R1 and 66.7% on R2. Three-tier F reaches 100% and 80% with zero paired losses against A, E, and G, and recovers its exploration cost within two to three episodes.",
    r1_block_title: "Task R1: Bin-Drop over 16 cm Rim — F: 100% (20/20) · C: 90% (18/20)",
    r1_block_desc: "Guard logic runs in 0.57 to 0.59 ms. Mode F resolves all 18 anomalies locally (0.4% of steps, zero teacher edits, 10.9× faster than Teacher B). Zero-LLM mode C resolves 28 anomalies locally (0.84% of steps) and runs 15.9× faster.",
    r2_block_title: "Task R2: Three-Rule Semantic Sort — F: 80% (12/15) · C: 66.7% (10/15)",
    r2_block_desc: "Slipping back to Rule A by habit looks smooth in both image space and joint space, so VLA-Corrector fires on only 2 of 661 chunks and stalls at 33.3% (0/5 on Rule C). Zero-LLM mode C doubles that to 66.7% at zero API cost (7.6× faster), and mode F reaches 80% with 130 of 132 fixes done locally.",
    s2r_block_title: "Zero-Shot Sim-to-Real Transfer (ARX-X5 Sim → PiPER X)",
    s2r_block_desc: "Because simulation and hardware share the same camera, FK, and action interface, the simulation library lifts Task R1 by 30 points to 80% (8/10) with zero hardware compilation.",
    real_c_block_title: "Zero-LLM Local Mode C on Hardware (0 API Calls)",
    real_c_block_desc: "With Tier 3 disabled completely, compiled System 0 code alone wins 28 of 35 paired trials (80.0% pooled, 16 to 1 over π0.5) and finishes 38 seconds faster per trial than F. Compiled code accounts for most of the gain, while sparse Tier 3 adds the final 11.4 points as a safety margin.",

    trace_kicker: "Interactive Trace Player",
    trace_title: "Step Through Real Decision Logs",
    trace_desc: "Drag the timeline below to inspect synchronized head and wrist views together with guard checks, local skills, and VLM calls from both simulation and real-robot runs.",

    sim_kicker: "RoboDojo Simulation (60 Runs / Method + Zero-Shot OOD)",
    sim_title: "Four Rigid-Body Tasks & Unseen Box Packing",
    sim_desc: "All three simulator cameras paired with live per-chunk timelines. Every LLM-assisted simulation method shares the same stateful GPT-6.3 Astra online teacher.",

    code_kicker: "Open Compiled Code",
    code_title: "Read the Actual Compiled Python Guards & Skills",
    code_desc: "We hand-coded a small set of shared sensor primitives once (about 870 lines in simulation, 286 on hardware). Everything on top was generated by the offline coding agent: 11 active packages across 3,829 lines in L4 with no manual edits in simulation. Below are real excerpts, including Paper Listing 1 and two patches blocked by the gates.",

    results_kicker: "Numbers & Figures",
    results_title: "Main Tables, Ablations, Cost Payback & Latency",
    results_desc: "Interactive charts, full tables matching the paper, latency and payback numbers, and all five Nature-palette paper figures.",
    res_tab_charts: "Interactive Charts",
    res_tab_tables: "Paper Tables",
    res_tab_figs: "Paper Figures (Fig. 1–5)",

    lim_kicker: "Scope & Limits",
    lim_title: "Limitations & Future Work",
    lim_desc: "What the current system cannot handle yet, and what we plan to evaluate next.",

    bib_kicker: "Citation",
    bib_title: "BibTeX & Keywords",
    bib_copy: "Copy BibTeX",
    bib_copied: "Copied!",
    footer_note:
      "TOCF (Teach Once, Compile Forever) Project Page · Self-hosted with zero external CDN dependencies.",
  },

  zh: {
    nav_overview: "简介",
    nav_method: "方法",
    nav_race: "速度对比",
    nav_real: "真机实验",
    nav_trace: "日志回放",
    nav_sim: "仿真实验",
    nav_code: "编译代码",
    nav_results: "实验数据",
    nav_bibtex: "引用",

    btn_paper: "论文 PDF（待放）",
    btn_video: "看 2 分钟演示视频",
    btn_code: "看编译出来的代码",
    btn_race: "看真机速度对比",
    btn_bibtex: "BibTeX",
    teaser_watch_full: "观看完整 2 分钟介绍",
    teaser_sound_off: "开启音乐",
    teaser_sound_on: "音乐已开",

    tldr_label: "一句话讲清楚",
    tldr_body:
      "让多模态大模型盯着快策略（π0.5）每一步动作看，其实大部分时间都耗在没必要的 API 等待上。TOCF（Teach Once, Compile Forever）不改 π0.5 的权重，只在策略和大模型之间加了一层确定性的 System 0：离线把大模型反复教的纠错编译成本地 Python 守卫和短步技能，在线不到 2 毫秒就把老毛病直接修掉，只有拿不准、卡住了，或者隔 8 段抽查一次时再叫大模型。在 211 局双臂真机盲测中，纯本地零调用模式 C 就能做到 90% 和 67%（最高比逐段教师快 15.9 倍），开启稀疏大模型兜底后进一步达到 100% 和 80%。",
    abstract_title: "我们在解决什么问题",
    abstract_body:
      "把快频率的 VLA 策略（System 1，约 0.17 秒出一段动作）和慢速多模态大模型（System 2，审一次要 14 到 20 秒）配在一起时，真正拖慢速度的并不是动作本身，而是大模型调得太频。在我们的逐段审核基线（Teacher B）里，75.9% 的调用只是确认 π0.5 原本提议的动作没问题，白白让每局仿真多等 17.7 分钟、真机最多多等 20.9 分钟。翻看日志能发现，撞桶沿、漏抓、投错篮、忘顺序这些错反复出现，改法也差不多。因此我们提出 TOCF（Teach Once, Compile Forever），不改策略权重，离线由沙箱代码代理把审核日志编译成本地 Python 守卫与有界微调技能（单次最多移 5 厘米、转 0.35 弧度），并依次通过来源、单测、回放、全套验证和安全五道检查才能入库复用。在四个双臂 RoboDojo 仿真任务（每组 60 局）上，TOCF 达到 58.3% 成功率，明显高于纯 π0.5（35.0%）和五种活跃基线（41.7% 到 45.0%），相比逐段审核减少 85.5% 调用、等待缩减 14.9 倍。在双臂 AgileX PiPER X 的 211 局零人工盲测中，零调用本地模式 C 达到 90% 和 67%（最高快 15.9 倍），三层模式 F 达到 100% 和 80%，调用减少超 93%，探索开销跑 2 到 3 局就能回本。",

    paradigm_1_title: "逐段叫大模型看",
    paradigm_1_sub: "如 GPT-as-Policy（Teacher B）",
    paradigm_1_desc: "每段动作都发给大模型审核。上限确实高（仿真 83.3%、真机 100%），但 75.9% 的调用都在做无用确认，一局光等接口就要花十几二十分钟。",
    paradigm_2_title: "让代码代理从零写整套控制",
    paradigm_2_sub: "如 RAX / CaP-X",
    paradigm_2_desc: "丢开 VLA 自己从头写控制脚本，不仅浪费了 π0.5 原本的接触灵巧性，探索开销很大（RAX 超过十万美元），写出来的代码也容易僵硬、缺少防退化检查。",
    paradigm_3_title: "TOCF（本文）",
    paradigm_3_sub: "只编译监督经验 · 不动 π0.5 权重",
    paradigm_3_desc: "保留冻结的 π0.5 干日常活，只把大模型常教的纠错编成不到 2 毫秒的本地守卫和短步技能，过五道门再入库复用。以后换更强的 VLA 或大模型也能直接接上。",

    method_kicker: "方法原理",
    method_title: "在线三层分工 + 离线五道把关",
    method_desc: "点下面切着看：在线跑的时候怎么决定直接放行、本地微调还是叫大模型；离线写回时这五道门怎么拦住坏补丁再放行复用。",
    method_tab_online: "在线三层怎么分流",
    method_tab_offline: "离线五道门怎么把关",
    method_tab_arch: "离线编译总图（图 2）",

    race_kicker: "真机实拍速度对比",
    race_title: "真机最高快 15.9 倍，2 到 3 局就能回本",
    race_desc: "双臂 AgileX PiPER X 同一摆放布局 L0 实拍，全程没人帮忙。下面可以切换三层模式 F（1 分 20 秒、2 次例行抽查）和零调用模式 C（1 分 04 秒、0 次调用），对比逐段教师 B（13 分 29 秒、52 次调用）。点视频右下角喇叭即可打开背景音乐。",
    quad_title: "同一摆放布局下四种方法同屏跑",
    quad_desc: "切一下不同布局就能看到：在 L3 上，纯 π0.5、视觉监控和定期审核全都失手，只有 TOCF 在瓶口卡边时本地轻轻往桶里推了一把。",

    real_kicker: "双臂 AgileX PiPER X 真机",
    real_title: "211 局盲测，全程零人工介入",
    real_desc: "实机跑在标定好的双臂 PiPER X 工位上（含写回阶段共 266 局，30 Hz ROS 2 阻尼 IK）。不叫大模型的本地模式 C 就能做到 R1 90%、R2 66.7%；打开稀疏兜底后模式 F 做到 100% 和 80%，对 A、E、G 三个基线没有一场配对输过，探索成本 2 到 3 局回本。",
    r1_block_title: "任务 R1：跨过 16 厘米高桶沿投瓶 — F: 100% (20/20) · C: 90% (18/20)",
    r1_block_desc: "守卫判断只要 0.57 到 0.59 毫秒。模式 F 把 18 次异常全在本地修掉了（只改了 0.4% 的控制步、大模型 0 次动手，比 Teacher B 快 10.9 倍）；零调用模式 C 本地修了 28 次（改 0.84% 步数），直接快了 15.9 倍。",
    r2_block_title: "任务 R2：按三条规则分拣三样东西 — F: 80% (12/15) · C: 66.7% (10/15)",
    r2_block_desc: "训练数据偏重规则 A，换规则时策略顺手投回老篮子，动作看着很流畅，视觉监控在 661 段里只报了 2 次警，停在 33.3%（规则 C 全 0/5）。零调用模式 C 翻倍做到 66.7%（快 7.6 倍），模式 F 做到 80%，132 次异常里 130 次本地直接改道。",
    s2r_block_title: "零样本仿真到真机迁移（ARX-X5 仿真 → PiPER X 真机）",
    s2r_block_desc: "仿真和真机共用同一套相机、运动学和限幅接口，所以仿真编出来的库直接上真机，一次真机编译都没做就把 R1 从 50% 拉到 80%（8/10）。",
    real_c_block_title: "真机零调用模式 C 实拍（彻底关掉大模型，0 次 API）",
    real_c_block_desc: "把每 8 段的定期抽查也关掉，纯靠编译好的本地代码跑：合并 35 局赢了 28 局（80.0%，对 π0.5 是 16 胜 1 负），而且每局比模式 F 还快 38 秒。说明大部分提升本来就是本地代码带来的，稀疏大模型主要补上最后那 11.4 个百分点的保险。",

    trace_kicker: "交互式日志回放",
    trace_title: "逐段看真实运行记录",
    trace_desc: "拖动下方进度条，可以一段一段看头部和双腕相机画面，以及每一步守卫怎么判、本地技能有没有触发、叫没叫大模型。",

    sim_kicker: "RoboDojo 仿真（每组 60 局 + 未见过的装箱任务）",
    sim_title: "四个刚体任务 + 零样本装箱迁移",
    sim_desc: "每段仿真录像都把三路相机画面和真实运行日志合在了一起。所有用到大模型的仿真方法都共用同一个有状态 GPT-6.3 Astra 在线教师。",

    code_kicker: "代码公开可查",
    code_title: "直接看编译出来的 Python 守卫和技能",
    code_desc: "底层的共享感知接口只一次性手写了约 870 行（仿真）和 286 行（真机）。上面所有守卫、阈值和修复技能全由离线代码代理自动生成——冻结库 L4 一共 11 个包、3,829 行，仿真代码一行都没人工改过。下面可以直接翻看论文 Listing 1 和两批被门控挡下来的坏补丁。",

    results_kicker: "定量数据与原图",
    results_title: "主表、消融实验、回本账本与耗时拆解",
    results_desc: "交互式图表、与论文完全一致的数据表、延迟和回本测算，以及最新 Nature 配色的全部五张论文原图。",
    res_tab_charts: "交互图表",
    res_tab_tables: "论文数据表",
    res_tab_figs: "论文原图（图 1–5）",

    lim_kicker: "局限与后续计划",
    lim_title: "现在还做不到什么",
    lim_desc: "如实列出当前框架的边界，以及接下来打算补齐的方向。",

    bib_kicker: "引用格式",
    bib_title: "BibTeX 与关键词",
    bib_copy: "复制 BibTeX",
    bib_copied: "已复制",
    footer_note:
      "TOCF（Teach Once, Compile Forever）项目主页 · 全站自托管，不依赖外部 CDN。",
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
