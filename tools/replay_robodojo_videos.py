#!/usr/bin/env python3
"""
replay_robodojo_videos.py — Deterministically replay saved blind-eval action sequences
(robodojo_native/*/action_*.json) in RoboDojo Isaac Sim to record 1920x360@25fps 3-view
sensors.mp4 videos at $0.00 API cost (0 LLM calls, 0 VLA inference).
"""

from __future__ import annotations

import glob
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np

sys.path.insert(0, "/home/user/gzh/algosim")
from algosim.envs.robodojo_rpc import RoboDojoRpcEmbodiment

ALGO_EXP = Path("/data/gzh backup/algosim_experiments")
OUT_ROOT = Path("/home/user/gzh/project page/work/sim_replays")

JOBS = [
    {
        "id": "cover_blocks_F_s4",
        "task": "cover_blocks",
        "seed": 4,
        "ep_dir": ALGO_EXP / "v8_4task_63_20261220/03_eval_n60_robodojo.v8_m4/F/cover_blocks/seed_4",
        "gpu": 0,
        "port": 19510,
    },
    {
        "id": "cover_blocks_D_s4",
        "task": "cover_blocks",
        "seed": 4,
        "ep_dir": ALGO_EXP / "v8_4task_63_20261220/03_eval_n60/D/cover_blocks/seed_4",
        "gpu": 1,
        "port": 19511,
    },
    {
        "id": "general_pickup_F_s4",
        "task": "general_pickup",
        "seed": 4,
        "ep_dir": ALGO_EXP / "v8_4task_63_20261220/03_eval_n60_robodojo.L4/F/general_pickup/seed_4",
        "gpu": 2,
        "port": 19512,
    },
    {
        "id": "general_pickup_A_s4",
        "task": "general_pickup",
        "seed": 4,
        "ep_dir": ALGO_EXP / "v8_4task_63_20261220/03_eval_n60/A/general_pickup/seed_4",
        "gpu": 3,
        "port": 19513,
    },
    {
        "id": "pack_box_C_s0",
        "task": "pack_objects_into_box_random",
        "seed": 0,
        "ep_dir": ALGO_EXP / "v8_4task_63_20261220/04_ood_check/C/pack_objects_into_box_random/seed_0",
        "gpu": 0,
        "port": 19514,
    },
    {
        "id": "pack_box_A_s0",
        "task": "pack_objects_into_box_random",
        "seed": 0,
        "ep_dir": ALGO_EXP / "planB_20261217/02_generalize_ood/A/pack_objects_into_box_random/seed_0",
        "gpu": 1,
        "port": 19515,
    },
]


def load_actions(ep_dir: Path) -> np.ndarray:
    files = sorted(glob.glob(str(ep_dir / "robodojo_native" / "*" / "action_*.json")))
    if not files:
        raise FileNotFoundError(f"No action_*.json in {ep_dir}")
    rows = []
    for fp in files:
        d = json.load(open(fp, encoding="utf-8"))
        act = d.get("executed_action")
        if act is not None:
            rows.append(act)
    return np.asarray(rows, dtype=np.float32)


def run_job(job: dict) -> tuple[str, bool, float]:
    t0 = time.time()
    out_dir = OUT_ROOT / job["id"]
    mp4 = out_dir / "sensors.mp4"
    if mp4.exists() and mp4.stat().st_size > 100_000:
        print(f"[SKIP] {job['id']} already exists ({mp4.stat().st_size/1e6:.2f} MB)", flush=True)
        return job["id"], True, 0.0

    actions = load_actions(job["ep_dir"])
    print(f"[START] {job['id']} ({job['task']} seed={job['seed']}, {len(actions)} steps, GPU {job['gpu']})", flush=True)
    env = RoboDojoRpcEmbodiment(
        task_id=job["task"],
        output_dir=out_dir,
        port=job["port"],
        eval_seed=0,
        gpu_id=job["gpu"],
        spawn_server=True,
        timeout_s=240.0,
    )
    try:
        env.reset(job["seed"])
        # Replay in 15-step chunks
        chunk = 15
        for i in range(0, len(actions), chunk):
            _, done = env.step_chunk(actions[i : i + chunk], source="student")
            if done:
                break
        outcome = env.finalize("terminal")
        dt = time.time() - t0
        ok_vid = mp4.exists() and mp4.stat().st_size > 50_000
        sz = mp4.stat().st_size / 1e6 if mp4.exists() else 0.0
        print(
            f"[DONE] {job['id']} in {dt:.1f}s | replay_sr={outcome.native_success} "
            f"score={outcome.native_score} | sensors.mp4={sz:.2f} MB (ok={ok_vid})",
            flush=True,
        )
        return job["id"], bool(ok_vid), dt
    finally:
        env.close()


def main() -> None:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    # Wave 1: 4 jobs on GPUs 0,1,2,3
    for wave_idx, wave in enumerate([JOBS[:4], JOBS[4:]]):
        print(f"=== WAVE {wave_idx + 1} ({len(wave)} jobs) ===", flush=True)
        with ThreadPoolExecutor(max_workers=len(wave)) as ex:
            futs = {ex.submit(run_job, j): j["id"] for j in wave}
            for f in as_completed(futs):
                jid = futs[f]
                try:
                    f.result()
                except Exception as e:
                    print(f"[ERR] {jid}: {e}", flush=True)
                    raise


if __name__ == "__main__":
    main()
