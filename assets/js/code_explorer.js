// Transparent Compiled Guard & Skill Library Explorer + Autonomous v6 5-Gate Audit Table

export function initCodeExplorer(root, modules, v6Audit, getLang) {
  let activeId = modules[0]?.id;
  let codeTab = "guard"; // "guard" | "skill"

  function render() {
    const lang = getLang();
    const mod = modules.find((m) => m.id === activeId) || modules[0];
    const isRejected = mod.status === "rejected";

    const gateLabels = [
      ["g1", "G1 Provenance"],
      ["g2", "G2 Unit Tests"],
      ["g3", "G3 Replay FAR"],
      ["g4", "G4 Mini-Val"],
      ["g5", "G5 Diff Audit"],
    ];

    const auditHtml = v6Audit?.available
      ? `
      <div style="margin-top:34px;">
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:12px;margin-bottom:14px;">
          <div>
            <h3 style="margin:0 0 4px;font-size:19px;font-weight:800;">
              ${lang === "zh" ? "仿真 v6 全自治编译审计日志（全程 0 人工改码）" : "Autonomous v6 Compilation Audit Log (0 Human Code Edits in Simulation)"}
            </h3>
            <p style="margin:0;font-size:13.5px;color:var(--ink-secondary);">
              ${
                lang === "zh"
                  ? `在 ${v6Audit.records_evaluated.toLocaleString()} 条隔离验证段上审计 ${v6Audit.total_candidates} 个自动编译候选：${v6Audit.admitted_count} 个准入、${v6Audit.rejected_count} 个被 Gate 2 拦截；结果守卫召回率 ${v6Audit.outcome_recall_before_pct}% → ${v6Audit.outcome_recall_after_pct}%，意图守卫召回率 ${v6Audit.intent_recall_before_pct}% → ${v6Audit.intent_recall_after_pct}%。`
                  : `Audited ${v6Audit.total_candidates} autonomous candidates over ${v6Audit.records_evaluated.toLocaleString()} held-out validation segments: ${v6Audit.admitted_count} admitted, ${v6Audit.rejected_count} blocked by Gate 2; Outcome recall ${v6Audit.outcome_recall_before_pct}% → ${v6Audit.outcome_recall_after_pct}%, Intent recall ${v6Audit.intent_recall_before_pct}% → ${v6Audit.intent_recall_after_pct}%.`
              }
            </p>
          </div>
          <div class="badge badge-green">${lang === "zh" ? "人工改码数 = 0" : "Human Code Edits = 0"}</div>
        </div>
        <div class="table-wrap">
          <table class="pub-table">
            <thead>
              <tr>
                <th>${lang === "zh" ? "候选簇" : "Candidate Cluster"}</th>
                <th>${lang === "zh" ? "任务 / 失效类型" : "Task / Failure Type"}</th>
                <th class="num">${lang === "zh" ? "支持/可信" : "Supp / Trust"}</th>
                <th class="num">LOC</th>
                <th class="num">${lang === "zh" ? "耗时(分)" : "Time (m)"}</th>
                <th>G1 / G2 / G3</th>
                <th>${lang === "zh" ? "五门判决" : "Verdict"}</th>
              </tr>
            </thead>
            <tbody>
              ${v6Audit.rows
                .map(
                  (r) => `
                <tr class="${r.accepted ? "" : "row-rejected"}">
                  <td style="font-family:var(--font-mono);font-size:12.5px;font-weight:700;">${r.cluster_id}</td>
                  <td>${r.task_id} <span style="color:var(--ink-muted);">· ${r.failure_type}</span></td>
                  <td class="num">${r.support} / ${r.trusted_support}</td>
                  <td class="num">${r.loc ?? "—"}</td>
                  <td class="num">${r.wall_time_min}</td>
                  <td style="font-family:var(--font-mono);font-size:12px;">
                    <span style="color:${r.g1 ? "var(--green)" : "var(--red)"};">${r.g1 ? "✓" : "✗"}</span> /
                    <span style="color:${r.g2 ? "var(--green)" : "var(--red)"};">${r.g2 ? "✓" : "✗"}</span> /
                    <span style="color:${r.g3 ? "var(--green)" : "var(--red)"};">${r.g3 ? "✓" : "✗"}</span>
                  </td>
                  <td>
                    ${
                      r.accepted
                        ? `<span class="badge badge-green">${lang === "zh" ? "✓ 准入" : "✓ ADMITTED"}</span>`
                        : `<span class="badge badge-red">${lang === "zh" ? `✗ ${r.rejected_gate} 拒收` : `✗ BLOCKED (${r.rejected_gate})`}</span>`
                    }
                  </td>
                </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>`
      : "";

    root.innerHTML = `
      <div class="code-explorer">
        <div class="code-sidebar">
          ${modules
            .map(
              (m) => `
            <button class="code-item ${m.id === activeId ? "active" : ""}" data-mod="${m.id}" data-status="${m.status}">
              <div class="badge ${m.status === "rejected" ? "badge-red" : "badge-blue"}" style="margin-bottom:6px;font-size:10.5px;">
                ${m.badge[lang]}
              </div>
              <div style="font-size:14px;font-weight:800;color:var(--ink-primary);line-height:1.35;">${m.title[lang]}</div>
              <div style="font-size:12px;color:var(--ink-muted);margin-top:4px;font-family:var(--font-mono);">${m.metrics.latency_ms} ms · ${m.metrics.local_rate}</div>
            </button>`
            )
            .join("")}
        </div>

        <div class="code-panel">
          <div class="code-panel-head">
            <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;">
              <div>
                <div style="font-family:var(--font-mono);font-size:11.5px;color:${isRejected ? "#fca5a5" : "#93c5fd"};font-weight:700;">
                  ${mod.human_policy[lang]}
                </div>
                <h4 style="margin:4px 0 0;font-size:17px;font-weight:800;color:#ffffff;">${mod.title[lang]}</h4>
                <p style="margin:4px 0 0;font-size:13px;color:#cbd5e1;">${mod.subtitle[lang]}</p>
              </div>
              <div style="display:flex;gap:6px;">
                <button class="glass-btn" data-ctab="guard" style="${codeTab === "guard" ? "background:var(--blue);border-color:#60a5fa;" : ""}">
                  ${lang === "zh" ? "守卫源码 (Guard)" : "Guard Code"} · ${mod.guard_filename}
                </button>
                <button class="glass-btn" data-ctab="skill" style="${codeTab === "skill" ? "background:var(--blue);border-color:#60a5fa;" : ""}">
                  ${lang === "zh" ? "修复技能 (Skill)" : "Skill Code"} · ${mod.skill_filename}
                </button>
              </div>
            </div>

            <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;">
              <div class="gate-strip">
                ${gateLabels
                  .map(([gk, gl]) => {
                    const ok = mod.gates[gk];
                    return `<span class="gate-pill ${ok ? "gate-pass" : "gate-fail"}">${ok ? "✓" : "✗"} ${gl}</span>`;
                  })
                  .join("")}
              </div>
              <div style="font-family:var(--font-mono);font-size:11.5px;color:#94a3b8;">
                ${mod.metrics.bounds} · ${codeTab === "guard" ? mod.guard_loc : mod.skill_loc} LOC
              </div>
            </div>
          </div>

          <pre class="code-pre"><code>${codeTab === "guard" ? mod.guard_html : mod.skill_html}</code></pre>
        </div>
      </div>
      ${auditHtml}
    `;

    root.querySelectorAll("[data-mod]").forEach((btn) =>
      btn.addEventListener("click", () => {
        activeId = btn.dataset.mod;
        render();
      })
    );
    root.querySelectorAll("[data-ctab]").forEach((btn) =>
      btn.addEventListener("click", () => {
        codeTab = btn.dataset.ctab;
        render();
      })
    );
  }

  render();
  return { refresh: render };
}
