// Interactive Method Sandbox: Online Three-Tier Router + Offline 5-Gate Compiler

const ONLINE_SCENARIOS = [
  {
    id: "fast",
    btn: { en: "1. Nominal Motion (~85%) → Fast Path", zh: "1. 正常动作 (~85%) → 快速通道" },
    badge: { en: "TIER 1 PASS · 0 LLM CALLS · 0.59 ms", zh: "Tier-1 放行 · 0 LLM 调用 · 0.59 ms" },
    color: "#22c55e",
    activeNodes: ["obs", "vla", "t1", "fast", "arbiter"],
    activeEdges: ["e-obs-t1", "e-t1-fast", "e-fast-arb"],
    photo: "./media/setup/r1_setup.webp",
    title: {
      en: "Zero-LLM Fast Path on Nominal Chunks",
      zh: "正常动作块走零 LLM 快速通道",
    },
    desc: {
      en: "Deterministic sensor-only Python guards verify both prior outcome and 50-step URDF FK intent in 0.59 ms. When ok & aligned (and since_call < K=8), the robot immediately executes 15 frozen π0.5 steps with zero API wait.",
      zh: "纯传感器 Python 守卫在 0.59 ms 内联合核验历史结果与 50 步 URDF FK 意图。确认无误且未达心跳周期（K=8）时，立即零等待执行 15 步冻结 π0.5 动作块。",
    },
    json: {
      guard_latency_ms: 0.59,
      outcome_guard: "ok (p=0.04)",
      intent_guard: "aligned (rim_clearance=+6.4 cm)",
      tier_routed: "TIER_1_FAST_PATH",
      decision: { mode: "student", steps: 15, llm_calls: 0 },
    },
  },
  {
    id: "tier2",
    btn: { en: "2. Known Failure → Tier-2 Skill (0 LLM)", zh: "2. 已知异常 → Tier-2 有界技能 (0 LLM)" },
    badge: { en: "TIER 2 LOCAL REPAIR · 0 LLM CALLS · <=5 cm", zh: "Tier-2 本地有界修复 · 0 LLM · ≤5 cm" },
    color: "#3b82f6",
    activeNodes: ["obs", "vla", "t1", "t2", "arbiter"],
    activeEdges: ["e-obs-t1", "e-t1-t2", "e-t2-arb"],
    photo: "./media/setup/r2_reroute.webp",
    title: {
      en: "Sub-Millisecond Interception & Bounded Local Skill",
      zh: "亚毫秒级拦截 + 本地有界局部修复",
    },
    desc: {
      en: "When an intent guard detects a low bin rim or wrong-basket semantic route (e.g., Rule-A habit slip under Rule B/C), Tier 2 dispatches a matched compiled skill obeying ||Δp|| ≤ 5 cm, ||Δr|| ≤ 0.35 rad, U_max = 2 — resolving 98.5%–100% of real anomalies locally.",
      zh: "当意图守卫捕获低净空桶沿或语义错篮轨迹（如规则 B/C 下的规则 A 习惯错投）时，Tier-2 匹配执行严格受限（||Δp|| ≤ 5 cm、||Δr|| ≤ 0.35 rad）的局部技能，98.5%–100% 的真机异常零 LLM 本地化解。",
    },
    json: {
      guard_latency_ms: 0.94,
      intent_guard: "misaligned (wrong_basket: blue != target red)",
      matched_skill: "sk_r2_reroute_to_target_basket_v2 (score=0.95)",
      safety_bounds: "||Δp||=3.8 cm <= 5.0 cm, steps=1, U=1/2",
      decision: { mode: "edit", dy_m: +0.036, dz_m: +0.012, llm_calls: 0 },
    },
  },
  {
    id: "tier3",
    btn: { en: "3. Uncertain / Stall / K=8 → Tier-3 LLM", zh: "3. 不确定 / 停滞 / K=8 → Tier-3 教师" },
    badge: { en: "SPARSE ESCALATION · 2.8–9.9 CALLS/EP", zh: "稀疏升级 · 2.8–9.9 次/局" },
    color: "#ef4444",
    activeNodes: ["obs", "vla", "t1", "t3", "arbiter"],
    activeEdges: ["e-obs-t1", "e-t1-t3", "e-t3-arb"],
    photo: "./media/setup/r1_nudge.webp",
    title: {
      en: "Stateful Episodic LLM Supervision Only When Needed",
      zh: "仅在必要边界稀疏升级至带情景记忆的教师模型",
    },
    desc: {
      en: "Depth dropouts, uncertain confidences, 3-segment stalls, exhausted skill retries (U ≥ 2), or periodic K=8 heartbeats escalate to the stateful System-2 teacher with compact local-segment summaries — cutting total calls by 85%–96%.",
      zh: "仅在深度缺失、置信度落入不确定区间、连续 3 段停滞、技能重试达上限或达到 K=8 心跳周期时，携带紧凑局部摘要升级至有状态教师模型，压缩 85%–96% 调用量。",
    },
    json: {
      trigger_reason: "uncertain_intent | heartbeat_K8 | stall_N3",
      episodic_memory: "compact local summary synced (parity w/ Oracle B)",
      teacher_output: { exec_status: "failed", intent_status: "misaligned", mode: "eef", steps: 3 },
      logged_for_compilation: "appended to decision_records.jsonl (label-free)",
    },
  },
];

const OFFLINE_GATES = [
  {
    id: "g1",
    code: "G1",
    name: { en: "Provenance Gate", zh: "Gate 1 · 溯源门" },
    rule: "Trusted recovery in natively successful episodes (support m_min ≥ 3)",
    desc: {
      en: "Restricts skill synthesis strictly to teacher interventions followed by recovered/progressing status in natively successful exploration episodes — blocking noisy edits from failed rollouts.",
      zh: "技能蒸馏严格限定于“老师介入后转为恢复/推进且整局原生成功”的探索簇，从源头杜绝从失败试次学到错误动作。",
    },
    v6stat: { en: "v6 Audit: 5/5 clusters passed provenance", zh: "v6 实测：5/5 聚类簇通过溯源校验" },
  },
  {
    id: "g2",
    code: "G2",
    name: { en: "Unit Tests & Whitelist", zh: "Gate 2 · 单测与白名单门" },
    rule: "100% record-anchored pytest pass + git diff confined to candidates/ & tests/",
    desc: {
      en: "Every candidate module runs sandboxed record-anchored pytest suites and strict git-diff path checks. In our v6 compilation run, Gate 2 caught and blocked generic_container_rim_v1 (rc=1) before it could touch the library.",
      zh: "所有候选模块须在沙箱中 100% 通过记录锚定单测及路径白名单校验。在真实 v6 编译中，Gate 2 成功拦下了未通过单测的通用桶沿候选 v1。",
    },
    v6stat: { en: "v6 Audit: 4/5 passed · 1 broken candidate BLOCKED", zh: "v6 实测：4/5 通过 · 拦截 1 个缺陷候选" },
  },
  {
    id: "g3",
    code: "G3",
    name: { en: "Offline Replay FAR Cap", zh: "Gate 3 · 离线回放误报门" },
    rule: "ΔFAR_hard ≤ +2.0 pp AND ΔRecall_prev ≥ 0 on held-out exp_val",
    desc: {
      en: "Replays the candidate library across thousands of archived validation segments (strictly zero contact with eval), capping aggregate hard-FAR drift at +2.0 pp with zero recall regression on prior guards.",
      zh: "在数千条隔离验证段（严格零接触 eval）上全量回放，限制硬误报增量不超过 +2.0 pp 且历史守卫召回零退化。",
    },
    v6stat: { en: "v6 Audit: 1,710 val segments · Outcome recall 9.3% → 18.0%", zh: "v6 实测：1,710 验证段 · 结果召回 9.3% → 18.0%" },
  },
  {
    id: "g4",
    code: "G4",
    name: { en: "Online Mini-Validation", zh: "Gate 4 · 在线微验证门" },
    rule: "S_val(L_v ∪ ΔL) ≥ S_val(L_v) on live validation seeds",
    desc: {
      en: "Verifies live closed-loop non-regression on exploration-validation layouts before promotion, preventing offline-overfit guards from degrading actual robot dynamics.",
      zh: "在真实闭环验证布局上确认成功率不退化后方予晋级，避免离线过拟合守卫在线上造成动力学干扰。",
    },
    v6stat: { en: "Prevents −10.0 pp ungated pollution collapse (up to −15 pp @ L4)", zh: "彻底避免无门控写回造成的 −10.0 pp 成功率塌陷（L4 达 −15 pp）" },
  },
  {
    id: "g5",
    code: "G5",
    name: { en: "Diff Audit & Version Tag", zh: "Gate 5 · 差异审计与版本快照" },
    rule: "Sensor-only API compliance + physical bounds + immutable tag L_{v+1}",
    desc: {
      en: "Audits compact diffs for zero privileged state and strict safety bounds (≤5 cm, ≤0.35 rad). Simulation runs 100% autonomously (0 human edits); real hardware adds explicit Gate 5 safety sign-off.",
      zh: "审核紧凑代码差异确保零特权状态与严格物理限幅。仿真全程 100% 自治（0 人工改码），真机叠加 Gate 5 安全签核并打不可变版本标签支持瞬时回滚。",
    },
    v6stat: { en: "Immutable tags: lib.v0→v6 (sim) · lib.r0→r3 / c1→c3 (real)", zh: "不可变版本链：lib.v0→v6（仿真）· lib.r0→r3 / c1→c3（真机）" },
  },
];

export function initMethodSandbox(root, getLang, openLightbox) {
  let activeTab = "online";
  let activeScenario = "tier2";
  let activeGate = "g2";

  function render() {
    const lang = getLang();
    const tabBtns = [
      { id: "online", label: lang === "zh" ? "在线三层路由沙盘" : "Online Three-Tier Router" },
      { id: "offline", label: lang === "zh" ? "离线五门防污染编译" : "Offline 5-Gate Compiler" },
      { id: "arch", label: lang === "zh" ? "完整系统架构图 (Fig. 3)" : "Full System Architecture (Fig. 3)" },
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
              <!-- Obs & VLA -->
              <rect x="16" y="22" width="170" height="66" rx="12" ${nodeStyle("obs", "#38bdf8")} />
              <text x="101" y="48" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="700">3× RGB + DINO 3D</text>
              <text x="101" y="68" text-anchor="middle" fill="#94a3b8" font-size="11">Frozen π0.5 + URDF FK</text>

              <!-- Tier 1 Guard -->
              <rect x="225" y="18" width="190" height="74" rx="12" ${nodeStyle("t1", "#f59e0b")} />
              <text x="320" y="46" text-anchor="middle" fill="#fef3c7" font-size="13.5" font-weight="800">TIER 1 · Python Guards</text>
              <text x="320" y="68" text-anchor="middle" fill="#fcd34d" font-size="11">0.59–0.94 ms · Outcome &amp; Intent</text>

              <!-- Fast Path -->
              <rect x="24" y="148" width="166" height="72" rx="12" ${nodeStyle("fast", "#22c55e")} />
              <text x="107" y="176" text-anchor="middle" fill="#dcfce7" font-size="13" font-weight="800">Fast Path (~85%)</text>
              <text x="107" y="198" text-anchor="middle" fill="#86efac" font-size="11">15 π0.5 steps · 0 LLM</text>

              <!-- Tier 2 Skill -->
              <rect x="226" y="148" width="188" height="72" rx="12" ${nodeStyle("t2", "#3b82f6")} />
              <text x="320" y="176" text-anchor="middle" fill="#dbeafe" font-size="13" font-weight="800">TIER 2 · Bounded Skill</text>
              <text x="320" y="198" text-anchor="middle" fill="#93c5fd" font-size="11">≤5 cm · ≤0.35 rad · 0 LLM</text>

              <!-- Tier 3 LLM -->
              <rect x="448" y="148" width="176" height="72" rx="12" ${nodeStyle("t3", "#ef4444")} />
              <text x="536" y="176" text-anchor="middle" fill="#fee2e2" font-size="13" font-weight="800">TIER 3 · Stateful LLM</text>
              <text x="536" y="198" text-anchor="middle" fill="#fca5a5" font-size="11">Uncertain / Stall / K=8</text>

              <!-- Arbiter -->
              <rect x="148" y="264" width="344" height="58" rx="12" ${nodeStyle("arbiter", "#a855f7")} />
              <text x="320" y="289" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="800">Deterministic Safety Arbiter &amp; 30 Hz Damped-IK</text>
              <text x="320" y="308" text-anchor="middle" fill="#cbd5e1" font-size="11">Monotonic epoch · Joint/workspace bounds · Log Decision Record</text>

              <!-- Edges -->
              <line x1="186" y1="55" x2="220" y2="55" ${edgeStyle("e-obs-t1", "#38bdf8")} marker-end="url(#arr-b)"/>
              <path d="M270 92 L115 144" fill="none" ${edgeStyle("e-t1-fast", "#22c55e")} marker-end="url(#${onEdge("e-t1-fast") ? "arr-g" : "arr-m"})"/>
              <line x1="320" y1="92" x2="320" y2="143" ${edgeStyle("e-t1-t2", "#3b82f6")} marker-end="url(#${onEdge("e-t1-t2") ? "arr-b" : "arr-m"})"/>
              <path d="M372 92 L525 144" fill="none" ${edgeStyle("e-t1-t3", "#ef4444")} marker-end="url(#${onEdge("e-t1-t3") ? "arr-r" : "arr-m"})"/>

              <path d="M107 220 L235 262" fill="none" ${edgeStyle("e-fast-arb", "#22c55e")} marker-end="url(#${onEdge("e-fast-arb") ? "arr-g" : "arr-m"})"/>
              <line x1="320" y1="220" x2="320" y2="259" ${edgeStyle("e-t2-arb", "#3b82f6")} marker-end="url(#${onEdge("e-t2-arb") ? "arr-b" : "arr-m"})"/>
              <path d="M536 220 L405 262" fill="none" ${edgeStyle("e-t3-arb", "#ef4444")} marker-end="url(#${onEdge("e-t3-arb") ? "arr-r" : "arr-m"})"/>
            </svg>
            <div style="display:flex;justify-content:space-between;align-items:center;padding-top:10px;border-top:1px solid rgba(255,255,255,0.08);font-family:var(--font-mono);font-size:12px;color:#94a3b8;">
              <span>Sensor-Only Contract · Zero Sim GT</span>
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
            <p style="margin:0;font-size:14px;color:var(--ink-secondary);line-height:1.6;">${sc.desc[lang]}</p>
            <pre class="json-box">${JSON.stringify(sc.json, null, 2)}</pre>
          </div>
        </div>
      `;
    } else if (activeTab === "offline") {
      const g = OFFLINE_GATES.find((x) => x.id === activeGate) || OFFLINE_GATES[1];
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
                <div style="font-size:13.5px;font-weight:800;color:var(--ink-primary);margin-top:3px;">${item.name[lang].replace(/^Gate \d · /, "")}</div>
              </button>`
            ).join("")}
          </div>
          <div style="display:grid;grid-template-columns:1.2fr 1fr;gap:20px;align-items:center;">
            <div>
              <div class="badge badge-violet" style="margin-bottom:8px;">${g.name[lang]}</div>
              <p style="margin:0 0 12px;font-size:15px;color:var(--ink-secondary);line-height:1.68;">${g.desc[lang]}</p>
              <div style="font-family:var(--font-mono);font-size:12.5px;background:var(--bg-subtle);padding:10px 14px;border-radius:10px;color:var(--ink-primary);border:1px solid var(--border-light);">
                <strong>Criterion:</strong> ${g.rule}
              </div>
            </div>
            <div class="card-dark" style="padding:18px 20px;">
              <div style="font-family:var(--font-mono);font-size:11.5px;color:#c4b5fd;margin-bottom:8px;">ANTI-POLLUTION VERIFICATION</div>
              <div style="font-size:15px;font-weight:800;color:#ffffff;margin-bottom:10px;">${g.v6stat[lang]}</div>
              <div style="font-size:12.5px;color:#cbd5e1;line-height:1.6;">
                ${
                  lang === "zh"
                    ? "五门公式：Admit(ΔL) ⇔ Prov ∧ UT ∧ (ΔFAR_hard ≤ 2 pp ∧ ΔRec_prev ≥ 0) ∧ (S_val 不退化) ∧ Audit。跳过五门会导致 −10.0 pp 污染塌陷与 +28% 额外 LLM 调用。"
                    : "Admission rule: Admit(ΔL) ⇔ Prov ∧ UT ∧ (ΔFAR_hard ≤ 2 pp ∧ ΔRec_prev ≥ 0) ∧ (S_val non-inferior) ∧ Audit. Skipping the gates causes a −10.0 pp pollution collapse and +28% LLM calls."
                }
              </div>
            </div>
          </div>
        </div>
      `;
    } else {
      bodyHtml = `
        <div class="card" style="padding:14px;text-align:center;">
          <img src="./media/figures/fig3_system_architecture.webp" alt="GuardCompile Architecture" style="width:100%;border-radius:10px;cursor:zoom-in;" data-zoom-src="./media/figures/fig3_system_architecture.webp" />
          <div style="margin-top:10px;font-size:13px;color:var(--ink-muted);">
            ${lang === "zh" ? "点击图片放大查看完整高清架构图（在线三层控制 + 离线五门编译）" : "Click figure to zoom in high resolution (Online Three-Tier Runtime + Offline 5-Gate Compiler)"}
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
      zoomImg.addEventListener("click", () => openLightbox(zoomImg.dataset.zoomSrc, "Fig. 3 — Closed-Loop Architecture of GuardCompile"));
    }
  }

  render();
  return { refresh: render };
}
