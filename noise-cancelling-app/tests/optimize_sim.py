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


def unique_sorted(values: list[int] | list[float]) -> list[int] | list[float]:
    return sorted(dict.fromkeys(values))


def load_previous_best(out_path: Path) -> dict | None:
    if not out_path.exists():
        return None
    try:
        payload = json.loads(out_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    best = payload.get("best")
    if not isinstance(best, dict):
        return None
    config = best.get("config")
    if not isinstance(config, dict):
        return None
    return config


def build_grid(previous_best: dict | None) -> tuple[dict[str, list[int] | list[float] | list[str]], str]:
    if previous_best is None:
        return {
            "filter_len": [64, 96, 128],
            "step_size": [0.03, 0.06, 0.1],
            "leak": [1e-5, 1e-4],
            "noise_mode": ["pink", "blend"],
            "blend": [0.55, 0.65],
            "primary_path_delay_samples": [16, 24, 32],
        }, "coarse"

    filter_len = int(previous_best.get("filter_len", 64))
    step_size = float(previous_best.get("step_size", 0.06))
    leak = float(previous_best.get("leak", 1e-5))
    blend = float(previous_best.get("blend", 0.65))
    delay = int(previous_best.get("primary_path_delay_samples", 24))

    refined_grid = {
        "filter_len": unique_sorted(
            [max(16, filter_len - 32), filter_len, filter_len + 32]
        ),
        "step_size": unique_sorted(
            [
                round(max(0.005, step_size * factor), 5)
                for factor in (0.75, 1.0, 1.25)
            ]
        ),
        "leak": unique_sorted(
            [
                max(1e-6, round(leak * factor, 10))
                for factor in (0.1, 1.0, 10.0)
            ]
        ),
        "noise_mode": ["pink", "blend"],
        "blend": unique_sorted(
            [
                round(min(1.0, max(0.0, blend + delta)), 3)
                for delta in (-0.1, 0.0, 0.1)
            ]
        ),
        "primary_path_delay_samples": unique_sorted(
            [max(0, delay - 8), delay, delay + 8]
        ),
    }
    return refined_grid, "adaptive"


def main() -> None:
    out_path = ROOT / "runs" / "sim_optimization.json"
    previous_best = load_previous_best(out_path)
    grid, search_mode = build_grid(previous_best)
    seed = 42
    trials: list[dict] = []
    for filter_len, step_size, leak, noise_mode, blend, primary_path_delay_samples in itertools.product(
        grid["filter_len"],
        grid["step_size"],
        grid["leak"],
        grid["noise_mode"],
        grid["blend"],
        grid["primary_path_delay_samples"],
    ):
        cfg = SimConfig(
            duration_sec=2.0,
            seed=seed,
            filter_len=filter_len,
            step_size=step_size,
            leak=leak,
            noise_mode=noise_mode,
            blend=blend,
            primary_path_delay_samples=primary_path_delay_samples,
        )
        report = simulate_nlms_anc(cfg)
        trials.append({"config": cfg.__dict__, "metrics": report["metrics"]})

    trials.sort(key=lambda t: t["metrics"]["estimated_reduction_db"], reverse=True)
    out = {
        "search_mode": search_mode,
        "previous_best_config": previous_best,
        "best": trials[0],
        "top10": trials[:10],
        "count": len(trials),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out["best"], indent=2))
    print(f"wrote {search_mode} optimization summary to {out_path}")


if __name__ == "__main__":
    main()
