// Interactive Multi-View Segment Trace Player (real records.jsonl + Head/L-Wrist/R-Wrist WebP frames)

export function initTracePlayer(root, tracesIndex, getLang) {
  const cache = new Map();
  let activeId = tracesIndex[0]?.id;
  let framePos = 0;
  let timer = null;

  async function loadTrace(id) {
    if (cache.has(id)) return cache.get(id);
    const item = tracesIndex.find((x) => x.id === id);
    if (!item) return null;
    const res = await fetch(item.file);
    const data = await res.json();
    cache.set(id, data);
    return data;
  }

  function stopPlay() {
    if (timer) {
      clearInterval(timer);
      timer = null;
    }
  }

  async function render() {
    const lang = getLang();
    const tr = await loadTrace(activeId);
    if (!tr || !tr.segments?.length) {
      root.innerHTML = `<div class="card">No trace data available.</div>`;
      return;
    }
    framePos = Math.max(0, Math.min(framePos, tr.segments.length - 1));
    const seg = tr.segments[framePos];

    const tierColorMap = {
      fast: { bg: "rgba(34,197,94,0.18)", fg: "#86efac", border: "#22c55e" },
      tier2: { bg: "rgba(59,130,246,0.22)", fg: "#93c5fd", border: "#3b82f6" },
      tier3_ok: { bg: "rgba(245,158,11,0.2)", fg: "#fcd34d", border: "#f59e0b" },
      tier3_edit: { bg: "rgba(239,68,68,0.22)", fg: "#fca5a5", border: "#ef4444" },
    };
    const tc = tierColorMap[seg.tier] || tierColorMap.fast;

    root.innerHTML = `
      <div style="text-align:center;">
        <div class="tab-bar">
          ${tracesIndex
            .map(
              (item) => `<button class="tab-btn ${item.id === activeId ? "active" : ""}" data-tr="${item.id}">${lang === "zh" ? item.title_zh : item.title_en}</button>`
            )
            .join("")}
        </div>
      </div>

      <div class="trace-shell">
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-start;gap:12px;margin-bottom:16px;">
          <div>
            <div style="font-family:var(--font-mono);font-size:12px;color:#93c5fd;margin-bottom:4px;">
              ${tr.domain === "real" ? "AGILEX PIPER X · REAL HARDWARE LOG" : "ROBODOJO · SIMULATION LOG"}
            </div>
            <h3 style="margin:0;font-size:19px;font-weight:800;color:#ffffff;">${lang === "zh" ? tr.meta.task_zh : tr.meta.task_en}</h3>
            <p style="margin:4px 0 0;font-size:13.5px;color:#cbd5e1;">${lang === "zh" ? tr.meta.highlight_zh : tr.meta.highlight_en}</p>
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:8px;font-family:var(--font-mono);font-size:12px;">
            <span class="badge" style="background:rgba(34,197,94,0.18);color:#86efac;">${tr.success ? (lang === "zh" ? "✓ 原生成功" : "✓ NATIVE SUCCESS") : "✗ FAIL"}</span>
            <span class="badge" style="background:rgba(59,130,246,0.18);color:#93c5fd;">LLM: ${tr.total_llm_calls}</span>
            <span class="badge" style="background:rgba(245,158,11,0.18);color:#fcd34d;">SKILLS: ${tr.total_skill_uses}</span>
            <span class="badge" style="background:rgba(255,255,255,0.1);color:#e2e8f0;">${tr.wall_clock_s}s</span>
          </div>
        </div>

        <div class="trace-views">
          <div class="trace-cam-box" style="aspect-ratio:16/10;">
            ${seg.head ? `<img src="${seg.head}" alt="Head camera view" />` : `<div style="padding:40px;text-align:center;color:#64748b;">No Head Frame</div>`}
            <div class="trace-cam-tag">HEAD CAMERA · SEG ${seg.seg}/${tr.total_segments - 1}</div>
          </div>

          <div class="trace-wrist-stack">
            <div class="trace-cam-box">
              ${seg.lw ? `<img src="${seg.lw}" alt="Left wrist view" />` : `<div style="padding:24px;text-align:center;color:#64748b;">No L-Wrist</div>`}
              <div class="trace-cam-tag">LEFT WRIST</div>
            </div>
            <div class="trace-cam-box">
              ${seg.rw ? `<img src="${seg.rw}" alt="Right wrist view" />` : `<div style="padding:24px;text-align:center;color:#64748b;">No R-Wrist</div>`}
              <div class="trace-cam-tag">RIGHT WRIST</div>
            </div>
          </div>

          <div class="trace-telemetry">
            <div style="padding:8px 12px;border-radius:10px;background:${tc.bg};border:1px solid ${tc.border};color:${tc.fg};font-family:var(--font-mono);font-size:12.5px;font-weight:800;">
              ● ${seg.tier_label}
            </div>
            <div class="trace-kv"><span style="color:#94a3b8;">${lang === "zh" ? "当前段号" : "Segment"}</span><strong style="font-family:var(--font-mono);">#${seg.seg} / ${tr.total_segments - 1}</strong></div>
            <div class="trace-kv"><span style="color:#94a3b8;">${lang === "zh" ? "结果守卫" : "Outcome Guard"}</span><strong style="font-family:var(--font-mono);">${seg.guard_outcome}</strong></div>
            <div class="trace-kv"><span style="color:#94a3b8;">${lang === "zh" ? "意图守卫" : "Intent Guard"}</span><strong style="font-family:var(--font-mono);">${seg.guard_intent}</strong></div>
            <div class="trace-kv"><span style="color:#94a3b8;">${lang === "zh" ? "守卫延迟" : "Guard Latency"}</span><strong style="font-family:var(--font-mono);color:#fcd34d;">${seg.guard_ms != null ? seg.guard_ms + " ms" : "—"}</strong></div>
            <div class="trace-kv"><span style="color:#94a3b8;">${lang === "zh" ? "执行模式 / 步数" : "Mode / Steps"}</span><strong style="font-family:var(--font-mono);">${seg.mode} (${seg.steps})</strong></div>
            <div class="trace-kv"><span style="color:#94a3b8;">${lang === "zh" ? "累计 LLM / 技能" : "Cum. LLM / Skills"}</span><strong style="font-family:var(--font-mono);">${seg.llm_cum} / ${seg.skill_cum}</strong></div>
            ${
              seg.skill_id
                ? `<div style="margin-top:4px;padding:8px 10px;border-radius:8px;background:rgba(59,130,246,0.14);border:1px solid rgba(59,130,246,0.35);font-family:var(--font-mono);font-size:11.5px;color:#bfdbfe;word-break:break-all;">
                    <strong>Skill:</strong> ${seg.skill_id}
                   </div>`
                : ""
            }
          </div>
        </div>

        <div style="display:flex;justify-content:space-between;align-items:center;font-size:12px;color:#94a3b8;flex-wrap:wrap;gap:8px;">
          <span>${lang === "zh" ? "点击下方任意色块或拖动滑块逐段跳转：" : "Click any segment block or drag slider to inspect:"}</span>
          <span style="display:flex;gap:12px;font-family:var(--font-mono);">
            <span><i style="color:#22c55e;">■</i> Fast</span>
            <span><i style="color:#3b82f6;">■</i> Tier-2 Skill</span>
            <span><i style="color:#f59e0b;">■</i> Heartbeat OK</span>
            <span><i style="color:#ef4444;">■</i> Tier-3 Edit</span>
          </span>
        </div>

        <div class="trace-ribbon">
          ${tr.segments
            .map(
              (s, idx) =>
                `<div class="ribbon-seg ${idx === framePos ? "active" : ""}" data-pos="${idx}" data-tier="${s.tier}" title="Seg #${s.seg}: ${s.tier_label}"></div>`
            )
            .join("")}
        </div>

        <div class="trace-controls">
          <button class="glass-btn" id="tr-play">${timer ? (lang === "zh" ? "❚❚ 暂停" : "❚❚ Pause") : (lang === "zh" ? "▶ 自动播放" : "▶ Play")}</button>
          <button class="glass-btn" id="tr-prev">◀</button>
          <input type="range" class="trace-slider" id="tr-slider" min="0" max="${tr.segments.length - 1}" value="${framePos}" />
          <button class="glass-btn" id="tr-next">▶</button>
          <button class="glass-btn" id="tr-jump-skill" style="border-color:#3b82f6;color:#93c5fd;">
            ${lang === "zh" ? "跳至下一个 Tier-2 技能" : "Jump to Next Tier-2 Skill"}
          </button>
        </div>
      </div>
    `;

    root.querySelectorAll("[data-tr]").forEach((btn) =>
      btn.addEventListener("click", () => {
        stopPlay();
        activeId = btn.dataset.tr;
        framePos = 0;
        render();
      })
    );
    root.querySelectorAll("[data-pos]").forEach((el) =>
      el.addEventListener("click", () => {
        stopPlay();
        framePos = Number(el.dataset.pos);
        render();
      })
    );
    root.querySelector("#tr-slider")?.addEventListener("input", (e) => {
      stopPlay();
      framePos = Number(e.target.value);
      render();
    });
    root.querySelector("#tr-prev")?.addEventListener("click", () => {
      stopPlay();
      framePos = (framePos - 1 + tr.segments.length) % tr.segments.length;
      render();
    });
    root.querySelector("#tr-next")?.addEventListener("click", () => {
      stopPlay();
      framePos = (framePos + 1) % tr.segments.length;
      render();
    });
    root.querySelector("#tr-play")?.addEventListener("click", () => {
      if (timer) {
        stopPlay();
        render();
      } else {
        timer = setInterval(() => {
          framePos = (framePos + 1) % tr.segments.length;
          render();
        }, 650);
        render();
      }
    });
    root.querySelector("#tr-jump-skill")?.addEventListener("click", () => {
      stopPlay();
      const n = tr.segments.length;
      for (let off = 1; off <= n; off++) {
        const idx = (framePos + off) % n;
        if (tr.segments[idx].tier === "tier2") {
          framePos = idx;
          render();
          return;
        }
      }
    });
  }

  render();
  return { refresh: render };
}
