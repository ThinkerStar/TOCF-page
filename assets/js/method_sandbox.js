// Interactive System 2 / 1 / 0 Method Sandbox + Offline 5-Gate Compiler (updated to final L4 paper)

const ONLINE_SCENARIOS = [
  {
    id: "fast",
    btn: { en: "1. Nominal Motion → Fast Path (0 LLM)", zh: "1. 正常动作 → 快速通道 (0 LLM)" },
    badge: { en: "SYSTEM 0 PASS · 1.36 ms SIM / 0.59 ms REAL", zh: "System 0 放行 · 1.36 ms 仿真 / 0.59 ms 真机" },
    color: "#22c55e",
    activeNodes: ["obs", "t1", "fast", "arbiter"],
    activeEdges: ["e-obs-t1", "e-t1-fast", "e-fast-arb"],
    photo: "./media/setup/r1_setup.webp",
    title: {
      en: "Zero-LLM Fast Path Atop Parallelized DINO-tiny",
      zh: "并发 DINO-tiny 感知 + 零 LLM 快速通道",
    },
    desc: {
      en: "Grounding DINO-tiny runs in parallel with frozen π0.5 on a separate GPU (~167 ms hardware total, <2 ms overhead), and compiled Python guards execute in 0.59–1.36 ms. Nominal chunks run 15 π0.5 steps directly; unmatched hard alarms also fall back to π0.5 to prevent escalation spam.",
      zh: "Grounding DINO-tiny 与冻结 π0.5 在独立 GPU 上并发运行（真机总计 ~167 ms，增量 <2 ms），纯 Python 守卫耗时 0.59–1.36 ms。正常动作直接执行 15 步 π0.5；无匹配技能的硬报警同样退回学生避免误升级风暴。",
    },
    json: {
      system0_guard_logic_ms: 1.36,
      parallel_boundary_ms: "167 ms (real) / 332 ms (sim 3-cam)",
      outcome_guard: "ok (0.29% Outcome hard FAR)",
      intent_guard: "aligned (scope applies_to matched)",
      decision: { mode: "student", steps: 15, llm_calls: 0 },
    },
  },
  {
    id: "tier2",
    btn: { en: "2. Recognized Failure → Tier-2 Skill (0 LLM)", zh: "2. 已知失效 → Tier-2 有界技能 (0 LLM)" },
    badge: { en: "SYSTEM 0 TIER 2 · 0 LLM · <=5 cm", zh: "System 0 Tier-2 · 0 LLM · ≤5 cm" },
    color: "#3b82f6",
    activeNodes: ["obs", "t1", "t2", "arbiter"],
    activeEdges: ["e-obs-t1", "e-t1-t2", "e-t2-arb"],
    photo: "./media/setup/r2_reroute.webp",
    title: {
      en: "Local Bounded Repair (Removing It Drops −20.0 pp!)",
      zh: "本地有界修复技能（消融移除暴跌 −20.0 pp！）",
    },
    desc: {
      en: "Matched alarms dispatch the highest-scoring compiled CorrectionSkill obeying ||Δp|| ≤ 5 cm, ||Δr|| ≤ 0.35 rad (U_max=3 for grasp/rim fixes, U_max=16 for multi-step Cartesian rerouting/pre-grasp). In aligned 4-task ablations (n=60), removing Tier 2 skills causes the single largest drop: −20.0 pp (p=0.0018) and +32% LLM wait.",
      zh: "命中守卫报警后立即匹配最高分有界修复技能（||Δp|| ≤ 5 cm、||Δr|| ≤ 0.35 rad；抓取/桶沿 U_max=3，多步改道/预抓取 U_max=16）。四任务对齐消融（n=60）证明移除 Tier 2 技能导致最大幅暴跌：−20.0 pp (p=0.0018) 且等待增加 +32%。",
    },
    json: {
      system0_guard_logic_ms: 0.94,
      intent_guard: "misaligned (wrong_basket | pregrasp_basin | uncover_order)",
      matched_skill: "GeneralPickupPregraspSkill / CoverSkill / RerouteSkill",
      safety_bounds: "||Δp|| <= 4.7 cm, ||Δr|| <= 0.30 rad, U_max = 3 or 16",
      ablation_impact: "Dropping Tier-2 skills: 58.3% -> 38.3% (-20.0 pp, p=0.0018)",
    },
  },
  {
    id: "tier3",
    btn: { en: "3. Debounced Unsure / Stall / K=8 → System 2 VLM", zh: "3. 去抖不确定 / 停滞 / K=8 → System 2 VLM" },
    badge: { en: "SELECTIVE ESCALATION · −85.5% TO −96.3% CALLS", zh: "选择性升级 · 压缩 85.5%–96.3% 调用" },
    color: "#ef4444",
    activeNodes: ["obs", "t1", "t3", "arbiter"],
    activeEdges: ["e-obs-t1", "e-t1-t3", "e-t3-arb"],
    photo: "./media/setup/r1_nudge.webp",
    title: {
      en: "Debounced Escalation to Stateful System 2 Teacher",
      zh: "去抖机制触发有状态 System 2 教师模型",
    },
    desc: {
      en: "System 2 is consulted strictly on three conditions: N_unc=3 consecutive uncertain segments (e.g., low DINO confidence in General Pickup), N_np=3 stalled segments, or sparse K=8 heartbeat checks — followed by up to 2 recovery confirmations. Local segment summaries keep the teacher's episodic memory intact.",
      zh: "严格仅在三种条件触发 System 2：连续 N_unc=3 段不确定（如 General Pickup 检测低置信度）、连续 N_np=3 段无进展停滞或稀疏 K=8 心跳；教师介入后最多跟进 2 次确认，并持续同步本地执行摘要以保持完整情景记忆。",
    },
    json: {
      escalation_rule: "(k_since >= 8) OR (n_np >= 3) OR (n_unc >= 3)",
      teacher_model: "Stateful GPT-6.3 Astra (medium, shared across B/D/E/G+/F)",
      post_edit_followups: "up to 2 confirmations -> return to System 0",
      savings_vs_oracle_B: "-85.5% calls & 14.9x less wait (sim) | -93~96% (real)",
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
      en: "Admits skill synthesis strictly from teacher edits followed by recovered/progressing verdicts in natively successful D_train episodes, demoting unverified clusters to guard-only.",
      zh: "技能蒸馏严格限定于 D_train 原生成功局中“教师编辑后转为恢复/推进”的可信簇，未验证簇自动降级防止错误动作入库。",
    },
    stat: { en: "Frozen L4: 11 active packages (0 dead packages)", zh: "冻结 L4：11 个活跃编译包（0 死代码）" },
  },
  {
    id: "g2",
    code: "G2",
    name: { en: "Unit Tests & Whitelist", zh: "Gate 2 · 单测与白名单门" },
    rule: "100% record-anchored pytest pass + git diff confined to candidates/ & tests/",
    desc: {
      en: "Runs auto-generated record-anchored pytest suites and strict git-diff path whitelists. Blocked cl_v6_generic_container_rim_clearance (rc=1) before it could touch the library; automatic re-synthesis produced v2 (15/15 passed).",
      zh: "在沙箱中 100% 通过记录锚定单测与路径白名单审计。成功拦截单测失败的通用桶沿 v1（rc=1），自动重编译 v2（15/15 通过）后才准入。",
    },
    stat: { en: "General Pickup L4: 26/26 pytest passed · 0 manual edits", zh: "General Pickup L4：26/26 单测全过 · 0 人工改码" },
  },
  {
    id: "g3",
    code: "G3",
    name: { en: "Replay FAR & Scope Hygiene", zh: "Gate 3 · 回放误报与作用域门" },
    rule: "ΔFAR_hard ≤ +2.5 pp AND ΔRec_prev ≥ 0 AND Scope(ΔL) zero cross-task drift",
    desc: {
      en: "Replays candidate libraries over D_val segments while enforcing cross-task scope hygiene via applies_to. Adding General Pickup in L4 produced literally 0 label changes across all 980 prior-task segments.",
      zh: "在 D_val 全量回放并强制 applies_to 跨任务作用域隔离：新增 General Pickup 晋级 L4 时，在前 3 个任务全部 980 段上实现 0 标签扰动。",
    },
    stat: { en: "0 cross-task label changes across 980 prior segments", zh: "前 3 任务 980 段实现 100% 逐段等价（0 干扰）" },
  },
  {
    id: "g4",
    code: "G4",
    name: { en: "Full-Suite Online Mini-Val", zh: "Gate 4 · 全套在线验证门" },
    rule: "S_val(L_v ∪ ΔL) ≥ S_val(L_v) across all tasks on D_val (n=24)",
    desc: {
      en: "Verifies live closed-loop gains across all four tasks on D_val (seeds 200–205). Confirmed L4 lifted General Pickup from 0/6 (A) to 4/6 (C) and 3/6 (F) (62.5% F overall), and cleanly rejected L5_cand when it regressed C (14→8) and F (15→13).",
      zh: "在 D_val 全 4 任务闭环验证：确认 L4 将 General Pickup 从 0/6 (A) 提至 4/6 (C) / 3/6 (F)（总计 62.5% F），并干净拦截了退化的候选 L5_cand。",
    },
    stat: { en: "Cleanly blocked L5_cand regression · L4 confirmed Pareto-optimal", zh: "干净拦截退化的 L5_cand · 确认 L4 帕累托最优" },
  },
  {
    id: "g5",
    code: "G5",
    name: { en: "Diff Audit & Version Tag", zh: "Gate 5 · 差异审计与回滚快照" },
    rule: "Sensor-only API + ||Δp|| ≤ 5 cm, ||Δr|| ≤ 0.35 rad + immutable manifest tag",
    desc: {
      en: "Verifies compact diffs obey sensor-only observability and physical bounds atop fixed primitives (868 sim / 286 real LOC). Simulation is 100% automated (0 manual edits); hardware adds human G5 safety sign-off.",
      zh: "核验纯传感器输入与严格物理限幅（基于一次性 868 仿真 / 286 真机原语行）。仿真 100% 全自动（0 人工改码），真机叠加人工安全签核并支持一键回滚。",
    },
    stat: { en: "Skipping 5 gates drops −10 to −15 pp SR & +43% calls", zh: "跳过五门导致 −10 至 −15 pp 成功率暴跌与 +43% 调用" },
  },
];

export function initMethodSandbox(root, getLang, openLightbox) {
  let activeTab = "online";
  let activeScenario = "tier2";
  let activeGate = "g4";

  function render() {
    const lang = getLang();
    const tabBtns = [
      { id: "online", label: lang === "zh" ? "在线 System 2/1/0 路由沙盘" : "Online System 2/1/0 Router" },
      { id: "offline", label: lang === "zh" ? "离线五门防污染编译" : "Offline 5-Gate Compiler" },
      { id: "arch", label: lang === "zh" ? "完整离线编译流程 (Fig. 2)" : "Full Offline Pipeline (Fig. 2)" },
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
            <svg viewBox="0 0 640 340" style="width:100%;height:auto;" aria-label="Interactive System 2/1/0 Routing Diagram">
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
              <text x="321" y="46" text-anchor="middle" fill="#fef3c7" font-size="13" font-weight="800">System 0 · Tier 1 Guards</text>
              <text x="321" y="68" text-anchor="middle" fill="#fcd34d" font-size="10.8">1.36 ms sim / 0.59–0.94 ms real</text>

              <rect x="20" y="148" width="172" height="72" rx="12" ${nodeStyle("fast", "#22c55e")} />
              <text x="106" y="176" text-anchor="middle" fill="#dcfce7" font-size="13" font-weight="800">Fast Path (0 LLM)</text>
              <text x="106" y="198" text-anchor="middle" fill="#86efac" font-size="10.8">15 raw π0.5 steps</text>

              <rect x="224" y="148" width="192" height="72" rx="12" ${nodeStyle("t2", "#3b82f6")} />
              <text x="320" y="176" text-anchor="middle" fill="#dbeafe" font-size="13" font-weight="800">System 0 · Tier 2 Skill</text>
              <text x="320" y="198" text-anchor="middle" fill="#93c5fd" font-size="10.8">≤5 cm · ≤0.35 rad · 0 LLM</text>

              <rect x="446" y="148" width="180" height="72" rx="12" ${nodeStyle("t3", "#ef4444")} />
              <text x="536" y="176" text-anchor="middle" fill="#fee2e2" font-size="13" font-weight="800">System 2 · Stateful VLM</text>
              <text x="536" y="198" text-anchor="middle" fill="#fca5a5" font-size="10.8">N_unc=3 / Stall / K=8</text>

              <rect x="136" y="264" width="368" height="58" rx="12" ${nodeStyle("arbiter", "#a855f7")} />
              <text x="320" y="289" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="800">Safety Arbiter &amp; 30 Hz Damped-IK Executor</text>
              <text x="320" y="308" text-anchor="middle" fill="#cbd5e1" font-size="10.8">Monotonic epoch · Effort contact · Log Decision Record</text>

              <line x1="196" y1="55" x2="220" y2="55" ${edgeStyle("e-obs-t1", "#38bdf8")} marker-end="url(#arr-b)"/>
              <path d="M270 92 L115 144" fill="none" ${edgeStyle("e-t1-fast", "#22c55e")} marker-end="url(#${onEdge("e-t1-fast") ? "arr-g" : "arr-m"})"/>
              <line x1="320" y1="92" x2="320" y2="143" ${edgeStyle("e-t1-t2", "#3b82f6")} marker-end="url(#${onEdge("e-t1-t2") ? "arr-b" : "arr-m"})"/>
              <path d="M372 92 L525 144" fill="none" ${edgeStyle("e-t1-t3", "#ef4444")} marker-end="url(#${onEdge("e-t1-t3") ? "arr-r" : "arr-m"})"/>

              <path d="M106 220 L235 262" fill="none" ${edgeStyle("e-fast-arb", "#22c55e")} marker-end="url(#${onEdge("e-fast-arb") ? "arr-g" : "arr-m"})"/>
              <line x1="320" y1="220" x2="320" y2="259" ${edgeStyle("e-t2-arb", "#3b82f6")} marker-end="url(#${onEdge("e-t2-arb") ? "arr-b" : "arr-m"})"/>
              <path d="M536 220 L405 262" fill="none" ${edgeStyle("e-t3-arb", "#ef4444")} marker-end="url(#${onEdge("e-t3-arb") ? "arr-r" : "arr-m"})"/>
            </svg>
            <div style="display:flex;justify-content:space-between;align-items:center;padding-top:10px;border-top:1px solid rgba(255,255,255,0.08);font-family:var(--font-mono);font-size:12px;color:#94a3b8;">
              <span>Sensor-Only · Decoupled From Policy Weights</span>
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
              <div style="font-family:var(--font-mono);font-size:11.5px;color:#c4b5fd;margin-bottom:8px;">FIVE-GATE ANTI-POLLUTION VERIFICATION</div>
              <div style="font-size:15px;font-weight:800;color:#ffffff;margin-bottom:10px;">${g.stat[lang]}</div>
              <div style="font-size:12.5px;color:#cbd5e1;line-height:1.6;">
                ${
                  lang === "zh"
                    ? "五门公式：Admit(ΔL) ⇔ Prov ∧ UT ∧ Audit ∧ Scope(ΔL) ∧ (ΔFAR_hard ≤ 2.5 pp ∧ ΔRec_prev ≥ 0) ∧ (S_val 全套不退化)。共享感知原语仅一次性手写 868 行（仿真）/ 286 行（真机），对比全自动合成 3,829 行（超 4.4×）。"
                    : "Admission: Admit(ΔL) ⇔ Prov ∧ UT ∧ Audit ∧ Scope(ΔL) ∧ (ΔFAR_hard ≤ 2.5 pp ∧ ΔRec_prev ≥ 0) ∧ (S_val non-inferior). Shared primitives are 868 sim / 286 real LOC once vs. 3,829 LOC synthesized (>4.4×)."
                }
              </div>
            </div>
          </div>
        </div>
      `;
    } else {
      bodyHtml = `
        <div class="card" style="padding:14px;text-align:center;">
          <img src="./media/figures/fig3_system_architecture.webp" alt="GuardCompile Offline Compilation & 5-Gate Architecture" style="width:100%;border-radius:10px;cursor:zoom-in;" data-zoom-src="./media/figures/fig3_system_architecture.webp" />
          <div style="margin-top:10px;font-size:13px;color:var(--ink-muted);">
            ${lang === "zh" ? "点击图片放大查看高清架构图（离线编译、五门防污染过滤与持续写回，冻结 L4 含 11 包 / 3,829 行）" : "Click figure to zoom in high resolution (Offline compilation, 5-gate filter & write-back, frozen L4: 11 pkgs / 3,829 LOC)"}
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
      zoomImg.addEventListener("click", () => openLightbox(zoomImg.dataset.zoomSrc, "Fig. 2 — Offline Compilation, Five-Gate Filter & Continual Write-Back"));
    }
  }

  render();
  return { refresh: render };
}
