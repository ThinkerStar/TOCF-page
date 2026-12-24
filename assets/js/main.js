import { t } from "./i18n.js";
import { initMethodSandbox } from "./method_sandbox.js";
import { initTracePlayer } from "./trace_player.js";
import { initCodeExplorer } from "./code_explorer.js";
import { initResultsSection } from "./charts.js";

const state = {
  lang: localStorage.getItem("gc_lang") || "en",
  data: null,
  activeRaceIdx: 0,
  activeQuadIdx: 0,
  simFilter: "all",
  controllers: [],
};

const getLang = () => state.lang;

function openOverviewModal() {
  const modal = document.getElementById("overview-modal");
  const vid = document.getElementById("overview-modal-video");
  if (!modal || !vid) return;
  if (!vid.src && state.data) {
    vid.src = state.data.videos.overview_full.src;
    vid.poster = state.data.videos.overview_full.poster;
  }
  modal.classList.add("open");
  vid.play().catch(() => {});
}

function closeOverviewModal() {
  const modal = document.getElementById("overview-modal");
  const vid = document.getElementById("overview-modal-video");
  if (vid) vid.pause();
  if (modal) modal.classList.remove("open");
}

function openLightbox(src, caption = "") {
  const modal = document.getElementById("lightbox-modal");
  const img = document.getElementById("lightbox-img");
  const cap = document.getElementById("lightbox-cap");
  if (!modal || !img) return;
  img.src = src;
  if (cap) cap.textContent = caption;
  modal.classList.add("open");
}

function closeLightbox() {
  document.getElementById("lightbox-modal")?.classList.remove("open");
}

let videoObserver = null;
function observeAutoplayVideos() {
  if (videoObserver) videoObserver.disconnect();
  videoObserver = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        const v = entry.target;
        if (entry.isIntersecting) {
          v.play().catch(() => {});
        } else {
          v.pause();
        }
      });
    },
    { threshold: 0.2 }
  );
  document.querySelectorAll("video[data-auto]").forEach((v) => videoObserver.observe(v));
}

function applyStaticI18n() {
  const lang = state.lang;
  document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    el.textContent = t(el.dataset.i18n, lang);
  });
  document.querySelectorAll(".lang-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.lang === lang);
  });
}

function renderHero() {
  const { meta, headline_stats, videos } = state.data;
  const lang = state.lang;

  document.getElementById("venue-text").textContent = meta.venue[lang];
  const titleEl = document.getElementById("hero-title");
  if (lang === "zh") {
    titleEl.innerHTML = `一次教导，<span class="hero-title-accent">永久编译</span>`;
  } else {
    titleEl.innerHTML = `Teach Once, <span class="hero-title-accent">Compile Forever</span>`;
  }
  document.getElementById("hero-subtitle").textContent = lang === "zh" ? meta.title.sub_zh : meta.title.sub_en;

  document.getElementById("hero-authors").innerHTML = meta.authors
    .map((a) => `<span>${lang === "zh" ? a.name_zh : a.name_en}<sup>${a.affil}</sup></span>`)
    .join("");
  document.getElementById("hero-affils").innerHTML = meta.affiliations
    .map((af) => `<span><sup>${af.id}</sup> ${af[lang]}</span>`)
    .join(" · ");

  document.getElementById("stats-strip").innerHTML = headline_stats
    .map(
      (s) => `
      <div class="stat-card" data-accent="${s.accent}">
        <div class="stat-val">${s.value}</div>
        <div class="stat-label">${lang === "zh" ? s.label_zh : s.label_en}</div>
        <div class="stat-sub">${lang === "zh" ? s.sub_zh : s.sub_en}</div>
      </div>`
    )
    .join("");

  const teaser = document.getElementById("hero-teaser-video");
  if (teaser && !teaser.dataset.loaded) {
    teaser.src = videos.hero_teaser.src;
    teaser.poster = videos.hero_teaser.poster;
    teaser.dataset.loaded = "1";
  }
}

function renderRaceAndQuad() {
  const { videos } = state.data;
  const lang = state.lang;

  const raceTabs = document.getElementById("race-tabs");
  const raceVid = document.getElementById("race-video");
  const races = videos.r1_races || [videos.r1_race];
  const rItem = races[state.activeRaceIdx] || races[0];

  if (raceTabs && races.length > 1) {
    raceTabs.innerHTML = races
      .map(
        (r, i) =>
          `<button class="tab-btn ${i === state.activeRaceIdx ? "active" : ""}" data-raceidx="${i}">${lang === "zh" ? r.label_zh : r.label_en}</button>`
      )
      .join("");
    raceTabs.querySelectorAll("[data-raceidx]").forEach((btn) =>
      btn.addEventListener("click", () => {
        state.activeRaceIdx = Number(btn.dataset.raceidx);
        const next = races[state.activeRaceIdx];
        raceVid.src = next.src;
        raceVid.poster = next.poster;
        raceVid.play().catch(() => {});
        renderRaceAndQuad();
      })
    );
  }

  if (raceVid && raceVid.getAttribute("src") !== rItem.src) {
    raceVid.src = rItem.src;
    raceVid.poster = rItem.poster;
  }

  const quadTabs = document.getElementById("quad-tabs");
  const quadVid = document.getElementById("quad-video");
  const qItem = videos.r1_quads[state.activeQuadIdx] || videos.r1_quads[0];

  quadTabs.innerHTML = videos.r1_quads
    .map(
      (q, i) =>
        `<button class="tab-btn ${i === state.activeQuadIdx ? "active" : ""}" data-qidx="${i}">${lang === "zh" ? q.label_zh : q.label_en}</button>`
    )
    .join("");

  quadTabs.querySelectorAll("[data-qidx]").forEach((btn) =>
    btn.addEventListener("click", () => {
      state.activeQuadIdx = Number(btn.dataset.qidx);
      const next = videos.r1_quads[state.activeQuadIdx];
      quadVid.src = next.src;
      quadVid.poster = next.poster;
      quadVid.play().catch(() => {});
      renderRaceAndQuad();
    })
  );

  if (quadVid && quadVid.getAttribute("src") !== qItem.src) {
    quadVid.src = qItem.src;
    quadVid.poster = qItem.poster;
  }
}

function renderRealRobot() {
  const { videos, real_robot } = state.data;
  const lang = state.lang;
  const cal = real_robot.calibration;

  document.getElementById("r1-showcase").innerHTML = `
    <div class="video-card">
      <div class="video-media">
        <video controls muted loop playsinline preload="metadata" data-auto src="${videos.r1_spotlight.src}" poster="${videos.r1_spotlight.poster}"></video>
      </div>
      <div class="video-body">
        <div class="video-meta-row">
          <span class="badge badge-green">100.0% (20/20) · 0 Teacher Edits</span>
          <span class="badge badge-amber">0.59 ms Logic · 0.4% Steps</span>
        </div>
        <h4 class="video-title">${lang === "zh" ? "Task R1：高筒边缘悬停拦截 + 双腕 D405 画中画" : "Task R1: Near-Rim Hover Interception + Dual-Wrist D405 PiP"}</h4>
        <p class="video-desc">${lang === "zh" ? "布局 L3 上 A/G/E 全部失败；GuardCompile 以 0.59 ms 本地触发两次有界居中推入实现 100% 救回，仅 2 局即回本。" : "On Layout L3, A/G/E all fail; GuardCompile fires bounded bin-centering nudges locally in 0.59 ms for 100% recovery (2-episode break-even)."}</p>
      </div>
    </div>

    <div class="card" style="display:flex;flex-direction:column;justify-content:space-between;gap:14px;">
      <div>
        <div class="badge badge-blue" style="margin-bottom:8px;">${lang === "zh" ? "双臂硬件工位与 ChArUco 标定" : "Calibrated Dual-Arm Workstation"}</div>
        <h4 style="margin:0 0 8px;font-size:18px;font-weight:800;">AgileX PiPER X · 14-DoF Bimanual Stack</h4>
        <div class="grid-2" style="gap:10px;margin:12px 0;">
          <img src="./media/setup/r1_setup.webp" alt="R1 setup" style="border-radius:10px;border:1px solid var(--border-light);aspect-ratio:16/10;object-fit:cover;cursor:zoom-in;" data-zoom="./media/setup/r1_setup.webp" />
          <img src="./media/setup/r2_setup.webp" alt="R2 setup" style="border-radius:10px;border:1px solid var(--border-light);aspect-ratio:16/10;object-fit:cover;cursor:zoom-in;" data-zoom="./media/setup/r2_setup.webp" />
        </div>
      </div>
      <div class="grid-2" style="gap:10px;font-family:var(--font-mono);font-size:12px;">
        <div style="background:var(--bg-subtle);padding:10px 12px;border-radius:10px;">
          <div style="color:var(--ink-muted);">Head D435i LOO RMS</div>
          <div style="font-size:16px;font-weight:800;color:var(--blue);">${cal.head_rms_mm} mm</div>
        </div>
        <div style="background:var(--bg-subtle);padding:10px 12px;border-radius:10px;">
          <div style="color:var(--ink-muted);">Dual Wrist D405 RMS</div>
          <div style="font-size:16px;font-weight:800;color:var(--green);">${cal.left_wrist_rms_mm} / ${cal.right_wrist_rms_mm} mm</div>
        </div>
        <div style="background:var(--bg-subtle);padding:10px 12px;border-radius:10px;">
          <div style="color:var(--ink-muted);">ROS 2 Damped-IK</div>
          <div style="font-size:16px;font-weight:800;color:var(--ink-primary);">${cal.control_hz} Hz · 82 Tests</div>
        </div>
        <div style="background:var(--bg-subtle);padding:10px 12px;border-radius:10px;">
          <div style="color:var(--ink-muted);">Explore Break-Even</div>
          <div style="font-size:16px;font-weight:800;color:var(--violet);">2 eps (R1) / 3 eps (R2)</div>
        </div>
      </div>
    </div>
  `;

  document.getElementById("r2-rules-grid").innerHTML = videos.r2_rules
    .map(
      (r) => `
      <div class="video-card">
        <div class="video-media">
          <video controls muted loop playsinline preload="metadata" data-auto src="${r.src}" poster="${r.poster}"></video>
        </div>
        <div class="video-body">
          <div class="video-meta-row">
            <span class="badge badge-blue">${r.rule}</span>
            <span class="badge badge-green">0.94 ms · Tier-2</span>
          </div>
          <h4 class="video-title">${lang === "zh" ? r.title_zh : r.title_en}</h4>
          <div class="rule-chip">${lang === "zh" ? r.mapping_zh : r.mapping_en}</div>
          <p class="video-desc">${lang === "zh" ? r.desc_zh : r.desc_en}</p>
        </div>
      </div>`
    )
    .join("");

  document.getElementById("r2-extra-grid").innerHTML = videos.r2_extra
    .map(
      (x) => `
      <div class="video-card">
        <div class="video-media">
          <video controls muted loop playsinline preload="metadata" data-auto src="${x.src}" poster="${x.poster}"></video>
        </div>
        <div class="video-body">
          <span class="badge ${x.id.includes("fail") ? "badge-red" : "badge-green"}" style="align-self:flex-start;">${lang === "zh" ? x.tag_zh : x.tag_en}</span>
          <h4 class="video-title">${lang === "zh" ? x.title_zh : x.title_en}</h4>
        </div>
      </div>`
    )
    .join("");

  document.getElementById("s2r-grid").innerHTML = videos.s2r
    .map(
      (s) => `
      <div class="video-card">
        <div class="video-media">
          <video controls muted loop playsinline preload="metadata" data-auto src="${s.src}" poster="${s.poster}"></video>
        </div>
        <div class="video-body">
          <span class="badge badge-teal" style="align-self:flex-start;">Zero-Shot · L_sim → PiPER X</span>
          <h4 class="video-title">${lang === "zh" ? s.title_zh : s.title_en}</h4>
          <p class="video-desc">${lang === "zh" ? s.desc_zh : s.desc_en}</p>
        </div>
      </div>`
    )
    .join("");

  // Completed Real-Robot Mode C (GuardCompile-Local, 0 LLM) Showcase Cards
  const realCGrid = document.getElementById("real-c-grid");
  if (realCGrid && videos.real_c_videos) {
    realCGrid.innerHTML = videos.real_c_videos
      .map((item) => {
        const m = item.metrics;
        return `
        <div class="video-card mode-c-card">
          <div class="video-media">
            <video controls muted loop playsinline preload="metadata" data-auto src="${item.src}" poster="${item.poster}"></video>
          </div>
          <div class="video-body">
            <div class="video-meta-row">
              <span class="badge badge-teal">${lang === "zh" ? item.badge_zh : item.badge_en}</span>
              <span class="badge badge-blue">GuardCompile-Local (C)</span>
            </div>
            <h4 class="video-title">${lang === "zh" ? item.task_zh : item.task_en}</h4>
            <p class="video-desc">${lang === "zh" ? item.desc_zh : item.desc_en}</p>
            <div class="slot-kpi-row">
              <div class="slot-kpi"><div class="slot-kpi-lbl">SR</div><div class="slot-kpi-val" style="color:#0284c7;">${m.sr}</div></div>
              <div class="slot-kpi"><div class="slot-kpi-lbl">LLM Calls</div><div class="slot-kpi-val" style="color:#16a34a;">${m.calls}</div></div>
              <div class="slot-kpi"><div class="slot-kpi-lbl">Time</div><div class="slot-kpi-val">${m.time_s}</div></div>
              <div class="slot-kpi"><div class="slot-kpi-lbl">${m.rules ? "Rules A/B/C" : "Local Fixes"}</div><div class="slot-kpi-val">${m.rules || m.skills}</div></div>
            </div>
          </div>
        </div>`;
      })
      .join("");
  }

  document.querySelectorAll("#r1-showcase [data-zoom]").forEach((img) =>
    img.addEventListener("click", () => openLightbox(img.dataset.zoom, "Dual-Arm AgileX PiPER X Workstation"))
  );
}

function renderSimulation() {
  const { videos } = state.data;
  const lang = state.lang;
  const filterTabs = [
    { id: "all", en: "All 7 Clips", zh: "全部 7 条仿真演示" },
    { id: "main4", en: "4 Rigid-Body Tasks (n=60)", zh: "四大刚体基准 (n=60)" },
    { id: "ood", en: "Zero-Shot OOD Transfer ($0)", zh: "零样本 OOD 装箱 ($0)" },
    { id: "compare", en: "Paired Comparisons (F vs D/A)", zh: "同种子配对对比 (F vs D/A)" },
  ];

  const bar = document.getElementById("sim-filter-bar");
  bar.innerHTML = filterTabs
    .map(
      (f) =>
        `<button class="tab-btn ${f.id === state.simFilter ? "active" : ""}" data-sf="${f.id}">${f[lang]}</button>`
    )
    .join("");
  bar.querySelectorAll("[data-sf]").forEach((b) =>
    b.addEventListener("click", () => {
      state.simFilter = b.dataset.sf;
      renderSimulation();
      observeAutoplayVideos();
    })
  );

  const items =
    state.simFilter === "all"
      ? videos.sim_tasks
      : videos.sim_tasks.filter((x) => x.phase === state.simFilter);

  document.getElementById("sim-grid").innerHTML = items
    .map(
      (s) => `
      <div class="video-card video-card-dark">
        <div class="video-media">
          <video controls muted loop playsinline preload="metadata" data-auto src="${s.src}" poster="${s.poster}"></video>
        </div>
        <div class="video-body">
          <div class="video-meta-row">
            <span class="badge" style="background:rgba(59,130,246,0.22);color:#93c5fd;">${s.sr}</span>
            <span class="badge" style="background:rgba(34,197,94,0.18);color:#86efac;">${s.calls}</span>
          </div>
          <h4 class="video-title" style="color:#ffffff;">${lang === "zh" ? s.title_zh : s.title_en}</h4>
          <p class="video-desc">${lang === "zh" ? s.desc_zh : s.desc_en}</p>
        </div>
      </div>`
    )
    .join("");
}

function renderLimitationsAndBibtex() {
  const lang = state.lang;
  const lims = [
    {
      badge: "Base Perception & Ceiling",
      title_en: "Inherits Base VLA, Teacher & DINO Limits",
      title_zh: "受限于基座 VLA、教师与 DINO 检测上限",
      desc_en: "Heavy occlusion (e.g., cluttered 4-item sim sorting: 27% vs. 67% Oracle B), deformable cloth, or tasks beyond both models (0% language-only probe) cannot be solved by compilation alone.",
      desc_zh: "重度遮挡（如仿真四物体分拣 27% vs Oracle B 67%）、柔性衣物折叠或超出师生共同上限的任务无法单靠编译突破。",
    },
    {
      badge: "Quasi-Static Regime",
      title_en: "14–20 s Tier-3 Latency Targets Quasi-Static Tasks",
      title_zh: "14–20 秒 Tier-3 延迟面向准静态操作",
      desc_en: "System 0 runs in <2 ms locally, while escalated System 2 VLM reviews take 14–20 s, restricting current escalation to quasi-static manipulation.",
      desc_zh: "System 0 本地逻辑仅需 <2 ms，但升级云端 VLM 仍耗时 14–20 秒，因此当前主要面向准静态长视野操作。",
    },
    {
      badge: "Hardware Safety Scope",
      title_en: "Workspace Bounds vs. Full-Link Self-Collision",
      title_zh: "工作空间与桶沿护栏 vs 全身防自碰",
      desc_en: "Hardware guards enforce workspace and rim limits (with human G5 sign-off) without full-link self-collision checks (Rule B: 3/5 in F, 2/5 in C). API budgets limited Oracle B to n=24 (sim) / n=5–6 (real), and hardware used GPT-6.2.",
      desc_zh: "真机当前实施工作空间与桶沿硬护栏（含人工 G5 签核）而非全身防自碰（规则 B：F 组 3/5、C 组 2/5）；API 预算将 Oracle B 限制在仿真 n=24 与真机 n=5–6，真机教师采用 GPT-6.2。",
    },
    {
      badge: "Model-Agnostic Scaling",
      title_en: "Decoupled System 2/1/0 Interface Ready for Future Models",
      title_zh: "解耦 System 2/1/0 接口面向更强未来模型",
      desc_en: "Because GuardCompile reads only observations, chunks, and FK rather than policy weights, stronger future VLAs and open-VLM teachers plug in directly; future work adds cross-VLA tests & weight distillation.",
      desc_zh: "接口完全不依赖特定策略权重，仅读取观测、动作块与 FK，可直接无缝接入更强 VLA 与开源 VLM；后续将扩展跨 VLA 评测与权重蒸馏。",
    },
  ];

  document.getElementById("limitations-grid").innerHTML = lims
    .map(
      (l) => `
      <div class="card">
        <span class="badge badge-slate" style="margin-bottom:8px;">${l.badge}</span>
        <h4 style="margin:0 0 6px;font-size:15.5px;font-weight:800;">${lang === "zh" ? l.title_zh : l.title_en}</h4>
        <p style="margin:0;font-size:13.5px;color:var(--ink-secondary);line-height:1.58;">${lang === "zh" ? l.desc_zh : l.desc_en}</p>
      </div>`
    )
    .join("");

  document.getElementById("bibtex-code").textContent = state.data.meta.bibtex;
  const kwEl = document.getElementById("keywords-strip");
  if (kwEl && state.data.meta.keywords) {
    kwEl.innerHTML = state.data.meta.keywords
      .map((k) => `<span class="badge badge-blue">${k}</span>`)
      .join("");
  }
}

function refreshAll() {
  applyStaticI18n();
  renderHero();
  renderRaceAndQuad();
  renderRealRobot();
  renderSimulation();
  renderLimitationsAndBibtex();
  state.controllers.forEach((c) => c.refresh());
  observeAutoplayVideos();
}

function setupNavScrollSpy() {
  const links = Array.from(document.querySelectorAll(".nav-link"));
  const sections = links
    .map((l) => document.querySelector(l.getAttribute("href")))
    .filter(Boolean);
  const io = new IntersectionObserver(
    (entries) => {
      entries.forEach((e) => {
        if (e.isIntersecting) {
          links.forEach((l) => l.classList.toggle("active", l.getAttribute("href") === `#${e.target.id}`));
        }
      });
    },
    { rootMargin: "-35% 0px -55% 0px" }
  );
  sections.forEach((s) => io.observe(s));
}

async function boot() {
  const res = await fetch("./data/site_data.json");
  state.data = await res.json();

  document.querySelectorAll(".lang-btn").forEach((btn) =>
    btn.addEventListener("click", () => {
      state.lang = btn.dataset.lang;
      localStorage.setItem("gc_lang", state.lang);
      refreshAll();
    })
  );

  const teaser = document.getElementById("hero-teaser-video");
  document.getElementById("teaser-pause-btn")?.addEventListener("click", (e) => {
    if (!teaser) return;
    if (teaser.paused) {
      teaser.play().catch(() => {});
      e.currentTarget.textContent = "❚❚";
    } else {
      teaser.pause();
      e.currentTarget.textContent = "▶";
    }
  });
  document.getElementById("teaser-speed-btn")?.addEventListener("click", (e) => {
    if (!teaser) return;
    teaser.playbackRate = teaser.playbackRate === 1 ? 1.5 : 1;
    e.currentTarget.textContent = `${teaser.playbackRate}×`;
  });

  document.querySelectorAll("[data-open-overview]").forEach((el) => el.addEventListener("click", openOverviewModal));
  document.getElementById("overview-close")?.addEventListener("click", closeOverviewModal);
  document.getElementById("overview-modal")?.addEventListener("click", (e) => {
    if (e.target.id === "overview-modal") closeOverviewModal();
  });
  document.getElementById("lightbox-close")?.addEventListener("click", closeLightbox);
  document.getElementById("lightbox-modal")?.addEventListener("click", (e) => {
    if (e.target.id === "lightbox-modal") closeLightbox();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      closeOverviewModal();
      closeLightbox();
    }
  });

  document.getElementById("fig1-overview-img")?.addEventListener("click", () => {
    openLightbox("./media/figures/fig1_teaser_overview.webp", "Fig. 1 — Overview of GuardCompile (System 2 · 1 · 0)");
  });

  document.getElementById("copy-bibtex-btn")?.addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    try {
      await navigator.clipboard.writeText(state.data.meta.bibtex);
      btn.textContent = t("bib_copied", state.lang);
      setTimeout(() => (btn.textContent = t("bib_copy", state.lang)), 1800);
    } catch {
      btn.textContent = "Ctrl+C";
    }
  });

  state.controllers.push(
    initMethodSandbox(document.getElementById("method-sandbox-root"), getLang, openLightbox),
    initTracePlayer(document.getElementById("trace-player-root"), state.data.traces_index, getLang),
    initCodeExplorer(document.getElementById("code-explorer-root"), state.data.code_modules, state.data.l4_audit, getLang),
    initResultsSection(document.getElementById("results-root"), state.data, getLang, openLightbox)
  );

  refreshAll();
  setupNavScrollSpy();
}

boot();
