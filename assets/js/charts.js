// Zero-CDN Crisp Interactive SVG Publication Charts + Hover Tooltips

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

function renderRealBarChart(real, lang) {
  const W = 540, H = 290, padL = 44, padR = 16, padT = 26, padB = 56;
  const cw = W - padL - padR, ch = H - padT - padB;
  const grps = real.r1.map((x) => x.grp);
  const gW = cw / grps.length;
  const barW = Math.min(24, gW * 0.34);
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
    const x1 = cx - barW - 2;
    const x2 = cx + 2;
    const isOurs = d1.ours;

    if (isOurs) {
      bars += `<rect x="${cx - barW - 8}" y="${padT - 6}" width="${barW * 2 + 16}" height="${ch + 10}" rx="8" fill="#eef5fd" stroke="#93c5fd" stroke-width="1.2"/>`;
    }

    // R1 bar + Wilson CI
    const y1 = yOf(d1.sr);
    const tip1 = `<strong>Task R1 · ${lang === "zh" ? d1.name_zh : d1.name_en}</strong><br/>SR: ${d1.sr.toFixed(1)}% (${d1.count})<br/>95% CI: [${d1.ci[0]}, ${d1.ci[1]}]<br/>Calls: ${d1.calls} · Time: ${d1.time_s}s`;
    bars += `<rect x="${x1}" y="${y1}" width="${barW}" height="${yOf(0) - y1}" rx="4" fill="#245fa0" data-tip="${tip1.replace(/"/g, "&quot;")}"/>`;
    bars += `<line x1="${x1 + barW / 2}" y1="${yOf(d1.ci[1])}" x2="${x1 + barW / 2}" y2="${yOf(d1.ci[0])}" stroke="#0f172a" stroke-width="1.4"/>`;
    bars += `<text x="${x1 + barW / 2}" y="${y1 - 5}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#245fa0">${Math.round(d1.sr)}%</text>`;

    // R2 bar + Wilson CI
    const y2 = yOf(d2.sr);
    const tip2 = `<strong>Task R2 · ${lang === "zh" ? d2.name_zh : d2.name_en}</strong><br/>SR: ${d2.sr.toFixed(1)}% (${d2.count}) · Rules A/B/C: ${d2.rules}<br/>95% CI: [${d2.ci[0]}, ${d2.ci[1]}]<br/>Calls: ${d2.calls} · Time: ${d2.time_s}s`;
    bars += `<rect x="${x2}" y="${y2}" width="${barW}" height="${yOf(0) - y2}" rx="4" fill="#cc6618" data-tip="${tip2.replace(/"/g, "&quot;")}"/>`;
    bars += `<line x1="${x2 + barW / 2}" y1="${yOf(d2.ci[1])}" x2="${x2 + barW / 2}" y2="${yOf(d2.ci[0])}" stroke="#0f172a" stroke-width="1.4"/>`;
    bars += `<text x="${x2 + barW / 2}" y="${y2 - 5}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#cc6618">${Math.round(d2.sr)}%</text>`;

    bars += `<text x="${cx}" y="${H - 34}" text-anchor="middle" font-size="12" font-weight="${isOurs ? "800" : "700"}" fill="${isOurs ? "#245fa0" : "#0f172a"}">${g}</text>`;
    const shortLbl = { A: "π0.5", G: "LVM", E: "Per.", S2R: "S2R", F: "Ours", B: "Oracle" }[g];
    bars += `<text x="${cx}" y="${H - 18}" text-anchor="middle" font-size="10.5" fill="#64748b">${shortLbl}</text>`;
  });

  return `
    <div class="chart-card">
      <h4 class="chart-title">${lang === "zh" ? "真机双任务配对盲测成功率（176 局 · 95% Wilson CI）" : "Physical Dual-Arm Paired Benchmark (176 Blind Trials · 95% Wilson CI)"}</h4>
      <p class="chart-sub">${lang === "zh" ? "悬停柱体查看精确胜率、CI、LLM 调用与耗时 · 合并配对 McNemar 零败场" : "Hover bars for exact SR, Wilson CI, calls & wall-clock time · Zero paired losses"}</p>
      <div style="display:flex;gap:14px;font-size:12px;margin-bottom:8px;">
        <span><i style="color:#245fa0;">■</i> Task R1 (Geometric Bin-Drop)</span>
        <span><i style="color:#cc6618;">■</i> Task R2 (3-Rule Semantic Sort)</span>
      </div>
      <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;">${grid}${bars}</svg>
      <div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:8px;">
        ${real.pooled_mcnemar.map((m) => `<span class="badge badge-green">F vs ${m.vs}: ${m.record} (p=${m.p})</span>`).join("")}
      </div>
    </div>
  `;
}

function renderRealWritebackChart(real, lang) {
  const W = 540, H = 290, padL = 44, padR = 24, padT = 24, padB = 46;
  const cw = W - padL - padR, ch = H - padT - padB;
  const xs = [0, 1, 2, 3].map((i) => padL + (cw * i) / 3);
  const yOf = (v) => padT + ch * (1 - v / 100);

  let grid = "";
  for (const yv of [0, 25, 50, 75, 100]) {
    const y = yOf(yv);
    grid += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#e2e8f0" stroke-dasharray="${yv === 0 ? "" : "3 3"}"/>`;
    grid += `<text x="${padL - 8}" y="${y + 4}" text-anchor="end" font-size="11" fill="#64748b" font-family="var(--font-mono)">${yv}%</text>`;
  }

  // Baseline dashed lines (Pure pi0.5 R1 50%, R2 20%)
  grid += `<line x1="${padL}" y1="${yOf(50)}" x2="${W - padR}" y2="${yOf(50)}" stroke="#245fa0" stroke-width="1.2" stroke-dasharray="5 4" opacity="0.55"/>`;
  grid += `<text x="${W - padR - 4}" y="${yOf(50) - 5}" text-anchor="end" font-size="10" fill="#245fa0">Pure π0.5 R1 (50%)</text>`;
  grid += `<line x1="${padL}" y1="${yOf(20)}" x2="${W - padR}" y2="${yOf(20)}" stroke="#cc6618" stroke-width="1.2" stroke-dasharray="5 4" opacity="0.55"/>`;
  grid += `<text x="${W - padR - 4}" y="${yOf(20) - 5}" text-anchor="end" font-size="10" fill="#cc6618">Pure π0.5 R2 (20%)</text>`;

  function seriesSvg(arr, color, name) {
    const pts = arr.map((d, i) => `${xs[i]},${yOf(d.sr)}`).join(" ");
    const bandTop = arr.map((d, i) => `${xs[i]},${yOf(d.ci[1])}`).join(" ");
    const bandBot = [...arr].reverse().map((d, ri) => `${xs[arr.length - 1 - ri]},${yOf(d.ci[0])}`).join(" ");
    let s = `<polygon points="${bandTop} ${bandBot}" fill="${color}" fill-opacity="0.12"/>`;
    s += `<polyline points="${pts}" fill="none" stroke="${color}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>`;
    arr.forEach((d, i) => {
      const tip = `<strong>${name} · ${d.round}</strong><br/>SR: ${d.sr}% (n=${d.n})<br/>95% CI: [${d.ci[0]}, ${d.ci[1]}]<br/>Calls: ${d.calls} · Time: ${d.time_s}s`;
      s += `<circle cx="${xs[i]}" cy="${yOf(d.sr)}" r="5.5" fill="${color}" stroke="#ffffff" stroke-width="2" data-tip="${tip.replace(/"/g, "&quot;")}"/>`;
      s += `<text x="${xs[i]}" y="${yOf(d.sr) - 10}" text-anchor="middle" font-size="11" font-weight="800" fill="${color}">${Math.round(d.sr)}%</text>`;
    });
    return s;
  }

  const labels = ["Round 0", "Round 1", "Round 2", "Final Blind Eval"];
  const xAxis = labels.map((l, i) => `<text x="${xs[i]}" y="${H - 16}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#334155">${l}</text>`).join("");

  return `
    <div class="chart-card">
      <h4 class="chart-title">${lang === "zh" ? "真机在线五门持续写回曲线（不修改 π0.5 权重）" : "On-Robot Five-Gate Continual Write-Back (Frozen π0.5 Weights)"}</h4>
      <p class="chart-sub">${lang === "zh" ? "严格隔离 explore 与 eval：R1 从 78%→100%，R2 从 25%→80%" : "Strict explore-only compilation, blind eval isolated: R1 78%→100%, R2 25%→80%"}</p>
      <div style="display:flex;gap:14px;font-size:12px;margin-bottom:8px;">
        <span><i style="color:#245fa0;">●</i> Task R1 (lib.r0 → r3)</span>
        <span><i style="color:#cc6618;">●</i> Task R2 (lib.r0 → c3)</span>
      </div>
      <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;">
        ${grid}
        ${seriesSvg(real.writeback_r1, "#245fa0", "Task R1")}
        ${seriesSvg(real.writeback_r2, "#cc6618", "Task R2")}
        ${xAxis}
      </svg>
    </div>
  `;
}

function renderSimParetoChart(sim, lang) {
  const W = 540, H = 290, padL = 48, padR = 24, padT = 26, padB = 46;
  const cw = W - padL - padR, ch = H - padT - padB;
  const xOf = (c) => padL + (c / 82) * cw;
  const yOf = (sr) => padT + ch * (1 - (sr - 28) / 28);

  let grid = "";
  for (const yv of [30, 35, 40, 45, 50, 55]) {
    const y = yOf(yv);
    grid += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#e2e8f0" stroke-dasharray="3 3"/>`;
    grid += `<text x="${padL - 8}" y="${y + 4}" text-anchor="end" font-size="11" fill="#64748b" font-family="var(--font-mono)">${yv}%</text>`;
  }
  for (const xv of [0, 20, 40, 60, 80]) {
    const x = xOf(xv);
    grid += `<text x="${x}" y="${H - 22}" text-anchor="middle" font-size="11" fill="#64748b" font-family="var(--font-mono)">${xv}</text>`;
  }
  grid += `<text x="${padL + cw / 2}" y="${H - 5}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#334155">${lang === "zh" ? "平均每局 LLM 教师调用次数 ↓" : "Mean LLM Teacher Calls / Episode ↓"}</text>`;

  // Oracle ceiling dashed line
  const yCeil = yOf(46.7);
  grid += `<line x1="${padL}" y1="${yCeil}" x2="${W - padR}" y2="${yCeil}" stroke="#64748b" stroke-width="1.3" stroke-dasharray="5 4"/>`;
  grid += `<text x="${W - padR - 4}" y="${yCeil - 6}" text-anchor="end" font-size="10.5" fill="#475569" font-style="italic">Oracle B Ceiling (46.7%)</text>`;

  // Highlight savings arrow between F (9.87) and B (66.57)
  grid += `<line x1="${xOf(11.5)}" y1="${yOf(52.5)}" x2="${xOf(65)}" y2="${yOf(52.5)}" stroke="#228652" stroke-width="2"/>`;
  grid += `<text x="${xOf(38)}" y="${yOf(53.4)}" text-anchor="middle" font-size="11" font-weight="800" fill="#228652">−85.2% Calls · −88.3% Wait · −81.9% Cost</text>`;

  const colorMap = { A: "#64748b", "B'": "#06b6d4", C: "#228652", G: "#8b5cf6", D: "#f97316", E: "#eab308", "G+": "#a855f7", F: "#245fa0", B: "#0f172a" };
  let pts = "";
  sim.main_table.forEach((m) => {
    const x = xOf(m.calls), y = yOf(m.sr);
    const col = colorMap[m.grp] || "#245fa0";
    const r = m.ours ? 9 : 6;
    const tip = `<strong>${m.grp} · ${lang === "zh" ? m.name_zh : m.name_en}</strong><br/>Native SR: ${m.sr}% · Score: ${m.score}<br/>Calls/ep: ${m.calls} · Wait: ${m.wait_s}s · Cost: $${m.cost.toFixed(3)}`;
    pts += `<circle cx="${x}" cy="${y}" r="${r}" fill="${col}" stroke="#ffffff" stroke-width="2" data-tip="${tip.replace(/"/g, "&quot;")}"/>`;
    const dx = m.grp === "G+" ? 10 : m.grp === "E" ? -12 : m.grp === "F" ? 12 : 8;
    const dy = m.grp === "G" ? -10 : m.grp === "A" ? 14 : m.grp === "F" ? -10 : -8;
    pts += `<text x="${x + dx}" y="${y + dy}" font-size="${m.ours ? "12" : "11"}" font-weight="${m.ours ? "800" : "700"}" fill="${col}">${m.grp}${m.ours ? " (Ours)" : ""}</text>`;
  });

  return `
    <div class="chart-card">
      <h4 class="chart-title">${lang === "zh" ? "仿真成本–成功率帕累托前沿（5 任务 · n=30/组）" : "Simulation Cost–Success Pareto Frontier (5 Tasks · n=30/group)"}</h4>
      <p class="chart-sub">${lang === "zh" ? "越靠左上越优：GuardCompile (F) 以 15% 的 LLM 调用打平 Oracle B" : "Upper-left is better: GuardCompile (F) matches Oracle B at 15% of LLM calls"}</p>
      <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;">${grid}${pts}</svg>
    </div>
  `;
}

function renderAblationAndLatency(sim, lat, lang) {
  // Component Ablations diverging horizontal bars
  const W = 540, H = 290, padL = 148, padR = 115, padT = 22, padB = 34;
  const cw = W - padL - padR, ch = H - padT - padB;
  const rowH = ch / sim.ablations.length;
  const xZero = padL + cw;
  const scale = cw / 15; // -15 pp to 0

  let rows = `<line x1="${xZero}" y1="${padT}" x2="${xZero}" y2="${H - padB}" stroke="#0f172a" stroke-width="1.5"/>`;
  for (const xv of [-15, -10, -5, 0]) {
    const x = xZero + xv * scale;
    rows += `<line x1="${x}" y1="${padT}" x2="${x}" y2="${H - padB}" stroke="#e2e8f0" stroke-dasharray="3 3"/>`;
    rows += `<text x="${x}" y="${H - 12}" text-anchor="middle" font-size="11" fill="#64748b" font-family="var(--font-mono)">${xv} pp</text>`;
  }

  sim.ablations.forEach((ab, i) => {
    const y = padT + i * rowH + 6;
    const bh = rowH - 12;
    const wSr = Math.abs(ab.delta_sr) * scale;
    const col = ab.delta_sr <= -10 ? "#bc3434" : ab.delta_sr <= -6 ? "#cc6618" : "#245fa0";
    const tip = `<strong>${lang === "zh" ? ab.label_zh : ab.label_en}</strong><br/>ΔSR: ${ab.delta_sr} pp · ΔScore: ${ab.delta_score}<br/>${lang === "zh" ? ab.note_zh : ab.note_en}`;
    rows += `<text x="${padL - 10}" y="${y + bh / 2 + 4}" text-anchor="end" font-size="11.5" font-weight="700" fill="#0f172a">${lang === "zh" ? ab.label_zh : ab.label_en}</text>`;
    if (wSr > 0) {
      rows += `<rect x="${xZero - wSr}" y="${y}" width="${wSr}" height="${bh}" rx="4" fill="${col}" data-tip="${tip.replace(/"/g, "&quot;")}"/>`;
    } else {
      rows += `<rect x="${xZero - 6}" y="${y}" width="6" height="${bh}" rx="3" fill="#167c8a" data-tip="${tip.replace(/"/g, "&quot;")}"/>`;
    }
    rows += `<text x="${xZero + 8}" y="${y + bh / 2 + 4}" font-size="11" font-weight="700" fill="${col}">${ab.delta_sr === 0 ? "−1.0 Sc" : ab.delta_sr + " pp"}</text>`;
  });

  // Latency log-scale transparent breakdown
  const simB = lat.sim_bench || {};
  const latItems = [
    { label_en: "Tier-1 Python Guard (Real R1)", label_zh: "Tier-1 Python 守卫（真机 R1）", ms: lat.real_guard_r1_ms, color: "#228652" },
    { label_en: "Tier-1 Python Guard (Real R2)", label_zh: "Tier-1 Python 守卫（真机 R2）", ms: lat.real_guard_r2_ms, color: "#167c8a" },
    { label_en: "Grounding DINO-tiny (Real GPU 1)", label_zh: "本地 Grounding DINO（真机）", ms: lat.real_dino_ms, color: "#cc6618" },
    { label_en: "Frozen π0.5 Action Chunk (H=50)", label_zh: "冻结 π0.5 动作块推理 (H=50)", ms: lat.real_pi05_ms, color: "#245fa0" },
    { label_en: "Sim Parallel Tier-1 (π0.5 ∥ 3-Cam DINO)", label_zh: "仿真并发 Tier-1（π0.5 ∥ 三路 DINO）", ms: simB.parallel_total_ms?.median || 332.9, color: "#6a3ea5" },
    { label_en: "Tier-3 VLM Teacher Review (14–20 s)", label_zh: "Tier-3 VLM 大模型审核（14–20 秒）", ms: lat.real_llm_s * 1000, color: "#bc3434" },
  ];

  const logMin = Math.log10(0.3), logMax = Math.log10(25000);
  const latBars = latItems
    .map((it) => {
      const pct = Math.max(4, Math.min(100, ((Math.log10(it.ms) - logMin) / (logMax - logMin)) * 100));
      const valTxt = it.ms >= 1000 ? `${(it.ms / 1000).toFixed(1)} s` : `${it.ms.toFixed(it.ms < 10 ? 2 : 1)} ms`;
      return `
        <div style="margin-bottom:10px;">
          <div style="display:flex;justify-content:space-between;font-size:12.5px;margin-bottom:4px;">
            <span style="font-weight:700;color:var(--ink-primary);">${lang === "zh" ? it.label_zh : it.label_en}</span>
            <span style="font-family:var(--font-mono);font-weight:800;color:${it.color};">${valTxt}</span>
          </div>
          <div style="height:10px;background:var(--bg-subtle);border-radius:999px;overflow:hidden;">
            <div style="width:${pct.toFixed(1)}%;height:100%;background:${it.color};border-radius:999px;"></div>
          </div>
        </div>
      `;
    })
    .join("");

  return `
    <div class="chart-card">
      <h4 class="chart-title">${lang === "zh" ? "六项组件消融影响（210 局仿真 · 相对完整 GuardCompile F）" : "Component Ablation Impact (210 Episodes · Relative to Full GuardCompile F)"}</h4>
      <p class="chart-sub">${lang === "zh" ? "去掉五门防污染过滤暴跌 −10.0 pp；去掉情景记忆暴跌 −13.4 pp" : "Dropping 5-gate filter causes −10.0 pp collapse; stateless teacher drops −13.4 pp"}</p>
      <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;">${rows}</svg>
    </div>
    <div class="chart-card">
      <h4 class="chart-title">${lang === "zh" ? "三段延迟透明拆解（对数尺度 · 实测基准）" : "Transparent Three-Stage Latency Breakdown (Log Scale · Measured)"}</h4>
      <p class="chart-sub">${lang === "zh" ? "纯 Python 守卫 <1 ms（比 17 s VLM 快 >18,000×），感知与 π0.5 并发执行" : "Python guard <1 ms (>18,000× faster than 17 s VLM); perception runs in parallel with π0.5"}</p>
      <div style="margin-top:14px;">${latBars}</div>
    </div>
  `;
}

export function initResultsSection(root, data, getLang, openLightbox) {
  let activeTab = "charts";

  function render() {
    const lang = getLang();
    const tabs = [
      { id: "charts", label: lang === "zh" ? "交互式图表" : "Interactive Charts" },
      { id: "tables", label: lang === "zh" ? "出版级完整数据表" : "Publication Tables" },
      { id: "figs", label: lang === "zh" ? "论文高清插图（图 1–9）" : "Paper Figures (Fig. 1–9)" },
    ];

    let content = "";
    if (activeTab === "charts") {
      content = `
        <div class="grid-2">
          ${renderRealBarChart(data.real_robot, lang)}
          ${renderRealWritebackChart(data.real_robot, lang)}
          ${renderSimParetoChart(data.simulation, lang)}
          ${renderAblationAndLatency(data.simulation, data.latency_breakdown, lang)}
        </div>
      `;
    } else if (activeTab === "tables") {
      content = `
        <div style="display:flex;flex-direction:column;gap:28px;">
          <div>
            <h3 style="margin:0 0 10px;font-size:18px;font-weight:800;">
              ${lang === "zh" ? "表 VI · 双臂 AgileX PiPER X 真机配对盲测（176 局，0 人工介入）" : "Table VI · Physical Dual-Arm AgileX PiPER X Evaluation (176 Paired Blind Trials, 0 Interventions)"}
            </h3>
            <div class="table-wrap">
              <table class="pub-table">
                <thead>
                  <tr>
                    <th>Grp</th>
                    <th>${lang === "zh" ? "方法" : "Method"}</th>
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
                      return `
                      <tr class="${r1.ours ? "row-ours" : ""}">
                        <td style="font-family:var(--font-mono);font-weight:800;">${r1.grp}</td>
                        <td>${lang === "zh" ? r1.name_zh : r1.name_en}</td>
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

          <div>
            <h3 style="margin:0 0 10px;font-size:18px;font-weight:800;">
              ${lang === "zh" ? "表 II · RoboDojo 五任务统一对比（30 局配对/组，270 局，0 通道故障）" : "Table II · Unified 5-Task RoboDojo Comparison (30 Paired Episodes/Group, 270 Episodes)"}
            </h3>
            <div class="table-wrap">
              <table class="pub-table">
                <thead>
                  <tr>
                    <th>Grp</th>
                    <th>${lang === "zh" ? "方法" : "Method"}</th>
                    <th class="num">Native SR (%)</th>
                    <th class="num">Score</th>
                    <th class="num">Phase 1 SR</th>
                    <th class="num">Phase 2 SR</th>
                    <th class="num">Calls/Ep</th>
                    <th class="num">Wait (s)</th>
                    <th class="num">Est. Cost</th>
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
                      <td class="num">${m.p1_sr.toFixed(1)}%</td>
                      <td class="num">${m.p2_sr.toFixed(1)}%</td>
                      <td class="num">${m.calls.toFixed(2)}</td>
                      <td class="num">${m.wait_s.toFixed(1)}</td>
                      <td class="num">$${m.cost.toFixed(3)}</td>
                    </tr>`
                    )
                    .join("")}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      `;
    } else {
      content = `
        <div class="grid-3">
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
