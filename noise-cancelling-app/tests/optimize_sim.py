#!/usr/bin/env python3
from __future__ import annotations

import itertools
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from anc_simulation import SimConfig, simulate_nlms_anc  # noqa: E402


def main() -> None:
    grid = {
        "filter_len": [64, 96, 128, 192],
        "step_size": [0.01, 0.03, 0.06, 0.1],
        "leak": [1e-5, 1e-4],
        "noise_mode": ["white", "pink", "blend"],
    }
    seed = 42
    trials: list[dict] = []
    for filter_len, step_size, leak, noise_mode in itertools.product(
        grid["filter_len"], grid["step_size"], grid["leak"], grid["noise_mode"]
    ):
        cfg = SimConfig(
            duration_sec=2.0,
            seed=seed,
            filter_len=filter_len,
            step_size=step_size,
            leak=leak,
            noise_mode=noise_mode,
        )
        report = simulate_nlms_anc(cfg)
        trials.append({"config": cfg.__dict__, "metrics": report["metrics"]})

    trials.sort(key=lambda t: t["metrics"]["estimated_reduction_db"], reverse=True)
    out = {
        "best": trials[0],
        "top10": trials[:10],
        "count": len(trials),
    }
    out_path = ROOT / "runs" / "sim_optimization.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out["best"], indent=2))
    print(f"wrote optimization summary to {out_path}")


if __name__ == "__main__":
    main()
