#!/usr/bin/env python3
from __future__ import annotations

import itertools
import json
import statistics
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from anc_simulation import SimConfig, simulate_nlms_anc  # noqa: E402


def unique_sorted(values: list[int] | list[float]) -> list[int] | list[float]:
    return sorted(dict.fromkeys(values))


def summarize_reductions(reductions: list[float]) -> dict[str, float]:
    if not reductions:
        raise ValueError("reductions must not be empty")
    mean = float(statistics.fmean(reductions))
    median = float(statistics.median(reductions))
    worst_case = float(min(reductions))
    stdev = float(statistics.pstdev(reductions)) if len(reductions) > 1 else 0.0
    robust_score = 0.5 * mean + 0.3 * median + 0.2 * worst_case - 0.1 * stdev
    return {
        "mean_reduction_db": mean,
        "median_reduction_db": median,
        "worst_case_reduction_db": worst_case,
        "stdev_reduction_db": stdev,
        "robust_score": float(robust_score),
    }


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


def load_previous_state(out_path: Path) -> dict | None:
    if not out_path.exists():
        return None
    try:
        payload = json.loads(out_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, dict):
        return None
    best = payload.get("best")
    if not isinstance(best, dict):
        return None
    config = best.get("config")
    if not isinstance(config, dict):
        return None
    validation = best.get("validation_metrics")
    return {
        "search_mode": payload.get("search_mode"),
        "config": config,
        "validation_metrics": validation if isinstance(validation, dict) else None,
        "passed_thresholds": bool(best.get("passed_thresholds", False)),
    }


def build_grid(previous_best: dict | None) -> tuple[dict[str, list[int] | list[float]], str]:
    if previous_best is None:
        return {
            "filter_len": [32, 64, 96],
            "step_size": [0.03, 0.06, 0.125],
            "leak": [1e-6, 1e-5],
            "output_limit": [0.5, 0.7],
        }, "coarse"

    filter_len = int(previous_best.get("filter_len", 64))
    step_size = float(previous_best.get("step_size", 0.06))
    leak = float(previous_best.get("leak", 1e-5))
    output_limit = float(previous_best.get("output_limit", 0.7))

    refined_grid = {
        "filter_len": unique_sorted(
            [max(16, filter_len - 16), filter_len, filter_len + 16]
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
        "output_limit": unique_sorted(
            [
                round(min(1.0, max(0.25, output_limit + delta)), 3)
                for delta in (-0.2, 0.0, 0.2)
            ]
        ),
    }
    return refined_grid, "adaptive"


def should_refine(previous_state: dict | None) -> bool:
    if previous_state is None:
        return False
    validation = previous_state.get("validation_metrics") or {}
    return bool(previous_state.get("passed_thresholds")) and float(
        validation.get("robust_score", float("-inf"))
    ) > 0.0 and float(
        validation.get("worst_case_reduction_db", float("-inf"))
    ) > 0.0


def build_scenarios() -> dict[str, list[dict[str, int | float | str]]]:
    return {
        "train": [
            {"seed": 1, "noise_mode": "white", "primary_path_delay_samples": 16, "blend": 0.2},
            {"seed": 7, "noise_mode": "pink", "primary_path_delay_samples": 24, "blend": 0.4},
            {"seed": 13, "noise_mode": "brown", "primary_path_delay_samples": 32, "blend": 0.3},
            {"seed": 21, "noise_mode": "burst", "primary_path_delay_samples": 16, "blend": 0.6},
            {"seed": 42, "noise_mode": "blend", "primary_path_delay_samples": 24, "blend": 0.65},
            {"seed": 99, "noise_mode": "white", "primary_path_delay_samples": 32, "blend": 0.15},
        ],
        "validation": [
            {"seed": 101, "noise_mode": "white", "primary_path_delay_samples": 24, "blend": 0.25},
            {"seed": 202, "noise_mode": "pink", "primary_path_delay_samples": 16, "blend": 0.55},
            {"seed": 303, "noise_mode": "brown", "primary_path_delay_samples": 32, "blend": 0.35},
            {"seed": 404, "noise_mode": "burst", "primary_path_delay_samples": 24, "blend": 0.5},
        ],
    }


def evaluate_controller(cfg: SimConfig, scenarios: list[dict[str, int | float | str]]) -> dict:
    scenario_results: list[dict] = []
    reductions: list[float] = []
    for scenario in scenarios:
        scenario_cfg = SimConfig(
            sample_rate=cfg.sample_rate,
            duration_sec=cfg.duration_sec,
            filter_len=cfg.filter_len,
            step_size=cfg.step_size,
            leak=cfg.leak,
            output_limit=cfg.output_limit,
            seed=int(scenario["seed"]),
            noise_mode=str(scenario["noise_mode"]),
            blend=float(scenario["blend"]),
            pink_pole=cfg.pink_pole,
            primary_path_delay_samples=int(scenario["primary_path_delay_samples"]),
            secondary_path_taps=cfg.secondary_path_taps,
            secondary_decay=cfg.secondary_decay,
        )
        report = simulate_nlms_anc(scenario_cfg)
        reduction = float(report["metrics"]["estimated_reduction_db"])
        reductions.append(reduction)
        scenario_results.append(
            {
                "scenario": scenario,
                "metrics": report["metrics"],
            }
        )

    summary = summarize_reductions(reductions)
    summary["scenario_count"] = len(scenarios)
    summary["passed_thresholds"] = bool(summary["worst_case_reduction_db"] >= 0.0)
    summary["scenario_results"] = scenario_results
    return summary


def main() -> None:
    out_path = ROOT / "runs" / "sim_optimization.json"
    previous_state = load_previous_state(out_path)
    previous_best = previous_state["config"] if previous_state else None
    search_mode = "adaptive" if should_refine(previous_state) else "coarse"
    grid, _ = build_grid(previous_best if search_mode == "adaptive" else None)
    scenario_sets = build_scenarios()
    trials: list[dict] = []
    for filter_len, step_size, leak, output_limit in itertools.product(
        grid["filter_len"],
        grid["step_size"],
        grid["leak"],
        grid["output_limit"],
    ):
        cfg = SimConfig(
            duration_sec=2.0,
            filter_len=filter_len,
            step_size=step_size,
            leak=leak,
            output_limit=output_limit,
        )
        train_summary = evaluate_controller(cfg, scenario_sets["train"])
        validation_summary = evaluate_controller(cfg, scenario_sets["validation"])
        trials.append(
            {
                "config": cfg.__dict__,
                "metrics": train_summary,
                "validation_metrics": validation_summary,
                "passed_thresholds": bool(train_summary["passed_thresholds"] and validation_summary["passed_thresholds"]),
            }
        )

    trials.sort(
        key=lambda t: (
            bool(t["passed_thresholds"]),
            t["validation_metrics"]["robust_score"],
            t["metrics"]["robust_score"],
        ),
        reverse=True,
    )
    out = {
        "search_mode": search_mode,
        "previous_best_config": previous_best,
        "previous_state": previous_state,
        "scenario_sets": scenario_sets,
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
