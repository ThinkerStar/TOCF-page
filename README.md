# Teach Once, Compile Forever (TOCF) — Project Page

Official static project website for **TOCF** (*Teach Once, Compile Forever: Compiling VLM Supervision of VLA Policies into Failure Detectors and Recovery Skills*, IEEE RA-L).

- **Bilingual (EN / 中文)**: One-click language toggle in the top navbar (`localStorage`-persisted).
- **Zero External CDN Dependencies**: All CSS, ES6 JS, SVG charts, pre-tokenized Python code, `main_g7` Nature-palette WebP figures, and H.264 `+faststart` videos with original studio-mastered AAC audio / narrated overview are self-contained for instant global access on GitHub Pages.
- **Data-Driven & Paper-Synced (`main_g7.pdf`, `robodojo.L4` all 8 groups `n=60` + 245 Fully Paired Real-Robot Blind Trials)**: Every headline metric, chart, table (including zero-VLM Real-Robot Mode C `90.0%` R1 / `66.7%` R2 & 7-variant 420-ep ablations), 5-gate audit ledger, and syntax-highlighted Python module is generated via `tools/sync_from_paper.py`.

## Local Preview

```bash
cd "/home/user/gzh/project page"
python3 -m http.server 8090
# Open http://localhost:8090
```

## Updating Data, Rendering Videos & De-Anonymizing

1. **Refresh metrics, figures, and compiled Python code (`L4` + Real Mode C canonical truth)**:
   ```bash
   python3 tools/sync_from_paper.py --mode l4
   ```
2. **Deterministic RoboDojo Episode Replay (`$0` API cost) & Interactive Traces**:
   ```bash
   /home/user/gzh/algosim/.venv/bin/python tools/replay_robodojo_videos.py
   python3 tools/build_traces.py
   ```
3. **Re-render showcase videos, BGM, or the narrated English overview video (CPU-only, 0 GPU usage)**:
   ```bash
   python3 tools/render_videos.py --only real_r1_modeC
   python3 tools/render_videos.py --group reels
   python3 tools/make_bgm.py --mux-all
   python3 tools/render_narrated_overview.py
   ```
4. **De-anonymizing for camera-ready release**:
   - Update `meta.anonymous_mode`, `meta.authors`, `meta.affiliations`, and `meta.links` in `tools/sync_from_paper.py` (or directly in `data/site_data.json`).
5. **Run full automated QA before pushing**:
   ```bash
   python3 tools/validate_site.py
   ```

## GitHub Pages Deployment

Push to `main` on `https://github.com/ThinkerStar/TOCF-page.git`, then enable **Settings → Pages → Build and deployment → Source: Deploy from a branch (`main` / `/(root)`)**. The site will be live at `https://thinkerstar.github.io/TOCF-page/`.
