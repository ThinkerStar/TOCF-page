# Teach Once, Compile Forever (GuardCompile) — Project Page

Official static project website for **GuardCompile** (*Teach Once, Compile Forever: Compiling LLM Supervision of VLA Policies into Executable Guards and Bounded Correction Skills*, IEEE RA-L).

- **Bilingual (EN / 中文)**: One-click language toggle in the top navbar (`localStorage`-persisted).
- **Zero External CDN Dependencies**: All CSS, ES6 JS, SVG charts, pre-tokenized Python code, WebP figures, and H.264 `+faststart` videos are self-contained for instant global access on GitHub Pages.
- **Data-Driven & Sync-Ready**: Every headline metric, chart, table, and compiled code sample is generated from `data/site_data.json` via `tools/sync_from_paper.py`.

## Local Preview

```bash
cd "/home/user/gzh/project page"
python3 -m http.server 8090
# Open http://localhost:8090
```

## Updating Data (Phase B / Post-v6 Sync & De-Anonymizing)

1. Refresh metrics, figures, and compiled Python code (including `lib.v6` / `n=60` once Plan B completes):
   ```bash
   python3 tools/sync_from_paper.py --mode v6
   ```
2. To switch from placeholder/anonymous mode to camera-ready author names & GitHub links, update `meta.anonymous_mode`, `meta.authors`, `meta.affiliations`, and `meta.links` in `tools/sync_from_paper.py` (or directly in `data/site_data.json`).
3. Re-render a single showcase video or the full video suite (CPU-only, 0 GPU usage):
   ```bash
   python3 tools/render_videos.py --only real_r1_race_F_vs_B
   python3 tools/render_videos.py --group reels
   ```
4. Run full automated QA before pushing:
   ```bash
   python3 tools/validate_site.py
   ```

## GitHub Pages Deployment

Push to `main` on `https://github.com/ThinkerStar/TOCF-page.git`, then enable **Settings → Pages → Build and deployment → Source: Deploy from a branch (`main` / `/(root)`)**. The site will be live at `https://thinkerstar.github.io/TOCF-page/`.
