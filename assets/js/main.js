import { t } from "./i18n.js";
import { initMethodSandbox } from "./method_sandbox.js";
import { initTracePlayer } from "./trace_player.js";
import { initCodeExplorer } from "./code_explorer.js";
import { initResultsSection } from "./charts.js";

const state = {
  lang: localStorage.getItem("tocf_lang") || localStorage.getItem("gc_lang") || "en",
  data: null,
  activeRaceIdx: 0,
  activeQuadIdx: 0,
  simFilter: "all",
  controllers: [],
};

const getLang = () => state.lang;

function updateTeaserMuteButton() {
  const btn = document.getElementById("teaser-mute-btn");
  const teaser = document.getElementById("hero-teaser-video");
  if (!btn || !teaser) return;
  const muted = teaser.muted;
  const icon = muted ? "🔇" : "🔊";
  const key = muted ? "teaser_sound_off" : "teaser_sound_on";
  btn.innerHTML = `${icon} <span data-i18n="${key}">${t(key, state.lang)}</span>`;
  btn.style.borderColor = muted ? "rgba(255, 255, 255, 0.22)" : "#86efac";
  btn.style.background = muted ? "rgba(11, 17, 32, 0.78)" : "rgba(22, 163, 74, 0.88)";
}

function openOverviewModal() {
  const modal = document.getElementById("overview-modal");
  const vid = document.getElementById("overview-modal-video");
  if (!modal || !vid) return;
  // Pause teaser audio so two tracks never overlap
  const teaser = document.getElementById("hero-teaser-video");
  if (teaser && !teaser.muted) {
    teaser.muted = true;
    updateTeaserMuteButton();
  }
  if (!vid.src && state.data) {
    vid.src = state.data.videos.overview_full.src;
    vid.poster = state.data.videos.overview_full.poster;
  }
  modal.classList.add("open");
  vid.muted = false;
  vid.volume = 0.78;
  vid.play().catch(() => {
    vid.muted = true;
    vid.play().catch(() => {});
  });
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
          <span class="badge badge-green">100% (20/20) · 0 Teacher Edits</span>
          <span class="badge badge-amber">0.59 ms Logic · 0.4% Steps</span>
        </div>
        <h4 class="video-title">${lang === "zh" ? "任务 R1：瓶口卡边本地推入 + 双腕相机视角" : "Task R1: Local Bin-Nudge Fix + Dual-Wrist Views"}</h4>
        <p class="video-desc">${lang === "zh" ? "在布局 L3 上，A、G、E 三个基线全失手了；TOCF 在 0.59 毫秒内认出瓶口悬在桶沿边上，本地轻推两下直接投进，探索期调用 2 局回本。" : "On Layout L3, baselines A, G, and E all fail. TOCF spots the near-rim hover in 0.59 ms and nudges the bottle in locally (2-episode payback)."}</p>
      </div>
    </div>

    <div class="card" style="display:flex;flex-direction:column;justify-content:space-between;gap:14px;">
      <div>
        <div class="badge badge-blue" style="margin-bottom:8px;">${lang === "zh" ? "双臂硬件工位与相机标定" : "Calibrated Dual-Arm Bench"}</div>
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

  // Completed Real-Robot Mode C (TOCF-Local, 0 LLM) Showcase Cards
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
              <span class="badge badge-blue">TOCF-Local (C)</span>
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
    { id: "all", en: "All 7 Clips", zh: "全部 7 段视频" },
    { id: "main4", en: "4 Simulation Tasks (60 runs)", zh: "四个仿真任务（每组 60 局）" },
    { id: "ood", en: "Unseen Box Packing ($0)", zh: "未见过的装箱任务 ($0)" },
    { id: "compare", en: "Side-by-Side (F vs D / A)", zh: "同种子对比（F 对 D / A）" },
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
      badge: lang === "zh" ? "感知与基座上限" : "Visibility & Base Models",
      title_en: "Bounded by What DINO-tiny & the Teacher Can See",
      title_zh: "受限于检测器与大模型本身能看到的东西",
      desc_en: "Compiled guards cannot fix mistakes that the teacher, DINO-tiny, or our shared sensor helpers cannot see or solve. Heavy clutter, deformable cloth, and tasks beyond both models stay out of reach, and a gap remains between sparse review (58.3%) and always-on review (83.3%), especially on cluttered sorting.",
      desc_zh: "如果大模型、DINO-tiny 或底层感知接口本身看不见也解决不了，编译出来的守卫同样没辙。重度遮挡、柔性衣物以及超出师生能力的任务目前还做不到；稀疏审核（58.3%）和逐段审核（83.3%）之间也还有差距，尤其是杂乱分拣。",
    },
    {
      badge: lang === "zh" ? "准静态任务" : "Quasi-Static Tasks",
      title_en: "VLM Calls Fit Quasi-Static Manipulation",
      title_zh: "大模型调用耗时更适合准静态操作",
      desc_en: "Local Python checks finish in under 2 ms, but whenever Tier 3 calls the VLM teacher it still takes 14 to 20 seconds. That works well for quasi-static manipulation, not fast dynamic control.",
      desc_zh: "本地 Python 守卫不到 2 毫秒就能跑完，但一旦升级叫大模型，单次接口还是要等 14 到 20 秒。因此这套机制更适合准静态桌面操作，不适合高速动态控制。",
    },
    {
      badge: lang === "zh" ? "真机安全边界" : "Hardware Safety Checks",
      title_en: "Workspace & Rim Bounds, No Full-Link Collision",
      title_zh: "卡住了空间与桶沿边界，暂未做全身防自碰",
      desc_en: "On hardware, the safety checks keep both arms inside workspace and rim bounds under read-only human G5 sign-off (no code or parameter edits), but they do not yet include full-link self-collision checks.",
      desc_zh: "真机上，G5 阶段会做人工只读安全复核（只查限幅、不改代码和参数），保证双臂不出工作空间、不撞桶沿，但目前还没有加入整条机械臂的全身自碰撞检查。",
    },
    {
      badge: lang === "zh" ? "后续方向" : "Next Steps",
      title_en: "Plugs Straight Into Newer VLAs & Open VLMs",
      title_zh: "不改权重，换更新的 VLA 和大模型可直接接入",
      desc_en: "Because System 0 only reads observations, action chunks, and robot FK rather than model weights, stronger VLAs and VLM teachers drop right in. Next, we plan to test other VLAs and open VLMs, distill compiled recoveries into policy weights, and add full-link collision guards.",
      desc_zh: "因为 System 0 只读相机画面、动作块和正运动学，不碰策略权重，以后换更强的 VLA 或大模型可以直接接进来。接下来打算在更多 VLA 和开源 VLM 上测试，尝试把修复经验蒸馏回权重，并补上全身防碰撞。",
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
  updateTeaserMuteButton();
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
      localStorage.setItem("tocf_lang", state.lang);
      refreshAll();
    })
  );

  const teaser = document.getElementById("hero-teaser-video");
  document.getElementById("teaser-mute-btn")?.addEventListener("click", () => {
    if (!teaser) return;
    teaser.muted = !teaser.muted;
    if (!teaser.muted) {
      teaser.volume = 0.72;
      if (teaser.paused) teaser.play().catch(() => {});
    }
    updateTeaserMuteButton();
  });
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
    openLightbox("./media/figures/fig1_teaser_overview.webp", "Fig. 1 — Overview of TOCF (System 2 · 1 · 0)");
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
