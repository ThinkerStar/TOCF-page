// Transparent Compiled Guard & Skill Library Explorer + Frozen robodojo.L4 11-Package & Rejections Audit Table

export function initCodeExplorer(root, modules, l4Audit, getLang) {
  let activeId = modules[0]?.id;
  let codeTab = "guard"; // "guard" | "skill"

  function render() {
    const lang = getLang();
    const mod = modules.find((m) => m.id === activeId) || modules[0];
    const isRejected = mod.status === "rejected";

    const gateLabels = [
      ["g1", "G1 Provenance"],
      ["g2", "G2 Unit Tests"],
      ["g3", "G3 Replay+Scope"],
      ["g4", "G4 Full-Val"],
      ["g5", "G5 Diff Audit"],
    ];

    const auditHtml = l4Audit?.available
      ? `
      <div style="margin-top:34px;">
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:12px;margin-bottom:14px;">
          <div>
            <h3 style="margin:0 0 4px;font-size:19px;font-weight:800;">
              ${lang === "zh" ? "冻结 robodojo.L4 全景编译审计表（11 个活跃包 · 3,829 行 · 0 人工改码）" : "Frozen robodojo.L4 Compilation Audit Ledger (11 Active Packages · 3,829 LOC · 0 Sim Manual Edits)"}
            </h3>
            <p style="margin:0;font-size:13.5px;color:var(--ink-secondary);">
              ${
                lang === "zh"
                  ? `共享感知原语仅一次性手写 ${l4Audit.shared_primitives_sim_loc} 行（仿真）/ ${l4Audit.shared_primitives_real_loc} 行（真机）；编程代理全自动合成 ${l4Audit.active_packages} 个活跃包（共 ${l4Audit.total_loc.toLocaleString()} 行，均值 ${l4Audit.mean_loc} 行、${l4Audit.mean_wall_min} 分钟/包，0 死代码、0 人工改码），并由 Gate 2 / Gate 4 干净拦下两批缺陷候选。`
                  : `Built atop a compact one-time shared sensor-primitives layer (${l4Audit.shared_primitives_sim_loc} sim / ${l4Audit.shared_primitives_real_loc} real LOC), the coding agent synthesized ${l4Audit.active_packages} active packages (${l4Audit.total_loc.toLocaleString()} LOC; mean ${l4Audit.mean_loc} LOC & ${l4Audit.mean_wall_min} min/pkg, 0 dead code, 0 manual edits), while Gates 2 & 4 cleanly blocked two flawed candidates.`
              }
            </p>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <span class="badge badge-blue">22 Guards · 11 Skills</span>
            <span class="badge badge-green">${lang === "zh" ? "仿真人工改码 = 0" : "Sim Manual Edits = 0"}</span>
          </div>
        </div>
        <div class="table-wrap">
          <table class="pub-table">
            <thead>
              <tr>
                <th>${lang === "zh" ? "阶段" : "Stage"}</th>
                <th>${lang === "zh" ? "编译包 / 候选簇" : "Compiled Package / Candidate"}</th>
                <th>${lang === "zh" ? "目标任务 / 失效类型" : "Target Task / Failure Type"}</th>
                <th class="num">LOC</th>
                <th class="num">${lang === "zh" ? "耗时(分)" : "Time (m)"}</th>
                <th>G1–G5</th>
                <th>${lang === "zh" ? "五门判决" : "Gate Verdict"}</th>
              </tr>
            </thead>
            <tbody>
              ${l4Audit.rows
                .map(
                  (r) => `
                <tr class="${r.accepted ? "" : "row-rejected"}">
                  <td style="font-family:var(--font-mono);font-size:12px;font-weight:800;color:${r.accepted ? "var(--blue)" : "var(--red)"};">${r.stage}</td>
                  <td style="font-family:var(--font-mono);font-size:12px;font-weight:700;">${r.cluster_id}</td>
                  <td>${r.task_id} <span style="color:var(--ink-muted);">· ${r.failure_type}</span></td>
                  <td class="num">${r.loc ?? "—"}</td>
                  <td class="num">${r.wall_time_min ?? "—"}</td>
                  <td style="font-family:var(--font-mono);font-size:11.5px;">
                    ${["g1", "g2", "g3", "g4", "g5"]
                      .map((k) => `<span style="color:${r[k] ? "var(--green)" : "var(--red)"};">${r[k] ? "✓" : "✗"}</span>`)
                      .join(" ")}
                  </td>
                  <td title="${lang === "zh" ? r.note_zh : r.note_en}">
                    ${
                      r.accepted
                        ? `<span class="badge badge-green">${lang === "zh" ? "✓ 准入 L4" : "✓ ADMITTED"}</span>`
                        : `<span class="badge badge-red">${lang === "zh" ? `✗ ${r.rejected_gate} 拦截` : `✗ BLOCKED (${r.rejected_gate})`}</span>`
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
