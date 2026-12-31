// Interactive Three-Tier Runtime Sandbox + Offline Five-Gate Compiler (aligned with main_g7.pdf / TOCF)

const ONLINE_SCENARIOS = [
  {
    id: "fast",
    btn: { en: "1. Everything Looks Fine → Nominal Path (0 VLM)", zh: "1. 看着没问题 → 直接放行 (0 VLM)" },
    badge: { en: "TIER 1 PASS · 1.38 ms SIM / 0.59 ms REAL", zh: "守卫放行 · 1.38 ms 仿真 / 0.59 ms 真机" },
    color: "#22c55e",
    activeNodes: ["obs", "t1", "fast", "arbiter"],
    activeEdges: ["e-obs-t1", "e-t1-fast", "e-fast-arb"],
    photo: "./media/setup/r1_setup.webp",
    title: {
      en: "Nominal Path with Parallel DINO-tiny",
      zh: "正常动作直接走快速通道",
    },
    desc: {
      en: "DINO-tiny runs in parallel with frozen π0.5 on a second GPU (~167 ms on hardware, under 2 ms more than π0.5 alone), and the Python failure detectors finish in 0.59 to 1.38 ms. When both guards say OK, the robot runs the next 15 π0.5 steps right away. If a hard alarm has no matching skill, control stays with π0.5 so noisy alarms do not spam VLM calls.",
      zh: "DINO-tiny 在另一张卡上和 π0.5 并行跑（真机总共约 167 ms，比单跑 π0.5 只多不到 2 ms），Python 故障检测器本身只需 0.59 到 1.38 ms。如果结果和意图检查都正常，直接执行 15 步 π0.5；就算报了警但库里没匹配上技能，也先交回给学生策略，防止误报狂调 VLM。",
    },
    json: {
      guard_logic_ms: 1.38,
      boundary_latency_ms: "167 ms (real) / 332 ms (sim 3-cam)",
      outcome_guard: "ok (0.61% false alarms)",
      intent_guard: "aligned",
      decision: { mode: "student", steps: 15, vlm_calls: 0 },
    },
  },
  {
    id: "tier2",
    btn: { en: "2. Known Fault → Local Recovery Skill (0 VLM)", zh: "2. 认出老毛病 → 本地恢复技能 (0 VLM)" },
    badge: { en: "TIER 2 RECOVERY · 0 VLM · ≤5 cm", zh: "本地 Tier-2 恢复技能 · 0 VLM · ≤5 cm" },
    color: "#3b82f6",
    activeNodes: ["obs", "t1", "t2", "arbiter"],
    activeEdges: ["e-obs-t1", "e-t1-t2", "e-t2-arb"],
    photo: "./media/setup/r2_reroute.webp",
    title: {
      en: "Short Local Fix Without Calling the VLM",
      zh: "不用叫大模型，本地直接把动作拉回来",
    },
    desc: {
      en: "When a guard spots a known mistake, it picks the best-matching compiled skill inside strict step caps (at most 5 cm and 0.35 rad per step, 1 to 5 steps per call, and at most 3 consecutive uses for a short nudge or 16 for a multi-step reroute). Dropping Tier 2 skills hurts performance the most in simulation: success falls 20 points and wait time grows by 32%.",
      zh: "守卫一认出常见毛病，就立刻调出最匹配的本地技能修一下，全程受硬限幅保护（每次移动不超过 5 厘米、转角不超过 0.35 弧度、执行 1 到 5 步；短推最多连用 3 次，跨篮改道最多连用 16 次）。仿真消融里，去掉本地技能掉得最惨：成功率直接掉 20 个百分点，等待还多了 32%。",
    },
    json: {
      guard_logic_ms: 0.94,
      intent_guard: "misaligned (wrong_basket / pregrasp / uncover_order)",
      matched_skill: "GeneralPickupPregraspSkill / CoverSkill / RerouteSkill",
      caps: "≤5 cm, ≤0.35 rad, 1–5 steps; max 3 or 16 consecutive uses",
      if_removed: "Sim SR drops 58.3% -> 38.3% (-20.0 pp), wait +32%",
    },
  },
  {
    id: "tier3",
    btn: { en: "3. Unclear / Stalled / Every 8 Chunks → VLM Teacher", zh: "3. 拿不准 / 卡住了 / 隔 8 段抽查 → 叫 VLM" },
    badge: { en: "TIER 3 FALLBACK · −87.5% TO −96% CALLS", zh: "稀疏兜底 · 省下 87.5%–96% 调用" },
    color: "#ef4444",
    activeNodes: ["obs", "t1", "t3", "arbiter"],
    activeEdges: ["e-obs-t1", "e-t1-t3", "e-t3-arb"],
    photo: "./media/setup/r1_nudge.webp",
    title: {
      en: "Save the VLM for Moments That Are Actually Unclear",
      zh: "把昂贵的 VLM 留给真正拿不准的时候",
    },
    desc: {
      en: "The stateful VLM teacher steps in only after 3 uncertain chunks in a row, 3 stalled chunks, or 8 chunks without review. After a teacher edit, up to 2 quick follow-up checks confirm the fix worked, and short summaries of local chunks keep the teacher's memory up to date.",
      zh: "只有在三种情况下才会叫有状态 VLM：连续 3 段都拿不准、连续 3 段没进展卡住了，或者已经隔了 8 段没抽查。大模型动手修改之后，会最多跟进复查 2 次确认修好了；平时本地跑的动作也会传简短摘要过去，让大模型一直记得前情。",
    },
    json: {
      trigger_rule: "(k_since >= 8) OR (stalled >= 3) OR (uncertain >= 3)",
      online_teacher: "Stateful GPT-6.3 Astra (sim) / GPT-6.2 Astra (real)",
      follow_up: "up to 2 checks after a teacher edit",
      savings_vs_teacher_B: "-87.5% calls & 11.8x less wait (sim) | -93~96% (real)",
    },
  },
];

const OFFLINE_GATES = [
  {
    id: "g1",
    code: "G1",
    name: { en: "Provenance Check", zh: "第 1 关 · 查来源" },
    rule: "Skills only come from verified recoveries in successful training runs (at least 3 cases)",
    desc: {
      en: "A skill can only be compiled from teacher edits that actually turned a bad state into a recovery inside a successful training episode. Unverified clusters are kept guard-only so bad habits never become skills.",
      zh: "只有训练局里最后真的成功了、而且大模型改完确实把局势救回来的例子，才能编成修复技能。没验证过的簇只允许编检查守卫，不准编动作。",
    },
    stat: { en: "Frozen L4: 11 active packages, zero dead code", zh: "冻结库 L4：11 个活跃包，没有废代码" },
  },
  {
    id: "g2",
    code: "G2",
    name: { en: "Unit Tests & Path Scope", zh: "第 2 关 · 跑单测" },
    rule: "All record-anchored pytest tests pass; edits stay inside candidates/ and tests/",
    desc: {
      en: "Every candidate patch must pass unit tests anchored on real recorded chunks and touch only allowed candidate paths. Gate 2 caught and blocked our first generic rim package when pytest failed; automatic re-synthesis produced v2 (15/15 passing).",
      zh: "每个候选包都必须通过基于真实记录写的单元测试，而且只准改 candidates/ 和 tests/ 目录。第一版通用桶沿包就是在这里单测没过被挡下来的，代理自动重编出 v2（15/15 全过）才放行。",
    },
    stat: { en: "General Pickup L4: 26/26 tests passed, zero manual edits", zh: "General Pickup L4：26 项单测全过，0 人工改码" },
  },
  {
    id: "g3",
    code: "G3",
    name: { en: "Validation Replay & Scope", zh: "第 3 关 · 离线回放与隔离" },
    rule: "Hard false alarms rise by ≤ 2.5 pp, prior recall does not drop, and task scopes stay separate",
    desc: {
      en: "Replays the candidate on validation logs to cap false alarms and make sure a new task's guard never fires on older tasks. When General Pickup was added in L4, it flipped zero labels across all 980 chunks of the first three tasks.",
      zh: "拿验证集日志回放一遍，卡死误报涨幅，并检查每个任务的守卫有没有串台。L4 加进 General Pickup 时，前三个任务的全部 980 个片段一个标签都没被误改。",
    },
    stat: { en: "Zero cross-task interference across 980 prior chunks", zh: "前 3 个任务 980 段零误触、零串台" },
  },
  {
    id: "g4",
    code: "G4",
    name: { en: "Full-Suite Validation", zh: "第 4 关 · 全任务闭环验证" },
    rule: "Overall online validation success across all 4 tasks must not drop (24 runs)",
    desc: {
      en: "Runs the whole candidate library live on validation seeds across all four tasks. It confirmed L4 lifted General Pickup without hurting any older task, and blocked a round-5 update (L5_cand) that made validation worse.",
      zh: "把新库放进仿真里对四个任务的验证种子实际跑一圈。它确认了 L4 能提升新任务且不拖累老任务，并在第 5 轮拦下了会导致退化的候选更新 L5_cand。",
    },
    stat: { en: "Blocked harmful round-5 edits; kept success at 58.3%", zh: "第 5 轮拦下有害更新，稳住 58.3% 成功率" },
  },
  {
    id: "g5",
    code: "G5",
    name: { en: "Safety Audit & Version Tag", zh: "第 5 关 · 安全复核与版本留档" },
    rule: "Sensor-only inputs + ≤ 5 cm / ≤ 0.35 rad caps + versioned snapshot for rollback",
    desc: {
      en: "Checks that every diff uses only onboard sensors and obeys the step bounds on top of the shared primitives (868 lines in sim, 286 on hardware). Simulation runs fully automatically with zero manual edits; hardware adds read-only human sign-off on safety bounds.",
      zh: "检查代码改动是否只用了机载传感器、有没有遵守步长限幅，并打上版本标签方便随时回退。仿真全程自动跑完、不人工改码；真机多加一步人工只读安全复核，同样不改代码和参数。",
    },
    stat: { en: "Skipping Gates 3–4 costs 13.3 pp and adds 82.7% wait", zh: "跳过门控会让成功率掉 13.3 pp、等待涨 82.7%" },
  },
];

export function initMethodSandbox(root, getLang, openLightbox) {
  let activeTab = "online";
  let activeScenario = "tier2";
  let activeGate = "g4";

  function render() {
    const lang = getLang();
    const tabBtns = [
      { id: "online", label: lang === "zh" ? "在线三层怎么分流" : "Online Three-Tier Loop" },
      { id: "offline", label: lang === "zh" ? "离线五道门怎么把关" : "Offline Five-Gate Check" },
      { id: "arch", label: lang === "zh" ? "离线编译总图 (Fig. 2)" : "Full Pipeline (Fig. 2)" },
    ];

    let bodyHtml = "";
    if (activeTab === "online") {
      const sc = ONLINE_SCENARIOS.find((s) => s.id === activeScenario) || ONLINE_SCENARIOS[1];
      const onNode = (id) => sc.activeNodes.includes(id);
      const onEdge = (id) => sc.activeEdges.includes(id);
      const nodeStyle = (id, col) =>
        onNode(id)
          ? `fill="${col}" fill-opacity="0.22" stroke="${col}" stroke-width="2.6"`
          : `fill="#111827" stroke="#334155" stroke-width="1.4" opacity="0.55"`;
      const edgeStyle = (id, col) =>
        onEdge(id)
          ? `stroke="${col}" stroke-width="3.2" stroke-dasharray="8 5"`
          : `stroke="#334155" stroke-width="1.6" opacity="0.45"`;

      bodyHtml = `
        <div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:18px;">
          ${ONLINE_SCENARIOS.map(
            (s) => `<button class="btn ${s.id === activeScenario ? "btn-accent" : ""}" data-sc="${s.id}" style="font-size:13px;padding:8px 14px;">${s.btn[lang]}</button>`
          ).join("")}
        </div>
        <div class="sandbox-wrap">
          <div class="sandbox-diagram">
            <svg viewBox="0 0 640 340" style="width:100%;height:auto;" aria-label="Interactive Three-Tier Routing Diagram">
              <defs>
                <marker id="arr-g" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,1 L9,5 L0,9 z" fill="#22c55e"/></marker>
                <marker id="arr-b" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,1 L9,5 L0,9 z" fill="#3b82f6"/></marker>
                <marker id="arr-r" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,1 L9,5 L0,9 z" fill="#ef4444"/></marker>
                <marker id="arr-m" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,1 L9,5 L0,9 z" fill="#64748b"/></marker>
              </defs>
              <rect x="14" y="20" width="182" height="70" rx="12" ${nodeStyle("obs", "#38bdf8")} />
              <text x="105" y="46" text-anchor="middle" fill="#f8fafc" font-size="12.5" font-weight="800">System 1 · Frozen π0.5</text>
              <text x="105" y="66" text-anchor="middle" fill="#94a3b8" font-size="10.8">∥ DINO-tiny + URDF FK</text>

              <rect x="224" y="18" width="194" height="74" rx="12" ${nodeStyle("t1", "#f59e0b")} />
              <text x="321" y="46" text-anchor="middle" fill="#fef3c7" font-size="13" font-weight="800">System 0 · Failure Detectors</text>
              <text x="321" y="68" text-anchor="middle" fill="#fcd34d" font-size="10.8">1.38 ms sim / 0.57–0.94 ms real</text>

              <rect x="20" y="148" width="172" height="72" rx="12" ${nodeStyle("fast", "#22c55e")} />
              <text x="106" y="176" text-anchor="middle" fill="#dcfce7" font-size="13" font-weight="800">Nominal Path (0 VLM)</text>
              <text x="106" y="198" text-anchor="middle" fill="#86efac" font-size="10.8">15 raw π0.5 steps</text>

              <rect x="224" y="148" width="192" height="72" rx="12" ${nodeStyle("t2", "#3b82f6")} />
              <text x="320" y="176" text-anchor="middle" fill="#dbeafe" font-size="13" font-weight="800">System 0 · Recovery Skill</text>
              <text x="320" y="198" text-anchor="middle" fill="#93c5fd" font-size="10.8">≤5 cm · ≤0.35 rad · 0 VLM</text>

              <rect x="446" y="148" width="180" height="72" rx="12" ${nodeStyle("t3", "#ef4444")} />
              <text x="536" y="176" text-anchor="middle" fill="#fee2e2" font-size="13" font-weight="800">System 2 · Stateful VLM</text>
              <text x="536" y="198" text-anchor="middle" fill="#fca5a5" font-size="10.8">3× Unsure / Stall / K=8</text>

              <rect x="136" y="264" width="368" height="58" rx="12" ${nodeStyle("arbiter", "#a855f7")} />
              <text x="320" y="289" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="800">Safety Arbiter &amp; 30 Hz Damped-IK</text>
              <text x="320" y="308" text-anchor="middle" fill="#cbd5e1" font-size="10.8">Drop stale replies · Gripper torque check · Write log</text>

              <line x1="196" y1="55" x2="220" y2="55" ${edgeStyle("e-obs-t1", "#38bdf8")} marker-end="url(#arr-b)"/>
              <path d="M270 92 L115 144" fill="none" ${edgeStyle("e-t1-fast", "#22c55e")} marker-end="url(#${onEdge("e-t1-fast") ? "arr-g" : "arr-m"})"/>
              <line x1="320" y1="92" x2="320" y2="143" ${edgeStyle("e-t1-t2", "#3b82f6")} marker-end="url(#${onEdge("e-t1-t2") ? "arr-b" : "arr-m"})"/>
              <path d="M372 92 L525 144" fill="none" ${edgeStyle("e-t1-t3", "#ef4444")} marker-end="url(#${onEdge("e-t1-t3") ? "arr-r" : "arr-m"})"/>

              <path d="M106 220 L235 262" fill="none" ${edgeStyle("e-fast-arb", "#22c55e")} marker-end="url(#${onEdge("e-fast-arb") ? "arr-g" : "arr-m"})"/>
              <line x1="320" y1="220" x2="320" y2="259" ${edgeStyle("e-t2-arb", "#3b82f6")} marker-end="url(#${onEdge("e-t2-arb") ? "arr-b" : "arr-m"})"/>
              <path d="M536 220 L405 262" fill="none" ${edgeStyle("e-t3-arb", "#ef4444")} marker-end="url(#${onEdge("e-t3-arb") ? "arr-r" : "arr-m"})"/>
            </svg>
            <div style="display:flex;justify-content:space-between;align-items:center;padding-top:10px;border-top:1px solid rgba(255,255,255,0.08);font-family:var(--font-mono);font-size:12px;color:#94a3b8;">
              <span>Sensor-Only · Frozen Policy Weights</span>
              <span style="color:${sc.color};font-weight:700;">● ${sc.badge[lang]}</span>
            </div>
          </div>

          <div class="sandbox-inspector">
            <div style="display:flex;align-items:center;gap:12px;">
              <img src="${sc.photo}" alt="Scenario snapshot" style="width:92px;height:62px;object-fit:cover;border-radius:10px;border:1px solid var(--border-light);flex-shrink:0;" />
              <div>
                <div class="badge" style="background:${sc.color}18;color:${sc.color};margin-bottom:5px;">${sc.badge[lang]}</div>
                <h4 style="margin:0;font-size:16px;font-weight:800;">${sc.title[lang]}</h4>
              </div>
            </div>
            <p style="margin:0;font-size:14px;color:var(--ink-secondary);line-height:1.65;">${sc.desc[lang]}</p>
            <pre class="json-box">${JSON.stringify(sc.json, null, 2)}</pre>
          </div>
        </div>
      `;
    } else if (activeTab === "offline") {
      const g = OFFLINE_GATES.find((x) => x.id === activeGate) || OFFLINE_GATES[3];
      bodyHtml = `
        <div class="card">
          <div style="display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px;margin-bottom:22px;">
            ${OFFLINE_GATES.map(
              (item) => `
              <button data-gate="${item.id}" style="
                text-align:left;padding:12px 14px;border-radius:12px;cursor:pointer;
                border:2px solid ${item.id === activeGate ? "var(--violet)" : "var(--border-light)"};
                background:${item.id === activeGate ? "var(--violet-soft)" : "var(--bg-alt)"};
                transition:all 0.15s;
              ">
                <div style="font-family:var(--font-mono);font-size:12px;font-weight:800;color:var(--violet);">${item.code}</div>
                <div style="font-size:13.5px;font-weight:800;color:var(--ink-primary);margin-top:3px;">${item.name[lang].replace(/^第 \d 关 · /, "")}</div>
              </button>`
            ).join("")}
          </div>
          <div style="display:grid;grid-template-columns:1.2fr 1fr;gap:20px;align-items:center;">
            <div>
              <div class="badge badge-violet" style="margin-bottom:8px;">${g.name[lang]}</div>
              <p style="margin:0 0 12px;font-size:15px;color:var(--ink-secondary);line-height:1.68;">${g.desc[lang]}</p>
              <div style="font-family:var(--font-mono);font-size:12.5px;background:var(--bg-subtle);padding:10px 14px;border-radius:10px;color:var(--ink-primary);border:1px solid var(--border-light);">
                <strong>${lang === "zh" ? "通过标准：" : "Pass rule:"}</strong> ${g.rule}
              </div>
            </div>
            <div class="card-dark" style="padding:18px 20px;">
              <div style="font-family:var(--font-mono);font-size:11.5px;color:#c4b5fd;margin-bottom:8px;">${lang === "zh" ? "为什么必须过五道门" : "WHY FIVE GATES MATTER"}</div>
              <div style="font-size:15px;font-weight:800;color:#ffffff;margin-bottom:10px;">${g.stat[lang]}</div>
              <div style="font-size:12.5px;color:#cbd5e1;line-height:1.65;">
                ${
                  lang === "zh"
                    ? "再强的大模型偶尔也会给错建议，如果直接合并代码，坏补丁会越积越多。关掉 G3 和 G4 后，第 5 轮误报直接翻倍、成功率掉 13.3 个百分点、等待时间多了 82.7%。"
                    : "Even strong teachers make a bad edit now and then, so merging patches unchecked pollutes the library. Turning Gates 3 and 4 off more than doubles false alarms, drops round-5 success by 13.3 points, and adds 82.7% wait time."
                }
              </div>
            </div>
          </div>
        </div>
      `;
    } else {
      bodyHtml = `
        <div class="card" style="padding:14px;text-align:center;">
          <img src="./media/figures/fig3_system_architecture.webp" alt="TOCF Offline Compilation & Five-Gate Write-Back" style="width:100%;border-radius:10px;cursor:zoom-in;" data-zoom-src="./media/figures/fig3_system_architecture.webp" />
          <div style="margin-top:10px;font-size:13px;color:var(--ink-muted);">
            ${lang === "zh" ? "点击图片看高清大图：训练日志进沙箱代理生成候选包，过五道门后才进入活跃库 L4，在线直接复用（Deploy → Compile → Reuse）" : "Click to zoom: training logs feed the sandboxed coding agent, and updates enter L4 only after passing all five gates (Deploy → Compile → Reuse)"}
          </div>
        </div>
      `;
    }

    root.innerHTML = `
      <div style="text-align:center;">
        <div class="tab-bar">
          ${tabBtns.map((b) => `<button class="tab-btn ${b.id === activeTab ? "active" : ""}" data-tab="${b.id}">${b.label}</button>`).join("")}
        </div>
      </div>
      ${bodyHtml}
    `;

    root.querySelectorAll("[data-tab]").forEach((btn) =>
      btn.addEventListener("click", () => {
        activeTab = btn.dataset.tab;
        render();
      })
    );
    root.querySelectorAll("[data-sc]").forEach((btn) =>
      btn.addEventListener("click", () => {
        activeScenario = btn.dataset.sc;
        render();
      })
    );
    root.querySelectorAll("[data-gate]").forEach((btn) =>
      btn.addEventListener("click", () => {
        activeGate = btn.dataset.gate;
        render();
      })
    );
    const zoomImg = root.querySelector("[data-zoom-src]");
    if (zoomImg && openLightbox) {
      zoomImg.addEventListener("click", () => openLightbox(zoomImg.dataset.zoomSrc, "Fig. 2 — Offline compilation and five-gate write-back"));
    }
  }

  render();
  return { refresh: render };
}
