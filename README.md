# Teach Once, Compile Forever (GuardCompile) — Project Page

Official static project website for **GuardCompile** (*Teach Once, Compile Forever: Compiling LLM Supervision of VLA Policies into Executable Guards and Bounded Correction Skills*, IEEE RA-L).

- **Bilingual (EN / 中文)**: One-click language toggle in the top navbar (`localStorage`-persisted).
- **Zero External CDN Dependencies**: All CSS, ES6 JS, SVG charts, pre-tokenized Python code, WebP figures, and H.264 `+faststart` videos are self-contained for instant global access on GitHub Pages.
- **Data-Driven & Paper-Synced (`robodojo.L4`)**: Every headline metric, chart, table, 5-gate audit ledger, and syntax-highlighted Python module is generated from the canonical `paper_truth_final_4task_L4.json` + frozen `robodojo.L4` manifest via `tools/sync_from_paper.py`.

## Local Preview

```bash
cd "/home/user/gzh/project page"
python3 -m http.server 8090
# Open http://localhost:8090
```

## Updating Data, Filling Real-Robot Mode C Slots & De-Anonymizing

1. **Refresh metrics, figures, and compiled Python code (`L4` canonical truth)**:
   ```bash
   python3 tools/sync_from_paper.py --mode l4
   ```
2. **Filling in the Reserved Real-Robot Mode C (`GuardCompile-Local`, 0 LLM) Slots**:
   - The site currently reserves clean placeholder slots for upcoming physical **Mode C** trials across:
     - `data/site_data.json` → `real_robot.r1` & `real_robot.r2` rows (`grp: "C"`, `pending: true`) — populates both Table III and the Real-Robot Bar Chart.
     - `data/site_data.json` → `videos.real_c_slots` — populates the two reserved Task R1 / Task R2 Mode C cards under `#real-robot`.
   - Once physical Mode C blind trials are completed, replace the `null` metrics and `pending: true` flags in `tools/sync_from_paper.py`, render `real_r1_modeC.mp4` & `real_r2_modeC.mp4` via `tools/render_videos.py`, and re-run `sync_from_paper.py --mode l4`.
3. **Deterministic RoboDojo Episode Replay (`$0` API cost)**:
   ```bash
   /home/user/gzh/algosim/.venv/bin/python tools/replay_robodojo_videos.py
   python3 tools/build_traces.py
   ```
4. **Re-render a single showcase video or the full video suite (CPU-only, 0 GPU usage)**:
   ```bash
   python3 tools/render_videos.py --only sim_cover_blocks
   python3 tools/render_videos.py --group reels
   ```
5. **De-anonymizing for camera-ready release**:
   - Update `meta.anonymous_mode`, `meta.authors`, `meta.affiliations`, and `meta.links` in `tools/sync_from_paper.py` (or directly in `data/site_data.json`).
6. **Run full automated QA before pushing**:
   ```bash
   python3 tools/validate_site.py
   ```

## GitHub Pages Deployment

Push to `main` on `https://github.com/ThinkerStar/TOCF-page.git`, then enable **Settings → Pages → Build and deployment → Source: Deploy from a branch (`main` / `/(root)`)**. The site will be live at `https://thinkerstar.github.io/TOCF-page/`.
