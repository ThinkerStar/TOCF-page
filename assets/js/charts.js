// Zero-CDN Crisp Interactive SVG Publication Charts + Complete Tables (synced to final RA-L L4 + Real Mode C placeholder)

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
  grid += `<text x="${padL + cw / 2}" y="${H - 5}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#334155">${lang === "zh" ? "平均每局 LLM 教师调用次数 ↓" : "Mean LLM Teacher Calls / Episode ↓"}</text>`;

  const ob = sim.oracle_subset.B;
  const yCeil = yOf(ob.sr);
  grid += `<line x1="${padL}" y1="${yCeil}" x2="${W - padR}" y2="${yCeil}" stroke="#64748b" stroke-width="1.3" stroke-dasharray="5 4"/>`;
  grid += `<text x="${W - padR - 4}" y="${yCeil - 6}" text-anchor="end" font-size="10.5" fill="#475569" font-style="italic">Oracle B* Ceiling (${ob.sr}%, n=24)</text>`;

  // Savings arrow F vs B
  grid += `<line x1="${xOf(7.8)}" y1="${yOf(77.5)}" x2="${xOf(43.5)}" y2="${yOf(77.5)}" stroke="#228652" stroke-width="2"/>`;
  grid += `<text x="${xOf(25.6)}" y="${yOf(79.2)}" text-anchor="middle" font-size="11" font-weight="800" fill="#228652">−85.5% Calls · 14.9× Less Wait (vs. B)</text>`;

  const colorMap = { A: "#64748b", "G+": "#a855f7", G: "#8b5cf6", E: "#eab308", C: "#14b8a6", D: "#f97316", F: "#245fa0", B: "#0f172a" };
  const allPts = [...sim.main_table, ob];
  let pts = "";
  allPts.forEach((m) => {
    const x = xOf(m.calls), y = yOf(m.sr);
    const col = colorMap[m.grp] || "#245fa0";
    const r = m.ours ? 9 : m.oracle ? 7.5 : 5.8;
    const tip = `<strong>${m.grp} · ${lang === "zh" ? m.name_zh : m.name_en}</strong><br/>Native SR: ${m.sr}% (${m.wins}/${m.n}) · Score: ${m.score}<br/>Calls/ep: ${m.calls} · Wait: ${m.wait_s}s · Cost: $${m.cost.toFixed(3)}`;
    pts += `<circle cx="${x}" cy="${y}" r="${r}" fill="${col}" stroke="#ffffff" stroke-width="2" data-tip="${tip.replace(/"/g, "&quot;")}"/>`;
    const offsets = {
      A: [9, 4], C: [9, -9], G: [9, 13], E: [-14, -10], D: [10, -8], "G+": [9, 5], F: [12, -8], B: [-28, 17],
    };
    const [dx, dy] = offsets[m.grp] || [8, -8];
    pts += `<text x="${x + dx}" y="${y + dy}" font-size="${m.ours ? "12" : "10.8"}" font-weight="${m.ours ? "800" : "700"}" fill="${col}">${m.grp}${m.ours ? " (Ours · 58.3%)" : m.oracle ? "*" : ""}</text>`;
  });

  return `
    <div class="chart-card">
      <h4 class="chart-title">${lang === "zh" ? "四任务仿真成本–成功率前沿（n=60/组 · *Oracle B n=24）" : "Four-Task Simulation Frontier (n=60/method · *Oracle B n=24)"}</h4>
      <p class="chart-sub">${lang === "zh" ? "GuardCompile F (L4) 达 58.3%（6.03 调用 / $0.15），全面领先 5 项基线 +13.3–23.3 pp" : "GuardCompile F (L4) reaches 58.3% (6.03 calls / $0.15), beating all non-oracle baselines by +13.3–23.3 pp"}</p>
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
    const isPending = d1.pending;

    if (isOurs) {
      bars += `<rect x="${cx - barW - 6}" y="${padT - 6}" width="${barW * 2 + 12}" height="${ch + 10}" rx="8" fill="#eef5fd" stroke="#93c5fd" stroke-width="1.2"/>`;
    }

    if (isPending) {
      // Clean dashed reserved placeholder column for Real-Robot Mode C!
      const tipC = lang === "zh"
        ? "<strong>真机模式 C（预留待补测）</strong><br/>零 LLM 独立运行冻结库 L_r3 / L_c3（不开启 K=8 心跳）<br/>Calls: 0.00 · SR/耗时待补跑后填入"
        : "<strong>Real Mode C · Reserved Slot (Pending)</strong><br/>Standalone 0-LLM execution of L_r3 / L_c3 without K=8 heartbeat<br/>Calls: 0.00 · SR & time pending hardware run";
      bars += `<rect x="${cx - barW - 4}" y="${padT + 14}" width="${barW * 2 + 8}" height="${ch - 14}" rx="6" fill="#f1f5f9" stroke="#0ea5e9" stroke-width="1.6" stroke-dasharray="5 4" data-tip="${tipC.replace(/"/g, "&quot;")}"/>`;
      bars += `<text x="${cx}" y="${padT + ch / 2 - 4}" text-anchor="middle" font-size="10.5" font-weight="800" fill="#0284c7" font-family="var(--font-mono)">TBD</text>`;
      bars += `<text x="${cx}" y="${padT + ch / 2 + 12}" text-anchor="middle" font-size="9.5" fill="#64748b">${lang === "zh" ? "待补测" : "Pending"}</text>`;
    } else {
      const y1 = yOf(d1.sr);
      const tip1 = `<strong>Task R1 · ${lang === "zh" ? d1.name_zh : d1.name_en}</strong><br/>SR: ${d1.sr.toFixed(1)}% (${d1.count})<br/>95% CI: [${d1.ci[0]}, ${d1.ci[1]}]<br/>Calls: ${d1.calls} · Time: ${d1.time_s}s`;
      bars += `<rect x="${x1}" y="${y1}" width="${barW}" height="${yOf(0) - y1}" rx="4" fill="#245fa0" data-tip="${tip1.replace(/"/g, "&quot;")}"/>`;
      bars += `<line x1="${x1 + barW / 2}" y1="${yOf(d1.ci[1])}" x2="${x1 + barW / 2}" y2="${yOf(d1.ci[0])}" stroke="#0f172a" stroke-width="1.3"/>`;
      bars += `<text x="${x1 + barW / 2}" y="${y1 - 5}" text-anchor="middle" font-size="10" font-weight="700" fill="#245fa0">${Math.round(d1.sr)}%</text>`;

      const y2 = yOf(d2.sr);
      const tip2 = `<strong>Task R2 · ${lang === "zh" ? d2.name_zh : d2.name_en}</strong><br/>SR: ${d2.sr.toFixed(1)}% (${d2.count}) · Rules A/B/C: ${d2.rules}<br/>95% CI: [${d2.ci[0]}, ${d2.ci[1]}]<br/>Calls: ${d2.calls} · Time: ${d2.time_s}s`;
      bars += `<rect x="${x2}" y="${y2}" width="${barW}" height="${yOf(0) - y2}" rx="4" fill="#cc6618" data-tip="${tip2.replace(/"/g, "&quot;")}"/>`;
      bars += `<line x1="${x2 + barW / 2}" y1="${yOf(d2.ci[1])}" x2="${x2 + barW / 2}" y2="${yOf(d2.ci[0])}" stroke="#0f172a" stroke-width="1.3"/>`;
      bars += `<text x="${x2 + barW / 2}" y="${y2 - 5}" text-anchor="middle" font-size="10" font-weight="700" fill="#cc6618">${Math.round(d2.sr)}%</text>`;
    }

    bars += `<text x="${cx}" y="${H - 34}" text-anchor="middle" font-size="12" font-weight="${isOurs || isPending ? "800" : "700"}" fill="${isOurs ? "#245fa0" : isPending ? "#0284c7" : "#0f172a"}">${g}</text>`;
    const shortLbl = { A: "π0.5", G: "LVM", E: "Per.", S2R: "S2R", C: "0-LLM", F: "Ours", B: "Oracle" }[g];
    bars += `<text x="${cx}" y="${H - 18}" text-anchor="middle" font-size="10" fill="#64748b">${shortLbl}</text>`;
  });

  return `
    <div class="chart-card">
      <h4 class="chart-title">${lang === "zh" ? "真机双任务配对盲测（176 局 · 含真机 C 留空位）" : "Physical Dual-Arm Benchmark (176 Blind Trials · Mode C Reserved)"}</h4>
      <p class="chart-sub">${lang === "zh" ? "合并 35 局严格配对零败场（p<0.001）；虚线框为待补测零 LLM 真机模式 C 预留位" : "Zero paired losses over 35 trials (p<0.001); dashed slot reserved for upcoming 0-LLM Mode C"}</p>
      <div style="display:flex;gap:14px;font-size:12px;margin-bottom:8px;flex-wrap:wrap;">
        <span><i style="color:#245fa0;">■</i> Task R1 (Bin-Drop)</span>
        <span><i style="color:#cc6618;">■</i> Task R2 (3-Rule Sort)</span>
        <span><i style="color:#0ea5e9;">▢</i> ${lang === "zh" ? "Mode C（留空待测）" : "Mode C (Reserved)"}</span>
      </div>
      <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;">${grid}${bars}</svg>
      <div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:8px;">
        ${real.pooled_mcnemar.map((m) => `<span class="badge badge-green">F vs ${m.vs}: ${m.record} (p=${m.p})</span>`).join("")}
      </div>
    </div>
  `;
}

function renderAlignedAblationsChart(sim, lang) {
  const W = 540, H = 290, padL = 166, padR = 112, padT = 22, padB = 34;
  const cw = W - padL - padR, ch = H - padT - padB;
  const rowH = ch / sim.ablations.length;
  const xZero = padL + cw;
  const scale = cw / 22; // -22 pp to 0

  let rows = `<line x1="${xZero}" y1="${padT}" x2="${xZero}" y2="${H - padB}" stroke="#0f172a" stroke-width="1.5"/>`;
  for (const xv of [-20, -15, -10, -5, 0]) {
    const x = xZero + xv * scale;
    rows += `<line x1="${x}" y1="${padT}" x2="${x}" y2="${H - padB}" stroke="#e2e8f0" stroke-dasharray="3 3"/>`;
    rows += `<text x="${x}" y="${H - 12}" text-anchor="middle" font-size="11" fill="#64748b" font-family="var(--font-mono)">${xv} pp</text>`;
  }

  sim.ablations.forEach((ab, i) => {
    const y = padT + i * rowH + 6;
    const bh = rowH - 12;
    const wSr = Math.abs(ab.delta_sr) * scale;
    const col = ab.delta_sr <= -19 ? "#bc3434" : ab.delta_sr <= -14 ? "#cc6618" : "#167c8a";
    const tip = `<strong>${lang === "zh" ? ab.label_zh : ab.label_en}</strong><br/>SR: ${ab.sr}% (Δ${ab.delta_sr} pp) · ΔScore: ${ab.delta_score}<br/>Calls: ${ab.calls} · Wait: ${ab.wait_s}s · Cost: $${ab.cost.toFixed(3)}<br/>Paired vs F: ${ab.wl_p}`;
    rows += `<text x="${padL - 10}" y="${y + bh / 2 + 4}" text-anchor="end" font-size="11.2" font-weight="700" fill="#0f172a">${lang === "zh" ? ab.label_zh : ab.label_en}</text>`;
    rows += `<rect x="${xZero - wSr}" y="${y}" width="${wSr}" height="${bh}" rx="4" fill="${col}" data-tip="${tip.replace(/"/g, "&quot;")}"/>`;
    rows += `<text x="${xZero + 7}" y="${y + bh / 2 + 4}" font-size="11" font-weight="800" fill="${col}">${ab.delta_sr.toFixed(1)} pp</text>`;
  });

  return `
    <div class="chart-card">
      <h4 class="chart-title">${lang === "zh" ? "四任务对齐核心组件消融（n=60/变体 · 共 360 局 GPT-6.3）" : "Aligned Four-Task Component Ablations (n=60/variant · 360 Episodes)"}</h4>
      <p class="chart-sub">${lang === "zh" ? "移除 Tier-2 技能暴跌 −20.0 pp (p=0.0018) 且等待 +32%，力证增益来自编译技能而非心跳" : "Removing Tier-2 skills causes the largest drop: −20.0 pp (p=0.0018) & +32% wait — proving compiled skills drive the gain"}</p>
      <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;">${rows}</svg>
    </div>
  `;
}

function renderAmortizationAndLatency(sim, lat, lang) {
  const am = sim.amortization;
  const ood = sim.ood_transfer;
  const simB = lat.sim_bench || {};

  const latItems = [
    { label_en: "System 0 Guard Logic (Real R1 / R2)", label_zh: "System 0 守卫逻辑（真机 R1 / R2）", ms: 0.77, txt: "0.59–0.94 ms", color: "#228652" },
    { label_en: "System 0 Guard Logic (Sim L4 · 22 guards)", label_zh: "System 0 守卫逻辑（仿真 L4 · 22 守卫）", ms: lat.sim_guard_l4_ms, txt: "1.36 ms", color: "#167c8a" },
    { label_en: "Hardware Parallel Boundary (π0.5 ∥ DINO)", label_zh: "真机并发边界总延迟（π0.5 ∥ DINO）", ms: lat.real_parallel_ms, txt: "~167 ms (<2 ms overhead)", color: "#245fa0" },
    { label_en: "Sim Parallel Boundary (π0.5 ∥ 3-Cam DINO)", label_zh: "仿真并发边界总延迟（π0.5 ∥ 三路 DINO）", ms: simB.parallel_total_ms?.mean || 332.3, txt: "332.3 ms (vs 442.6 serial)", color: "#6a3ea5" },
    { label_en: "System 2 VLM Teacher Review", label_zh: "System 2 VLM 大模型单次审核", ms: 17000, txt: "14–20 s (~50–60× slower)", color: "#bc3434" },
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
        <h4 class="chart-title">${lang === "zh" ? "延迟拆解 + 离线编译成本摊销与 OOD 迁移" : "Latency Breakdown, Offline Cost Amortization & Zero-Shot OOD"}</h4>
        <p class="chart-sub">${lang === "zh" ? "实测并行边界耗时（对数尺度）+ 对比逐段教师 B 的回本局数" : "Measured parallel latency (log scale) + exact break-even episodes vs. continuous review B"}</p>
        ${latBars}
      </div>
      <div class="grid-3" style="gap:8px;font-family:var(--font-mono);">
        <div style="background:var(--green-soft);border:1px solid #bbf7d0;padding:9px 10px;border-radius:10px;">
          <div style="font-size:10px;color:var(--green);font-weight:700;">REAL BREAK-EVEN</div>
          <div style="font-size:16px;font-weight:900;color:var(--green);">${am.real_r1_breakeven_eps} / ${am.real_r2_breakeven_eps} eps</div>
          <div style="font-size:10.5px;color:var(--ink-secondary);">R1 (102c) / R2 (159c)</div>
        </div>
        <div style="background:var(--blue-soft);border:1px solid #bfdbfe;padding:9px 10px;border-radius:10px;">
          <div style="font-size:10px;color:var(--blue);font-weight:700;">SIM BREAK-EVEN</div>
          <div style="font-size:16px;font-weight:900;color:var(--blue);">~10 / ~77 eps</div>
          <div style="font-size:10.5px;color:var(--ink-secondary);">2.6h synth / 2,952c</div>
        </div>
        <div style="background:var(--teal-soft);border:1px solid #99f6e4;padding:9px 10px;border-radius:10px;">
          <div style="font-size:10px;color:var(--teal);font-weight:700;">OOD PACK BOX ($0)</div>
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
      { id: "charts", label: lang === "zh" ? "交互式图表" : "Interactive Charts" },
      { id: "tables", label: lang === "zh" ? "出版级完整数据表（含真机 C 留空）" : "Publication Tables (w/ Real Mode C Slot)" },
      { id: "figs", label: lang === "zh" ? "论文高清原图（图 1–5）" : "Paper Figures (Fig. 1–5)" },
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
      const ob = data.simulation.oracle_subset.B;
      const of24 = data.simulation.oracle_subset.F;
      content = `
        <div style="display:flex;flex-direction:column;gap:30px;">
          <!-- Table I: Main 4-Task Simulation -->
          <div>
            <h3 style="margin:0 0 8px;font-size:18px;font-weight:800;">
              ${lang === "zh" ? "表 I · RoboDojo 四任务统一基准（n=60/组；底部为 n=24 Oracle B 配对子集）" : "Table I · Four-Task RoboDojo Benchmark on Frozen D_eval (n=60/method; Bottom: n=24 Oracle B Subset)"}
            </h3>
            <p style="margin:0 0 10px;font-size:13px;color:var(--ink-muted);">
              ${lang === "zh" ? "全带 LLM 基线（B/D/E/G+/F）共用完全相同的有状态 GPT-6.3 Astra (medium)；右列为配对胜负与统一双侧精确 McNemar p 值。" : "All LLM-assisted methods (B, D, E, G+, F) share the identical stateful GPT-6.3 Astra (medium) teacher; right column reports paired W–L & exact two-sided McNemar p."}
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
                    <th class="num">Wait (s)</th>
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
                    <td style="font-family:var(--font-mono);font-weight:800;">F*</td>
                    <td>${lang === "zh" ? "GuardCompile 3-Tier（n=24 配对子集）" : "GuardCompile 3-Tier (n=24 paired subset)"}</td>
                    <td class="num"><strong>${of24.sr.toFixed(1)} (${of24.wins}/24)</strong></td>
                    <td class="num">${of24.score.toFixed(1)}</td>
                    <td class="num">6/6 · 2/6 · 3/6 · 3/6</td>
                    <td class="num"><strong>${of24.calls.toFixed(2)} (−${of24.calls_saved_pct}%)</strong></td>
                    <td class="num">8.04</td>
                    <td class="num"><strong>${of24.wait_s.toFixed(1)} (${of24.wait_speedup_x}×)</strong></td>
                    <td class="num">$${of24.cost.toFixed(3)}</td>
                    <td class="num">vs B</td>
                  </tr>
                  <tr>
                    <td style="font-family:var(--font-mono);font-weight:800;">B*</td>
                    <td>${lang === "zh" ? ob.name_zh : ob.name_en}</td>
                    <td class="num">${ob.sr.toFixed(1)} (${ob.wins}/24)</td>
                    <td class="num">${ob.score.toFixed(1)}</td>
                    <td class="num">${ob.tasks_counts.join(" · ")}</td>
                    <td class="num">${ob.calls.toFixed(2)}</td>
                    <td class="num">0.00</td>
                    <td class="num">${ob.wait_s.toFixed(1)}</td>
                    <td class="num">$${ob.cost.toFixed(3)}</td>
                    <td class="num">Oracle</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- Table II: Guard Fidelity L0 -> L4 -->
          <div>
            <h3 style="margin:0 0 8px;font-size:18px;font-weight:800;">
              ${lang === "zh" ? "表 II · 守卫保真度 L0→L4 只读回放（1,076 条未见 Oracle B 段）" : "Table II · Read-Only Guard Fidelity (L0→L4 across 1,076 Unseen Oracle B Segments)"}
            </h3>
            <div class="table-wrap">
              <table class="pub-table">
                <thead>
                  <tr>
                    <th>${lang === "zh" ? "库版本 / 守卫家族" : "Library / Guard Family"}</th>
                    <th class="num">Recall ↑</th>
                    <th class="num">Precision ↑</th>
                    <th class="num">FAR ↓</th>
                    <th class="num">Pre-Irrec. ↑</th>
                    <th class="num">Delay (Mean/Med)</th>
                    <th class="num">Logic (ms) ↓</th>
                  </tr>
                </thead>
                <tbody>
                  ${data.simulation.guard_fidelity
                    .map(
                      (g) => `
                    <tr class="${g.ours ? "row-ours" : ""}">
                      <td>${lang === "zh" ? g.label_zh : g.label_en}</td>
                      <td class="num">${g.rec.toFixed(1)}%</td>
                      <td class="num">${g.prec.toFixed(1)}%</td>
                      <td class="num">${g.far.toFixed(2)}%</td>
                      <td class="num">${g.pre_irrec != null ? g.pre_irrec.toFixed(1) + "%" : "—"}</td>
                      <td class="num">${g.delay}</td>
                      <td class="num">${g.lat_ms.toFixed(2)}</td>
                    </tr>`
                    )
                    .join("")}
                </tbody>
              </table>
            </div>
          </div>

          <!-- Table III: Real Robot WITH RESERVED MODE C ROW -->
          <div>
            <h3 style="margin:0 0 8px;font-size:18px;font-weight:800;">
              ${lang === "zh" ? "表 III · 双臂 AgileX PiPER X 真机配对盲测（176 局，0 人工介入；C 行为待补测预留位）" : "Table III · Physical Dual-Arm AgileX PiPER X Results (176 Paired Blind Trials; Row C Reserved)"}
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
                      if (r1.pending) {
                        return `
                        <tr class="row-pending">
                          <td style="font-family:var(--font-mono);font-weight:800;color:#0284c7;">C</td>
                          <td><strong>${lang === "zh" ? r1.name_zh : r1.name_en}</strong></td>
                          <td class="num">— (TBD/20)</td>
                          <td class="num">0.00</td>
                          <td class="num">—</td>
                          <td class="num">—</td>
                          <td class="num">— (TBD/15)</td>
                          <td class="num">— / — / —</td>
                          <td class="num">0.00</td>
                          <td class="num">—</td>
                          <td class="num">—</td>
                        </tr>`;
                      }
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
