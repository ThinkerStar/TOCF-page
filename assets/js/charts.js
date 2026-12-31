// Interactive SVG Charts & Paper Tables (aligned with main_g7.pdf — zero external CDNs, unified n=60 & 245 real trials)

let tooltipEl = null;
function ensureTooltip() {
  if (!tooltipEl) {
    tooltipEl = document.createElement("div");
    tooltipEl.className = "chart-tooltip";
    document.body.appendChild(tooltipEl);
  }
  return tooltipEl;
}

function bindTooltips(container) {
  const tip = ensureTooltip();
  container.querySelectorAll("[data-tip]").forEach((el) => {
    el.style.cursor = "pointer";
    el.addEventListener("mouseenter", (e) => {
      tip.innerHTML = el.dataset.tip;
      tip.style.opacity = "1";
      tip.style.left = `${Math.min(window.innerWidth - 290, e.clientX + 14)}px`;
      tip.style.top = `${Math.max(12, e.clientY - 12)}px`;
    });
    el.addEventListener("mousemove", (e) => {
      tip.style.left = `${Math.min(window.innerWidth - 290, e.clientX + 14)}px`;
      tip.style.top = `${Math.max(12, e.clientY - 12)}px`;
    });
    el.addEventListener("mouseleave", () => {
      tip.style.opacity = "0";
    });
  });
}

function renderSimParetoChart(sim, lang) {
  const W = 540, H = 296, padL = 48, padR = 24, padT = 28, padB = 46;
  const cw = W - padL - padR, ch = H - padT - padB;
  const xOf = (c) => padL + (c / 50) * cw;
  const yOf = (sr) => padT + ch * (1 - (sr - 28) / 62);

  let grid = "";
  for (const yv of [30, 45, 60, 75, 90]) {
    const y = yOf(yv);
    grid += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#e2e8f0" stroke-dasharray="3 3"/>`;
    grid += `<text x="${padL - 8}" y="${y + 4}" text-anchor="end" font-size="11" fill="#64748b" font-family="var(--font-mono)">${yv}%</text>`;
  }
  for (const xv of [0, 10, 20, 30, 40, 50]) {
    const x = xOf(xv);
    grid += `<text x="${x}" y="${H - 22}" text-anchor="middle" font-size="11" fill="#64748b" font-family="var(--font-mono)">${xv}</text>`;
  }
  grid += `<text x="${padL + cw / 2}" y="${H - 5}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#334155">${lang === "zh" ? "平均每局调用 VLM 次数 ↓" : "Mean VLM Calls / Episode ↓"}</text>`;

  const tb = sim.teacher_b_n60;
  const yCeil = yOf(tb.sr);
  grid += `<line x1="${padL}" y1="${yCeil}" x2="${W - padR}" y2="${yCeil}" stroke="#64748b" stroke-width="1.3" stroke-dasharray="5 4"/>`;
  grid += `<text x="${W - padR - 4}" y="${yCeil - 6}" text-anchor="end" font-size="10.5" fill="#475569" font-style="italic">Teacher B Ceiling (${tb.sr}%, n=60)</text>`;

  grid += `<line x1="${xOf(7.8)}" y1="${yOf(83.5)}" x2="${xOf(46.8)}" y2="${yOf(83.5)}" stroke="#228652" stroke-width="2"/>`;
  grid += `<text x="${xOf(27.3)}" y="${yOf(85.2)}" text-anchor="middle" font-size="11" font-weight="800" fill="#228652">−${tb.f_calls_saved_pct}% VLM Calls · ${tb.f_wait_speedup_x}× Less Wait (vs. B)</text>`;

  const colorMap = { A: "#64748b", "G+": "#a855f7", G: "#8b5cf6", E: "#eab308", C: "#14b8a6", D: "#f97316", F: "#245fa0", B: "#0f172a" };
  const allPts = [...sim.main_table, tb];
  let pts = "";
  allPts.forEach((m) => {
    const x = xOf(m.calls), y = yOf(m.sr);
    const col = colorMap[m.grp] || "#245fa0";
    const r = m.ours ? 9 : m.teacher_b ? 7.5 : 5.8;
    const tip = `<strong>${m.grp} · ${lang === "zh" ? m.name_zh : m.name_en}</strong><br/>Success: ${m.sr}% (${m.wins}/${m.n}) · Score: ${m.score}<br/>Calls/ep: ${m.calls} · Wait: ${m.wait_s}s · Cost: $${m.cost.toFixed(3)}`;
    pts += `<circle cx="${x}" cy="${y}" r="${r}" fill="${col}" stroke="#ffffff" stroke-width="2" data-tip="${tip.replace(/"/g, "&quot;")}"/>`;
    const offsets = {
      A: [9, 4], C: [9, -9], G: [9, 13], E: [-14, -10], D: [10, -8], "G+": [9, 5], F: [12, -8], B: [-72, 18],
    };
    const [dx, dy] = offsets[m.grp] || [8, -8];
    const lbl = m.ours ? "F (Ours · 58.3%)" : m.teacher_b ? "Teacher B (n=60)" : m.grp;
    pts += `<text x="${x + dx}" y="${y + dy}" font-size="${m.ours ? "12" : "10.8"}" font-weight="${m.ours ? "800" : "700"}" fill="${col}">${lbl}</text>`;
  });

  return `
    <div class="chart-card">
      <h4 class="chart-title">${lang === "zh" ? "四任务仿真：成功率与 VLM 调用次数（全部 8 组均 60 局）" : "Four-Task Simulation: Success vs. VLM Calls (All 8 Groups · n=60)"}</h4>
      <p class="chart-sub">${lang === "zh" ? "TOCF F (L4) 做到 58.3%（每局约 6 次调用、$0.15），比 Teacher B 少调 87.5%、等待少 11.8 倍" : "TOCF F reaches 58.3% at 6.0 calls ($0.15), cutting calls by 87.5% and wait by 11.8× vs. Teacher B"}</p>
      <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;">${grid}${pts}</svg>
    </div>
  `;
}

function renderRealBarChart(real, lang) {
  const W = 540, H = 296, padL = 44, padR = 12, padT = 26, padB = 58;
  const cw = W - padL - padR, ch = H - padT - padB;
  const grps = real.r1.map((x) => x.grp);
  const gW = cw / grps.length;
  const barW = Math.min(21, gW * 0.34);
  const yOf = (v) => padT + ch * (1 - v / 100);

  let grid = "";
  for (const yv of [0, 25, 50, 75, 100]) {
    const y = yOf(yv);
    grid += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#e2e8f0" stroke-dasharray="${yv === 0 ? "" : "3 3"}"/>`;
    grid += `<text x="${padL - 8}" y="${y + 4}" text-anchor="end" font-size="11" fill="#64748b" font-family="var(--font-mono)">${yv}%</text>`;
  }

  let bars = "";
  grps.forEach((g, i) => {
    const d1 = real.r1[i], d2 = real.r2[i];
    const cx = padL + i * gW + gW / 2;
    const x1 = cx - barW - 1.5;
    const x2 = cx + 1.5;
    const isOurs = d1.ours;
    const isModeC = d1.mode_c;

    if (isOurs) {
      bars += `<rect x="${cx - barW - 6}" y="${padT - 6}" width="${barW * 2 + 12}" height="${ch + 10}" rx="8" fill="#eef5fd" stroke="#93c5fd" stroke-width="1.2"/>`;
    } else if (isModeC) {
      bars += `<rect x="${cx - barW - 6}" y="${padT - 6}" width="${barW * 2 + 12}" height="${ch + 10}" rx="8" fill="#f0f9ff" stroke="#38bdf8" stroke-width="1.2" stroke-dasharray="4 3"/>`;
    }

    const y1 = yOf(d1.sr);
    const tip1 = `<strong>Task R1 · ${lang === "zh" ? d1.name_zh : d1.name_en}</strong><br/>Success: ${d1.sr.toFixed(1)}% (${d1.count})<br/>95% CI: [${d1.ci[0]}, ${d1.ci[1]}]<br/>Calls: ${d1.calls} · Time: ${d1.time_s}s${d1.speedup_vs_b ? ` (${d1.speedup_vs_b}× faster than B)` : ""}`;
    bars += `<rect x="${x1}" y="${y1}" width="${barW}" height="${yOf(0) - y1}" rx="4" fill="${isModeC ? "#0284c7" : "#245fa0"}" data-tip="${tip1.replace(/"/g, "&quot;")}"/>`;
    bars += `<line x1="${x1 + barW / 2}" y1="${yOf(d1.ci[1])}" x2="${x1 + barW / 2}" y2="${yOf(d1.ci[0])}" stroke="#0f172a" stroke-width="1.3"/>`;
    bars += `<text x="${x1 + barW / 2}" y="${y1 - 5}" text-anchor="middle" font-size="10" font-weight="700" fill="${isModeC ? "#0284c7" : "#245fa0"}">${Math.round(d1.sr)}%</text>`;

    const y2 = yOf(d2.sr);
    const tip2 = `<strong>Task R2 · ${lang === "zh" ? d2.name_zh : d2.name_en}</strong><br/>Success: ${d2.sr.toFixed(1)}% (${d2.count}) · Rules A/B/C: ${d2.rules}<br/>95% CI: [${d2.ci[0]}, ${d2.ci[1]}]<br/>Calls: ${d2.calls} · Time: ${d2.time_s}s${d2.speedup_vs_b ? ` (${d2.speedup_vs_b}× faster than B)` : ""}`;
    bars += `<rect x="${x2}" y="${y2}" width="${barW}" height="${yOf(0) - y2}" rx="4" fill="${isModeC ? "#0d9488" : "#cc6618"}" data-tip="${tip2.replace(/"/g, "&quot;")}"/>`;
    bars += `<line x1="${x2 + barW / 2}" y1="${yOf(d2.ci[1])}" x2="${x2 + barW / 2}" y2="${yOf(d2.ci[0])}" stroke="#0f172a" stroke-width="1.3"/>`;
    bars += `<text x="${x2 + barW / 2}" y="${y2 - 5}" text-anchor="middle" font-size="10" font-weight="700" fill="${isModeC ? "#0d9488" : "#cc6618"}">${Math.round(d2.sr)}%</text>`;

    bars += `<text x="${cx}" y="${H - 34}" text-anchor="middle" font-size="12" font-weight="${isOurs || isModeC ? "800" : "700"}" fill="${isOurs ? "#245fa0" : isModeC ? "#0284c7" : "#0f172a"}">${g}</text>`;
    const shortLbl = { A: "π0.5", G: "LVM", E: "Per.", S2R: "S2R", C: "0-VLM", F: "Ours", B: "Teacher" }[g];
    bars += `<text x="${cx}" y="${H - 18}" text-anchor="middle" font-size="10" fill="#64748b">${shortLbl}</text>`;
  });

  return `
    <div class="chart-card">
      <h4 class="chart-title">${lang === "zh" ? "双臂 PiPER X 真机全配对盲测（245 局 · 含零调用模式 C）" : "Dual-Arm PiPER X Paired Blind Trials (245 Runs · Modes C & F)"}</h4>
      <p class="chart-sub">${lang === "zh" ? "本地零 VLM 模式 C 做到 90%/67%（快 8.5–16.1 倍）；三层 F 做到 100%/80%，对 A/G/E/S2R 零配对败场" : "Zero-VLM mode C hits 90%/67% (8.5×–16.1× faster); 3-Tier F hits 100%/80% with zero paired losses to A, G, E, and S2R"}</p>
      <div style="display:flex;gap:14px;font-size:12px;margin-bottom:8px;flex-wrap:wrap;">
        <span><i style="color:#245fa0;">■</i> Task R1 (Bin-Drop, n=140)</span>
        <span><i style="color:#cc6618;">■</i> Task R2 (3-Rule Sort, n=105)</span>
        <span><i style="color:#0284c7;">■</i> ${lang === "zh" ? "模式 C 零 VLM（90% / 67%）" : "Mode C 0-VLM (90% / 67%)"}</span>
      </div>
      <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;">${grid}${bars}</svg>
      <div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:8px;">
        ${real.pooled_mcnemar.map((m) => `<span class="badge ${m.mode_c ? "badge-blue" : "badge-green"}">${m.mode_c ? "" : "F vs "}${m.vs}: ${m.record} (p=${m.p})</span>`).join("")}
      </div>
    </div>
  `;
}

function renderAlignedAblationsChart(sim, lang) {
  const W = 540, H = 310, padL = 172, padR = 112, padT = 20, padB = 32;
  const cw = W - padL - padR, ch = H - padT - padB;
  const rowH = ch / sim.ablations.length;
  const xZero = padL + cw;
  const scale = cw / 22;

  let rows = `<line x1="${xZero}" y1="${padT}" x2="${xZero}" y2="${H - padB}" stroke="#0f172a" stroke-width="1.5"/>`;
  for (const xv of [-20, -15, -10, -5, 0]) {
    const x = xZero + xv * scale;
    rows += `<line x1="${x}" y1="${padT}" x2="${x}" y2="${H - padB}" stroke="#e2e8f0" stroke-dasharray="3 3"/>`;
    rows += `<text x="${x}" y="${H - 12}" text-anchor="middle" font-size="11" fill="#64748b" font-family="var(--font-mono)">${xv} pp</text>`;
  }

  sim.ablations.forEach((ab, i) => {
    const y = padT + i * rowH + 5;
    const bh = rowH - 10;
    const wSr = Math.abs(ab.delta_sr) * scale;
    const col = ab.delta_sr <= -19 ? "#bc3434" : ab.delta_sr <= -14 ? "#cc6618" : ab.delta_sr <= -13 ? "#b45309" : "#167c8a";
    const tip = `<strong>${lang === "zh" ? ab.label_zh : ab.label_en}</strong><br/>Success: ${ab.sr}% (Δ${ab.delta_sr} pp) · ΔScore: ${ab.delta_score}<br/>Calls: ${ab.calls} · Wait: ${ab.wait_s}s · Cost: $${ab.cost.toFixed(3)}<br/>Paired vs F: ${ab.wl_p}`;
    rows += `<text x="${padL - 10}" y="${y + bh / 2 + 4}" text-anchor="end" font-size="11" font-weight="700" fill="#0f172a">${lang === "zh" ? ab.label_zh : ab.label_en}</text>`;
    rows += `<rect x="${xZero - wSr}" y="${y}" width="${wSr}" height="${bh}" rx="4" fill="${col}" data-tip="${tip.replace(/"/g, "&quot;")}"/>`;
    rows += `<text x="${xZero + 7}" y="${y + bh / 2 + 4}" font-size="11" font-weight="800" fill="${col}">${ab.delta_sr.toFixed(1)} pp</text>`;
  });

  return `
    <div class="chart-card">
      <h4 class="chart-title">${lang === "zh" ? "组件消融实验（四任务 7 个版本，共 420 局）" : "Component Ablations in Simulation (7 Variants · 420 Runs)"}</h4>
      <p class="chart-sub">${lang === "zh" ? "删掉哪个模块都会掉分；去掉本地技能掉得最狠（−20.0 pp），跳过五道门会掉 −13.3 pp 且等待多 82.7%" : "Removing any module lowers performance; dropping Tier 2 skills hurts most (−20.0 pp), and skipping the five gates costs −13.3 pp and +82.7% wait"}</p>
      <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;">${rows}</svg>
    </div>
  `;
}

function renderAmortizationAndLatency(sim, lat, lang) {
  const am = sim.amortization;
  const ood = sim.ood_transfer;
  const simB = lat.sim_bench || {};

  const latItems = [
    { label_en: "Python Guard Logic (Hardware R1 / R2)", label_zh: "Python 守卫判断（真机 R1 / R2）", ms: 0.77, txt: "0.57–0.94 ms", color: "#228652" },
    { label_en: "Python Guard Logic (Sim L4 · 22 guards)", label_zh: "Python 守卫判断（仿真 L4 · 22 个）", ms: lat.sim_guard_l4_ms, txt: "1.38 ms", color: "#167c8a" },
    { label_en: "Hardware Boundary (π0.5 ∥ DINO-tiny)", label_zh: "真机并行总耗时（π0.5 ∥ DINO）", ms: lat.real_parallel_ms, txt: "~167 ms (<2 ms overhead)", color: "#245fa0" },
    { label_en: "Sim Boundary (π0.5 ∥ 3-View DINO)", label_zh: "仿真并行总耗时（π0.5 ∥ 三视角 DINO）", ms: simB.parallel_total_ms?.mean || 332.3, txt: "332 ms (>50× faster than VLM)", color: "#6a3ea5" },
    { label_en: "One VLM Teacher Call (System 2)", label_zh: "调用一次大模型（System 2）", ms: 17000, txt: "14–20 s", color: "#bc3434" },
  ];

  const logMin = Math.log10(0.4), logMax = Math.log10(26000);
  const latBars = latItems
    .map((it) => {
      const pct = Math.max(5, Math.min(100, ((Math.log10(it.ms) - logMin) / (logMax - logMin)) * 100));
      return `
        <div style="margin-bottom:9px;">
          <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:3px;gap:8px;">
            <span style="font-weight:700;color:var(--ink-primary);">${lang === "zh" ? it.label_zh : it.label_en}</span>
            <span style="font-family:var(--font-mono);font-weight:800;color:${it.color};white-space:nowrap;">${it.txt}</span>
          </div>
          <div style="height:9px;background:var(--bg-subtle);border-radius:999px;overflow:hidden;">
            <div style="width:${pct.toFixed(1)}%;height:100%;background:${it.color};border-radius:999px;"></div>
          </div>
        </div>
      `;
    })
    .join("");

  return `
    <div class="chart-card" style="display:flex;flex-direction:column;justify-content:space-between;gap:14px;">
      <div>
        <h4 class="chart-title">${lang === "zh" ? "各环节耗时 + 编译回本速度与零样本装箱" : "Runtime Latency, Cost Payback & Zero-Shot Box Packing"}</h4>
        <p class="chart-sub">${lang === "zh" ? "对数尺度展示并行耗时；下面给出对比逐段教师 B 需要跑多少局才能回本" : "Log-scale runtime breakdown, break-even runs vs. Teacher B, and unseen box-packing transfer"}</p>
        ${latBars}
      </div>
      <div class="grid-3" style="gap:8px;font-family:var(--font-mono);">
        <div style="background:var(--green-soft);border:1px solid #bbf7d0;padding:9px 10px;border-radius:10px;">
          <div style="font-size:10px;color:var(--green);font-weight:700;">${lang === "zh" ? "真机回本" : "REAL PAYBACK"}</div>
          <div style="font-size:16px;font-weight:900;color:var(--green);">${am.real_r1_breakeven_eps} / ${am.real_r2_breakeven_eps} eps</div>
          <div style="font-size:10.5px;color:var(--ink-secondary);">R1 (102c) / R2 (159c)</div>
        </div>
        <div style="background:var(--blue-soft);border:1px solid #bfdbfe;padding:9px 10px;border-radius:10px;">
          <div style="font-size:10px;color:var(--blue);font-weight:700;">${lang === "zh" ? "仿真回本" : "SIM PAYBACK"}</div>
          <div style="font-size:16px;font-weight:900;color:var(--blue);">~${am.sim_synth_breakeven_eps || 14} / ~${am.sim_calls_breakeven_eps || 70} eps</div>
          <div style="font-size:10.5px;color:var(--ink-secondary);">2.6h synth / 2,952c</div>
        </div>
        <div style="background:var(--teal-soft);border:1px solid #99f6e4;padding:9px 10px;border-radius:10px;">
          <div style="font-size:10px;color:var(--teal);font-weight:700;">${lang === "zh" ? "未见装箱 ($0)" : "UNSEEN BOX ($0)"}</div>
          <div style="font-size:16px;font-weight:900;color:var(--teal);">0/9 → ${ood.C_wins}/${ood.n_paired}</div>
          <div style="font-size:10.5px;color:var(--ink-secondary);">Score +${ood.score_lift_pct}% (${ood.A_score}→${ood.C_score})</div>
        </div>
      </div>
    </div>
  `;
}

export function initResultsSection(root, data, getLang, openLightbox) {
  let activeTab = "charts";

  function render() {
    const lang = getLang();
    const tabs = [
      { id: "charts", label: lang === "zh" ? "交互图表" : "Interactive Charts" },
      { id: "tables", label: lang === "zh" ? "论文数据表（表 I–III）" : "Paper Tables (Tables I–III)" },
      { id: "figs", label: lang === "zh" ? "论文原图（图 1–5）" : "Paper Figures (Fig. 1–5)" },
    ];

    let content = "";
    if (activeTab === "charts") {
      content = `
        <div class="grid-2">
          ${renderSimParetoChart(data.simulation, lang)}
          ${renderRealBarChart(data.real_robot, lang)}
          ${renderAlignedAblationsChart(data.simulation, lang)}
          ${renderAmortizationAndLatency(data.simulation, data.latency_breakdown, lang)}
        </div>
      `;
    } else if (activeTab === "tables") {
      const tb = data.simulation.teacher_b_n60;
      content = `
        <div style="display:flex;flex-direction:column;gap:30px;">
          <!-- Table I: Unified 8-Group Main 4-Task Simulation (n=60 across ALL 8 groups) -->
          <div>
            <h3 style="margin:0 0 8px;font-size:18px;font-weight:800;">
              ${lang === "zh" ? "表 I · RoboDojo 四任务测试集结果（全部 8 组均完成 60 局配对评测）" : "Table I · Four-Task RoboDojo Test Results (60 Paired Runs Across All 8 Groups)"}
            </h3>
            <p style="margin:0 0 10px;font-size:13px;color:var(--ink-muted);">
              ${lang === "zh" ? "所有 VLM 组均共用同一个有状态 GPT-6.3 Astra 在线教师。F 相对逐段教师 B 减少 87.5% VLM 调用、等待缩减 11.8 倍、API 成本降 82.6%。右列为 F 对各行的配对胜负与 McNemar p 值。" : "All VLM-assisted methods share the same stateful GPT-6.3 Astra online teacher. Relative to Teacher B (n=60), F cuts calls by 87.5%, wait by 11.8×, and API cost by 82.6%. Right column: paired W–L (McNemar p)."}
            </p>
            <div class="table-wrap">
              <table class="pub-table">
                <thead>
                  <tr>
                    <th>Grp</th>
                    <th>${lang === "zh" ? "方法" : "Method"}</th>
                    <th class="num">SR (%, Wilson CI)</th>
                    <th class="num">Score</th>
                    <th class="num">Bottles / Classify / Cover / Pickup</th>
                    <th class="num">Calls</th>
                    <th class="num">Skills</th>
                    <th class="num">VLM Wait (s)</th>
                    <th class="num">Cost</th>
                    <th class="num">F vs Row (p)</th>
                  </tr>
                </thead>
                <tbody>
                  ${data.simulation.main_table
                    .map(
                      (m) => `
                    <tr class="${m.ours ? "row-ours" : ""}">
                      <td style="font-family:var(--font-mono);font-weight:800;">${m.grp}</td>
                      <td>${lang === "zh" ? m.name_zh : m.name_en}</td>
                      <td class="num">${m.sr.toFixed(1)} [${m.ci[0]}, ${m.ci[1]}]</td>
                      <td class="num">${m.score.toFixed(1)}</td>
                      <td class="num">${m.tasks_counts.join(" · ")}</td>
                      <td class="num">${m.calls.toFixed(2)}</td>
                      <td class="num">${m.skills.toFixed(2)}</td>
                      <td class="num">${m.wait_s.toFixed(1)}</td>
                      <td class="num">$${m.cost.toFixed(3)}</td>
                      <td class="num">${m.wl_p}</td>
                    </tr>`
                    )
                    .join("")}
                  <tr style="background:#f8fafc;border-top:2px solid var(--border-mid);">
                    <td style="font-family:var(--font-mono);font-weight:800;">${tb.grp}</td>
                    <td>${lang === "zh" ? tb.name_zh : tb.name_en}</td>
                    <td class="num">${tb.sr.toFixed(1)} [${tb.ci[0]}, ${tb.ci[1]}]</td>
                    <td class="num">${tb.score.toFixed(1)}</td>
                    <td class="num">${tb.tasks_counts.join(" · ")}</td>
                    <td class="num">${tb.calls.toFixed(2)}</td>
                    <td class="num">0.00</td>
                    <td class="num">${tb.wait_s.toFixed(1)}</td>
                    <td class="num">$${tb.cost.toFixed(3)}</td>
                    <td class="num">${tb.wl_p}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- Table II: Simplified Guard Accuracy & Runtime L0 -> L4 (2,898 unseen Teacher B chunks) -->
          <div>
            <h3 style="margin:0 0 8px;font-size:18px;font-weight:800;">
              ${lang === "zh" ? "表 II · 守卫离线准确度与耗时（L0→L4，全部 2,898 条未见 Teacher B 片段 / 52 个异常局）" : "Table II · Offline Guard Accuracy & Runtime (L0→L4 on All 2,898 Unseen Teacher B Chunks)"}
            </h3>
            <div class="table-wrap">
              <table class="pub-table">
                <thead>
                  <tr>
                    <th>${lang === "zh" ? "库版本" : "Library"}</th>
                    <th class="num">#G</th>
                    <th class="num">Recall ↑</th>
                    <th class="num">Prec. ↑</th>
                    <th class="num">FAR ↓</th>
                    <th class="num">${lang === "zh" ? "提前拦住 (Early Catch) ↑" : "Early Catch ↑"}</th>
                    <th class="num">Time (ms) ↓</th>
                  </tr>
                </thead>
                <tbody>
                  ${data.simulation.guard_fidelity
                    .map(
                      (g) => `
                    <tr class="${g.ours ? "row-ours" : ""}">
                      <td>${lang === "zh" ? g.label_zh : g.label_en}</td>
                      <td class="num">${g.n_guards}</td>
                      <td class="num">${g.rec.toFixed(1)}%</td>
                      <td class="num">${g.prec != null ? g.prec.toFixed(1) + "%" : "—"}</td>
                      <td class="num">${g.far.toFixed(2)}%</td>
                      <td class="num">${g.early_catch.toFixed(1)}%</td>
                      <td class="num">${g.lat_ms.toFixed(2)}</td>
                    </tr>`
                    )
                    .join("")}
                </tbody>
              </table>
            </div>
          </div>

          <!-- Table III: Real Robot (245 Fully Paired Blind Trials) -->
          <div>
            <h3 style="margin:0 0 8px;font-size:18px;font-weight:800;">
              ${lang === "zh" ? "表 III · 双臂 AgileX PiPER X 真机评测（245 局全配对盲测，零人工介入）" : "Table III · Real-Robot Results on AgileX PiPER X (245 Fully Paired Blind Trials, Zero Human Interventions)"}
            </h3>
            <div class="table-wrap">
              <table class="pub-table">
                <thead>
                  <tr>
                    <th>Grp</th>
                    <th>${lang === "zh" ? "方法（PiPER X）" : "Method (PiPER X)"}</th>
                    <th class="num">R1 SR (%)</th>
                    <th class="num">R1 Calls</th>
                    <th class="num">R1 Time (s)</th>
                    <th class="num">R1 p vs F</th>
                    <th class="num">R2 SR (%)</th>
                    <th class="num">R2 Rule A/B/C</th>
                    <th class="num">R2 Calls</th>
                    <th class="num">R2 Time (s)</th>
                    <th class="num">R2 p vs F</th>
                  </tr>
                </thead>
                <tbody>
                  ${data.real_robot.r1
                    .map((r1, i) => {
                      const r2 = data.real_robot.r2[i];
                      const rowCls = r1.ours ? "row-ours" : r1.mode_c ? "row-mode-c" : "";
                      return `
                      <tr class="${rowCls}">
                        <td style="font-family:var(--font-mono);font-weight:800;${r1.mode_c ? "color:#0284c7;" : ""}">${r1.grp}</td>
                        <td>${r1.mode_c ? `<strong>${lang === "zh" ? r1.name_zh : r1.name_en}</strong>` : (lang === "zh" ? r1.name_zh : r1.name_en)}</td>
                        <td class="num">${r1.sr.toFixed(1)} (${r1.count})</td>
                        <td class="num">${r1.calls.toFixed(2)}</td>
                        <td class="num">${r1.time_s.toFixed(1)}</td>
                        <td class="num">${r1.p_vs_f}</td>
                        <td class="num">${r2.sr.toFixed(1)} (${r2.count})</td>
                        <td class="num">${r2.rules}</td>
                        <td class="num">${r2.calls.toFixed(2)}</td>
                        <td class="num">${r2.time_s.toFixed(1)}</td>
                        <td class="num">${r2.p_vs_f}</td>
                      </tr>`;
                    })
                    .join("")}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      `;
    } else {
      content = `
        <div class="grid-2">
          ${data.figures
            .map(
              (f) => `
            <div class="fig-card" data-fig-src="${f.webp}" data-fig-cap="${(f.caption[lang] || f.caption.en).replace(/"/g, "&quot;")}">
              <img src="${f.webp}" alt="${f.caption.en}" loading="lazy" />
              <div class="fig-cap">${f.caption[lang]}</div>
            </div>`
            )
            .join("")}
        </div>
      `;
    }

    root.innerHTML = `
      <div style="text-align:center;">
        <div class="tab-bar">
          ${tabs.map((tb) => `<button class="tab-btn ${tb.id === activeTab ? "active" : ""}" data-rtab="${tb.id}">${tb.label}</button>`).join("")}
        </div>
      </div>
      ${content}
    `;

    root.querySelectorAll("[data-rtab]").forEach((btn) =>
      btn.addEventListener("click", () => {
        activeTab = btn.dataset.rtab;
        render();
      })
    );
    root.querySelectorAll("[data-fig-src]").forEach((card) =>
      card.addEventListener("click", () => openLightbox(card.dataset.figSrc, card.dataset.figCap))
    );
    bindTooltips(root);
  }

  render();
  return { refresh: render };
}
