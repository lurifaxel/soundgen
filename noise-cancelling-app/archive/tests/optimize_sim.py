#!/usr/bin/env python3
from __future__ import annotations

import argparse
import itertools
import json
import statistics
from copy import deepcopy
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from anc_simulation import SimConfig, simulate_nlms_anc  # noqa: E402
from anc_benchmarks import load_scenario_set  # noqa: E402


_SIMULATION_CACHE: dict[str, dict] = {}
QUICK_PROMOTION_SATURATION_LIMIT = 0.03


def unique_sorted(values: list[int] | list[float]) -> list[int] | list[float]:
    return sorted(dict.fromkeys(values))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Optimize ANC simulation settings.")
    parser.add_argument(
        "--mode",
        choices=("full", "quick"),
        default="full",
        help="full evaluates every candidate; quick screens with a smaller train subset first",
    )
    parser.add_argument(
        "--screening-limit",
        type=int,
        default=2,
        help="number of scenarios to keep per set during quick screening",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="number of screened candidates to fully evaluate in quick mode",
    )
    parser.add_argument(
        "--grid-limit",
        type=int,
        default=8,
        help="number of grid points to screen in quick mode",
    )
    return parser.parse_args()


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
                for delta in (-0.45, -0.2, 0.0)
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


def build_baseline_configs(previous_best: dict | None) -> dict[str, SimConfig]:
    current_nlms = SimConfig(
        duration_sec=2.0,
        filter_len=128,
        step_size=0.08,
        leak=1e-4,
        output_limit=0.7,
    )
    previous_release_best = SimConfig(**previous_best) if previous_best else current_nlms
    return {
        "no_cancellation": SimConfig(
            duration_sec=2.0,
            filter_len=1,
            step_size=0.0,
            leak=0.0,
            output_limit=0.0,
            controller_mode="off",
        ),
        "fixed_anti_phase_tone": SimConfig(
            duration_sec=2.0,
            filter_len=1,
            step_size=0.0,
            leak=0.0,
            output_limit=0.12,
            controller_mode="tone",
            tone_hz=120.0,
            tone_amplitude=0.08,
        ),
        "current_realtime_nlms": current_nlms,
        "previous_release_best": previous_release_best,
        "conservative_low_output": SimConfig(
            duration_sec=2.0,
            filter_len=64,
            step_size=0.01,
            leak=1e-5,
            output_limit=0.25,
        ),
        "masking_only_fallback": SimConfig(
            duration_sec=2.0,
            filter_len=1,
            step_size=0.0,
            leak=0.0,
            output_limit=0.08,
            controller_mode="tone",
            tone_hz=1800.0,
            tone_amplitude=0.03,
        ),
    }


def choose_fallback_action(scenario: dict[str, int | float | str], metrics: dict[str, float]) -> str:
    if str(scenario.get("expected_regime")) == "do_not_worsen":
        return "switch_to_masking"
    if float(metrics.get("speaker_output_saturation_ratio", 0.0)) > 0.02:
        return "lower_strength"
    if float(metrics.get("experience_mic_reduction_db", 0.0)) < 1.0:
        return "guide_placement" if scenario.get("fallback_mode") == "guide_placement" else "switch_to_masking"
    if float(metrics.get("experience_mic_reduction_db", 0.0)) < 3.0 and scenario.get("fallback_mode") == "masking":
        return "switch_to_masking"
    return "keep_anc"


def build_scenarios() -> tuple[dict[str, list[dict[str, int | float | str]]], dict[str, dict]]:
    train_registry = load_scenario_set("synthetic_train")
    validation_registry = load_scenario_set("synthetic_validation")
    phone_validation_registry = load_scenario_set("phone_placement_validation")
    no_signal_registry = load_scenario_set("no_signal")
    return (
        {
            "train": train_registry["scenarios"],
            "validation": validation_registry["scenarios"],
            "phone_validation": phone_validation_registry["scenarios"],
            "no_signal": no_signal_registry["scenarios"],
        },
        {
            "train": {
                "schema_version": train_registry["schema_version"],
                "scenario_set": train_registry["scenario_set"],
            },
            "validation": {
                "schema_version": validation_registry["schema_version"],
                "scenario_set": validation_registry["scenario_set"],
            },
            "phone_validation": {
                "schema_version": phone_validation_registry["schema_version"],
                "scenario_set": phone_validation_registry["scenario_set"],
            },
            "no_signal": {
                "schema_version": no_signal_registry["schema_version"],
                "scenario_set": no_signal_registry["scenario_set"],
            },
        },
    )


def limit_scenarios(
    scenarios: list[dict[str, int | float | str]],
    limit: int | None,
) -> list[dict[str, int | float | str]]:
    if limit is None or limit >= len(scenarios):
        return list(scenarios)
    return list(scenarios[: max(1, limit)])


def build_screening_sets(
    scenario_sets: dict[str, list[dict[str, int | float | str]]],
    limit: int,
) -> dict[str, list[dict[str, int | float | str]]]:
    return {name: limit_scenarios(scenarios, limit) for name, scenarios in scenario_sets.items()}


def spread_sample(items: list, limit: int) -> list:
    if limit <= 0:
        return []
    if limit >= len(items):
        return list(items)
    if limit == 1:
        return [items[0]]

    last_index = len(items) - 1
    selected_indices: list[int] = []
    used_indices: set[int] = set()
    for i in range(limit):
        target = i * last_index / (limit - 1)
        candidate_indices = sorted(
            range(len(items)),
            key=lambda idx: (abs(idx - target), idx),
        )
        for idx in candidate_indices:
            if idx not in used_indices:
                used_indices.add(idx)
                selected_indices.append(idx)
                break
    return [items[idx] for idx in selected_indices]


def build_quick_probe_scenarios(
    scenario_sets: dict[str, list[dict[str, int | float | str]]],
) -> list[dict[str, int | float | str]]:
    quick_probe: list[dict[str, int | float | str]] = []
    for name in ("train", "phone_validation", "no_signal"):
        quick_probe.extend(scenario_sets[name])
    return quick_probe


def evaluate_baseline_suite(
    baselines: dict[str, SimConfig],
    scenario_sets: dict[str, list[dict[str, int | float | str]]],
) -> dict[str, dict[str, dict]]:
    return {
        name: {
            "validation": evaluate_controller(cfg, scenario_sets["validation"]),
            "phone_validation": evaluate_controller(cfg, scenario_sets["phone_validation"]),
            "no_signal": evaluate_controller(cfg, scenario_sets["no_signal"]),
        }
        for name, cfg in baselines.items()
    }


def candidate_sort_key(candidate: dict) -> tuple[bool, float, float, float, float, float, float, float]:
    baseline_comparisons = candidate.get("baseline_comparisons") or {}
    no_cancellation_comparison = baseline_comparisons.get("no_cancellation") or {}
    return (
        bool(candidate["passed_thresholds"]),
        float(no_cancellation_comparison.get("phone_experience_worst_case_delta") or 0.0),
        float(no_cancellation_comparison.get("validation_robust_score_delta") or 0.0),
        -float(candidate["phone_validation_metrics"].get("speaker_output_saturation_ratio_worst") or 0.0),
        float(candidate["validation_metrics"]["worst_case_reduction_db"]),
        float(candidate["phone_validation_metrics"]["experience_mic_worst_case_reduction_db"]),
        float(candidate["validation_metrics"]["robust_score"]),
        float(candidate["phone_validation_metrics"]["robust_score"]),
        float(candidate["metrics"]["robust_score"]),
    )


def quick_shortlist(
    screening_trials: list[dict],
    top_k: int,
) -> list[dict]:
    passing_trials = [trial for trial in screening_trials if trial["screening_metrics"]["passed_thresholds"]]
    low_saturation_passes = [
        trial
        for trial in passing_trials
        if float(trial["screening_metrics"].get("speaker_output_saturation_ratio_worst") or 0.0)
        <= QUICK_PROMOTION_SATURATION_LIMIT
    ]
    if low_saturation_passes:
        return low_saturation_passes[: max(1, top_k)]
    if passing_trials:
        return passing_trials[: max(1, top_k)]
    return screening_trials[:1]


def _simulation_cache_key(cfg: SimConfig, scenario: dict[str, int | float | str]) -> str:
    return json.dumps(
        {"config": cfg.__dict__, "scenario": scenario},
        sort_keys=True,
        separators=(",", ":"),
    )


def simulate_cached(cfg: SimConfig, scenario: dict[str, int | float | str]) -> dict:
    key = _simulation_cache_key(cfg, scenario)
    if key not in _SIMULATION_CACHE:
        _SIMULATION_CACHE[key] = simulate_nlms_anc(cfg)
    return deepcopy(_SIMULATION_CACHE[key])


def evaluate_controller(cfg: SimConfig, scenarios: list[dict[str, int | float | str]]) -> dict:
    scenario_results: list[dict] = []
    experience_reductions: list[float] = []
    control_reductions: list[float] = []
    tail_rms_values: list[float] = []
    tail_decay_values: list[float] = []
    speaker_saturation_values: list[float] = []
    speaker_clipping_values: list[int] = []
    policy_ok = True
    for scenario in scenarios:
        scenario_cfg = SimConfig(
            sample_rate=cfg.sample_rate,
            duration_sec=cfg.duration_sec,
            tail_sec=float(scenario.get("tail_sec", 0.0)),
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
            experience_path_delay_samples=(
                int(scenario["experience_path_delay_samples"])
                if scenario.get("experience_path_delay_samples") is not None
                else None
            ),
            experience_path_taps=(
                int(scenario["experience_path_taps"])
                if scenario.get("experience_path_taps") is not None
                else None
            ),
            experience_decay=(
                float(scenario["experience_decay"])
                if scenario.get("experience_decay") is not None
                else None
            ),
        )
        report = simulate_cached(scenario_cfg, scenario)
        reduction = float(report["metrics"]["estimated_reduction_db"])
        control_reduction = float(report["metrics"]["control_mic_reduction_db"])
        fallback_action = choose_fallback_action(scenario, report["metrics"])
        if str(scenario.get("expected_regime")) != "do_not_worsen":
            experience_reductions.append(reduction)
            control_reductions.append(control_reduction)
        if "control_tail_rms_db" in report["metrics"]:
            tail_rms_values.append(float(report["metrics"]["control_tail_rms_db"]))
        if "control_tail_decay_db" in report["metrics"]:
            tail_decay_values.append(float(report["metrics"]["control_tail_decay_db"]))
        if "speaker_output_saturation_ratio" in report["metrics"]:
            speaker_saturation_values.append(float(report["metrics"]["speaker_output_saturation_ratio"]))
        if "speaker_clipping_count" in report["metrics"]:
            speaker_clipping_values.append(int(report["metrics"]["speaker_clipping_count"]))
        if str(scenario.get("expected_regime")) == "do_not_worsen" and fallback_action == "keep_anc":
            policy_ok = False
        scenario_results.append(
            {
                "scenario": scenario,
                "metrics": report["metrics"],
                "fallback_action": fallback_action,
            }
        )

    score_reductions = experience_reductions or [0.0]
    summary = summarize_reductions(score_reductions)
    summary["control_mic_mean_reduction_db"] = (
        float(sum(control_reductions) / len(control_reductions)) if control_reductions else 0.0
    )
    summary["control_mic_worst_case_reduction_db"] = float(min(control_reductions)) if control_reductions else 0.0
    summary["experience_mic_mean_reduction_db"] = summary["mean_reduction_db"]
    summary["experience_mic_worst_case_reduction_db"] = summary["worst_case_reduction_db"]
    summary["scenario_count"] = len(scenarios)
    summary["scoreable_scenario_count"] = len(experience_reductions)
    summary["has_tail_metrics"] = bool(tail_rms_values)
    summary["worst_tail_rms_db"] = float(max(tail_rms_values)) if tail_rms_values else None
    summary["worst_tail_decay_db"] = float(min(tail_decay_values)) if tail_decay_values else None
    summary["speaker_output_saturation_ratio_mean"] = (
        float(sum(speaker_saturation_values) / len(speaker_saturation_values))
        if speaker_saturation_values
        else None
    )
    summary["speaker_output_saturation_ratio_worst"] = (
        float(max(speaker_saturation_values)) if speaker_saturation_values else None
    )
    summary["speaker_clipping_count_worst"] = (
        int(max(speaker_clipping_values)) if speaker_clipping_values else None
    )
    summary["passed_thresholds"] = bool(summary["worst_case_reduction_db"] >= 0.0)
    if tail_rms_values:
        summary["passed_thresholds"] = bool(
            summary["passed_thresholds"]
            and summary["worst_tail_rms_db"] <= -40.0
            and summary["worst_tail_decay_db"] >= 0.0
        )
    summary["passed_thresholds"] = bool(summary["passed_thresholds"] and policy_ok)
    summary["fallback_policy_ok"] = bool(policy_ok)
    summary["scenario_results"] = scenario_results
    return summary


def evaluate_full_candidate(
    cfg: SimConfig,
    scenario_sets: dict[str, list[dict[str, int | float | str]]],
    baseline_reports: dict[str, dict[str, dict]],
) -> dict:
    train_summary = evaluate_controller(cfg, scenario_sets["train"])
    validation_summary = evaluate_controller(cfg, scenario_sets["validation"])
    phone_validation_summary = evaluate_controller(cfg, scenario_sets["phone_validation"])
    no_signal_summary = evaluate_controller(cfg, scenario_sets["no_signal"])
    baseline_validation_scores = {
        name: baseline_reports[name]["validation"]["robust_score"] for name in baseline_reports
    }
    baseline_phone_scores = {
        name: baseline_reports[name]["phone_validation"]["experience_mic_worst_case_reduction_db"]
        for name in baseline_reports
    }
    reference_validation_score = max(
        baseline_validation_scores["no_cancellation"],
        baseline_validation_scores["current_realtime_nlms"],
        baseline_validation_scores["previous_release_best"],
        baseline_validation_scores["conservative_low_output"],
    )
    baseline_comparisons = {
        name: {
            "validation_robust_score_delta": float(
                validation_summary["robust_score"] - baseline_reports[name]["validation"]["robust_score"]
            ),
            "phone_experience_worst_case_delta": float(
                phone_validation_summary["experience_mic_worst_case_reduction_db"]
                - baseline_reports[name]["phone_validation"]["experience_mic_worst_case_reduction_db"]
            ),
            "no_signal_tail_delta": float(
                no_signal_summary["worst_tail_rms_db"] - baseline_reports[name]["no_signal"]["worst_tail_rms_db"]
            ),
        }
        for name in baseline_reports
    }
    return {
        "config": cfg.__dict__,
        "metrics": train_summary,
        "validation_metrics": validation_summary,
        "phone_validation_metrics": phone_validation_summary,
        "no_signal_metrics": no_signal_summary,
        "baseline_comparisons": baseline_comparisons,
        "passed_thresholds": bool(
            train_summary["passed_thresholds"]
            and validation_summary["passed_thresholds"]
            and phone_validation_summary["passed_thresholds"]
            and no_signal_summary["passed_thresholds"]
            and validation_summary["robust_score"] >= reference_validation_score
            and phone_validation_summary["experience_mic_worst_case_reduction_db"]
            >= baseline_phone_scores["no_cancellation"]
        ),
    }


def main() -> None:
    args = parse_args()
    out_path = ROOT / "runs" / "sim_optimization.json"
    previous_state = load_previous_state(out_path)
    previous_best = previous_state["config"] if previous_state else None
    search_mode = "adaptive" if should_refine(previous_state) else "coarse"
    grid, _ = build_grid(previous_best if search_mode == "adaptive" else None)
    scenario_sets, scenario_registries = build_scenarios()
    baseline_configs = build_baseline_configs(previous_best)
    baseline_reports = evaluate_baseline_suite(baseline_configs, scenario_sets)
    screening_sets = (
        {name: limit_scenarios(scenario_sets[name], args.screening_limit) for name in ("train", "phone_validation", "no_signal")}
        if args.mode == "quick"
        else scenario_sets
    )
    quick_probe_scenarios = (
        build_quick_probe_scenarios(screening_sets)
        if args.mode == "quick"
        else []
    )
    screening_trials: list[dict] = []
    trials: list[dict] = []
    candidate_grid = list(
        itertools.product(
            grid["filter_len"],
            grid["step_size"],
            grid["leak"],
            grid["output_limit"],
        )
    )
    if args.mode == "quick":
        candidate_grid = spread_sample(candidate_grid, max(1, args.grid_limit))

    for filter_len, step_size, leak, output_limit in candidate_grid:
        cfg = SimConfig(
            duration_sec=2.0,
            filter_len=filter_len,
            step_size=step_size,
            leak=leak,
            output_limit=output_limit,
        )
        if args.mode == "quick":
            quick_probe_summary = evaluate_controller(cfg, quick_probe_scenarios)
            screening_trials.append(
                {
                    "config": cfg.__dict__,
                    "screening_metrics": quick_probe_summary,
                }
            )
            continue
        trials.append(evaluate_full_candidate(cfg, scenario_sets, baseline_reports))

    if args.mode == "quick":
        screening_trials.sort(
            key=lambda t: (
                bool(t["screening_metrics"]["passed_thresholds"]),
                -float(t["screening_metrics"].get("speaker_output_saturation_ratio_worst") or 0.0),
                t["screening_metrics"]["worst_case_reduction_db"],
                t["screening_metrics"]["experience_mic_worst_case_reduction_db"],
                t["screening_metrics"]["robust_score"],
            ),
            reverse=True,
        )
        shortlisted = quick_shortlist(screening_trials, args.top_k)
        shortlisted_trials = [
            {
                **evaluate_full_candidate(SimConfig(**t["config"]), scenario_sets, baseline_reports),
                "screening_metrics": t["screening_metrics"],
            }
            for t in shortlisted
        ]
        shortlisted_trials.sort(key=candidate_sort_key, reverse=True)
        out = {
            "search_mode": search_mode,
            "run_mode": args.mode,
            "screening_limit": args.screening_limit,
            "top_k": args.top_k,
            "grid_limit": args.grid_limit,
            "previous_best_config": previous_best,
            "previous_state": previous_state,
            "scenario_registries": scenario_registries,
            "screening_sets": screening_sets,
            "quick_probe_scenarios": quick_probe_scenarios,
            "screened_candidates": screening_trials,
            "shortlisted_candidates": shortlisted_trials,
            "best": shortlisted_trials[0],
            "top10": shortlisted_trials[:10],
            "count": len(screening_trials),
            "screened_count": len(screening_trials),
            "shortlisted_count": len(shortlisted_trials),
        }
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
        print(json.dumps(out["best"], indent=2))
        print(f"wrote {search_mode} optimization summary to {out_path} in quick mode")
        return

    baseline_configs = build_baseline_configs(previous_best)
    baseline_reports = evaluate_baseline_suite(baseline_configs, scenario_sets)
    trials.sort(key=candidate_sort_key, reverse=True)
    out = {
        "search_mode": search_mode,
        "run_mode": args.mode,
        "screening_limit": None,
        "top_k": None,
        "grid_limit": None,
        "previous_best_config": previous_best,
        "previous_state": previous_state,
        "scenario_registries": scenario_registries,
        "scenario_sets": scenario_sets,
        "baseline_reports": baseline_reports,
        "best": trials[0],
        "top10": trials[:10],
        "count": len(trials),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out["best"], indent=2))
    print(f"wrote {search_mode} optimization summary to {out_path} in full mode")


if __name__ == "__main__":
    main()
