#!/usr/bin/env python3
"""Sweep a small set of LG hold profiles and confirm the best candidate."""

from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
BENCHMARK_SCRIPT = ROOT / "scripts" / "run_lg_default_hold_margin_benchmark.py"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-output-device", required=True)
    parser.add_argument("--anti-output-device", required=True)
    parser.add_argument("--output-dir", default="runs/lg_default_hold_margin_sweep")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--public-base-url", default="http://127.0.0.1:8765")
    parser.add_argument("--mac-output", default="MacBook Pro Speakers")
    parser.add_argument("--mac-output-volume", type=int, default=70)
    parser.add_argument("--sweep-repeats", type=int, default=1)
    parser.add_argument("--confirm-repeats", type=int, default=3)
    return parser.parse_args()


def run_command(cmd: list[str], *, label: str) -> None:
    print(f"[{label}] running", flush=True)
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        if result.stdout:
            print(f"[{label}] stdout:\n{result.stdout}", flush=True)
        if result.stderr:
            print(f"[{label}] stderr:\n{result.stderr}", flush=True)
        raise subprocess.CalledProcessError(result.returncode, cmd, output=result.stdout, stderr=result.stderr)


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def latest_run_dir(base_dir: Path) -> Path:
    candidates = [path for path in base_dir.iterdir() if path.is_dir()]
    if not candidates:
        raise FileNotFoundError(f"no run subdirectory found under {base_dir}")
    candidates.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    return candidates[0]


def numeric_stats(values: list[float]) -> dict[str, float | None]:
    if not values:
        return {"mean": None, "min": None, "max": None, "std": None}
    return {
        "mean": float(statistics.mean(values)),
        "min": float(min(values)),
        "max": float(max(values)),
        "std": float(statistics.pstdev(values)) if len(values) > 1 else 0.0,
    }


def candidate_presets() -> list[dict[str, Any]]:
    return [
        {
            "name": "reloc-only",
            "candidate_final_hold_relock_rounds": 1,
            "candidate_final_hold_lock_amplitude_step": 0.003,
            "candidate_final_hold_lock_phase_step_deg": 3.0,
            "candidate_final_hold_predictive_track": False,
        },
        {
            "name": "predictive-tight",
            "candidate_final_hold_relock_rounds": 1,
            "candidate_final_hold_lock_amplitude_step": 0.0015,
            "candidate_final_hold_lock_phase_step_deg": 2.0,
            "candidate_final_hold_predictive_track": True,
            "candidate_final_hold_predictive_horizon_sec": 0.05,
            "candidate_final_hold_predictive_amplitude_step": 0.0015,
            "candidate_final_hold_predictive_min_confidence_db": 8.0,
            "candidate_final_hold_anti_floor": 0.018,
        },
        {
            "name": "predictive-medium",
            "candidate_final_hold_relock_rounds": 1,
            "candidate_final_hold_lock_amplitude_step": 0.0025,
            "candidate_final_hold_lock_phase_step_deg": 2.0,
            "candidate_final_hold_predictive_track": True,
            "candidate_final_hold_predictive_horizon_sec": 0.1,
            "candidate_final_hold_predictive_amplitude_step": 0.0025,
            "candidate_final_hold_predictive_min_confidence_db": 4.5,
            "candidate_final_hold_anti_floor": 0.018,
        },
        {
            "name": "predictive-balanced",
            "candidate_final_hold_relock_rounds": 2,
            "candidate_final_hold_lock_amplitude_step": 0.003,
            "candidate_final_hold_lock_phase_step_deg": 2.0,
            "candidate_final_hold_predictive_track": True,
            "candidate_final_hold_predictive_horizon_sec": 0.15,
            "candidate_final_hold_predictive_amplitude_step": 0.003,
            "candidate_final_hold_predictive_min_confidence_db": 1.5,
            "candidate_final_hold_anti_floor": 0.018,
        },
        {
            "name": "predictive-loose",
            "candidate_final_hold_relock_rounds": 2,
            "candidate_final_hold_lock_amplitude_step": 0.0025,
            "candidate_final_hold_lock_phase_step_deg": 2.0,
            "candidate_final_hold_predictive_track": True,
            "candidate_final_hold_predictive_horizon_sec": 0.2,
            "candidate_final_hold_predictive_amplitude_step": 0.004,
            "candidate_final_hold_predictive_min_confidence_db": 0.25,
            "candidate_final_hold_anti_floor": 0.018,
        },
    ]


def benchmark_command(args: argparse.Namespace, output_dir: Path, *, repeats: int, preset: dict[str, Any]) -> list[str]:
    cmd = [
        sys.executable,
        str(BENCHMARK_SCRIPT),
        "--source-output-device",
        args.source_output_device,
        "--anti-output-device",
        args.anti_output_device,
        "--server-url",
        args.server_url,
        "--public-base-url",
        args.public_base_url,
        "--mac-output",
        args.mac_output,
        "--mac-output-volume",
        str(args.mac_output_volume),
        "--output-dir",
        str(output_dir),
        "--repeats",
        str(repeats),
    ]
    for key, value in preset.items():
        if key == "name":
            continue
        flag = f"--{key.replace('_', '-')}"
        if isinstance(value, bool):
            if value:
                cmd.append(flag)
        else:
            cmd.extend([flag, str(value)])
    return cmd


def extract_summary(run_dir: Path) -> dict[str, Any]:
    summary_path = run_dir / "summary.json"
    if not summary_path.exists():
        raise FileNotFoundError(f"missing summary.json in {run_dir}")
    return read_json(summary_path)


def summarize_trial(preset: dict[str, Any], run_dir: Path, summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": preset["name"],
        "run_dir": str(run_dir),
        "summary_json": str(run_dir / "summary.json"),
        "report_json": str(run_dir / "report.json"),
        "candidate_minus_canonical_final_hold_reduction_mean_db": summary.get("candidate_minus_canonical_final_hold_reduction_mean_db"),
        "candidate_final_hold_reduction_mean_db": summary.get("candidate_final_hold_reduction_mean_db"),
        "canonical_final_hold_reduction_mean_db": summary.get("canonical_final_hold_reduction_mean_db"),
        "passes_benchmark": summary.get("passes_benchmark"),
        "passes_stronger_target": summary.get("passes_stronger_target"),
        "candidate_final_hold_relock_rounds": summary.get("candidate_final_hold_relock_rounds"),
        "candidate_final_hold_predictive_track": summary.get("candidate_final_hold_predictive_track"),
        "candidate_final_hold_predictive_horizon_sec": summary.get("candidate_final_hold_predictive_horizon_sec"),
        "candidate_final_hold_predictive_amplitude_step": summary.get("candidate_final_hold_predictive_amplitude_step"),
        "candidate_final_hold_predictive_min_confidence_db": summary.get("candidate_final_hold_predictive_min_confidence_db"),
    }


def aggregate_trials(trials: list[dict[str, Any]]) -> dict[str, Any]:
    def trial_delta_mean(trial: dict[str, Any]) -> float:
        delta_stats = trial.get("candidate_minus_canonical_final_hold_reduction_mean_db")
        if not isinstance(delta_stats, dict):
            return float("-inf")
        value = delta_stats.get("mean")
        if not isinstance(value, (int, float)):
            return float("-inf")
        return float(value)

    deltas = [
        trial_delta_mean(trial)
        for trial in trials
        if isinstance(trial.get("candidate_minus_canonical_final_hold_reduction_mean_db"), dict)
        and isinstance(trial["candidate_minus_canonical_final_hold_reduction_mean_db"].get("mean"), (int, float))
    ]
    return {
        "trial_count": len(trials),
        "positive_trial_count": sum(1 for delta in deltas if delta > 0.0),
        "positive_mean_trial_count": sum(1 for trial in trials if isinstance(trial.get("passes_benchmark"), bool) and trial["passes_benchmark"]),
        "best_trial_name": max(trials, key=trial_delta_mean)["name"] if trials else None,
        "best_candidate_minus_canonical_final_hold_reduction_mean_db": numeric_stats(deltas),
        "trials": trials,
    }


def main() -> int:
    args = parse_args()
    started_at = datetime.now(timezone.utc)
    output_root = Path(args.output_dir) / started_at.strftime("%Y%m%d-%H%M%S_lg_default_hold_margin_sweep")
    output_root.mkdir(parents=True, exist_ok=True)

    trials: list[dict[str, Any]] = []
    for index, preset in enumerate(candidate_presets(), start=1):
        trial_dir = output_root / f"trial_{index:02d}_{preset['name']}"
        trial_dir.mkdir(parents=True, exist_ok=True)
        cmd = benchmark_command(args, trial_dir, repeats=max(1, int(args.sweep_repeats)), preset=preset)
        run_command(cmd, label=f"sweep_{index:02d}_{preset['name']}")
        run_dir = latest_run_dir(trial_dir)
        summary = extract_summary(run_dir)
        trials.append(summarize_trial(preset, run_dir, summary))

    sweep_summary = {
        "created_utc": started_at.isoformat(),
        "output_dir": str(output_root),
        **aggregate_trials(trials),
    }

    def trial_delta_mean(trial: dict[str, Any]) -> float:
        delta_stats = trial.get("candidate_minus_canonical_final_hold_reduction_mean_db")
        if not isinstance(delta_stats, dict):
            return float("-inf")
        value = delta_stats.get("mean")
        if not isinstance(value, (int, float)):
            return float("-inf")
        return float(value)

    best_trial = max(trials, key=trial_delta_mean) if trials else None

    confirm_summary: dict[str, Any] | None = None
    if best_trial is not None:
        best_preset = next(preset for preset in candidate_presets() if preset["name"] == best_trial["name"])
        confirm_dir = output_root / "confirmation"
        confirm_dir.mkdir(parents=True, exist_ok=True)
        confirm_cmd = benchmark_command(args, confirm_dir, repeats=max(1, int(args.confirm_repeats)), preset=best_preset)
        run_command(confirm_cmd, label=f"confirm_{best_preset['name']}")
        confirm_run_dir = latest_run_dir(confirm_dir)
        confirm_summary = extract_summary(confirm_run_dir)
        sweep_summary["confirmation"] = {
            "run_dir": str(confirm_run_dir),
            "summary_json": str(confirm_run_dir / "summary.json"),
            "report_json": str(confirm_run_dir / "report.json"),
            "passes_benchmark": confirm_summary.get("passes_benchmark"),
            "passes_stronger_target": confirm_summary.get("passes_stronger_target"),
            "candidate_minus_canonical_final_hold_reduction_mean_db": confirm_summary.get("candidate_minus_canonical_final_hold_reduction_mean_db"),
            "candidate_final_hold_reduction_mean_db": confirm_summary.get("candidate_final_hold_reduction_mean_db"),
            "canonical_final_hold_reduction_mean_db": confirm_summary.get("canonical_final_hold_reduction_mean_db"),
        }
        sweep_summary["passes_benchmark"] = bool(confirm_summary.get("passes_benchmark"))
        sweep_summary["passes_stronger_target"] = bool(confirm_summary.get("passes_stronger_target"))
    else:
        sweep_summary["passes_benchmark"] = False
        sweep_summary["passes_stronger_target"] = False

    summary_path = output_root / "summary.json"
    summary_path.write_text(json.dumps(sweep_summary, indent=2) + "\n", encoding="utf-8")
    (output_root / "report.json").write_text(json.dumps(sweep_summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(sweep_summary, indent=2), flush=True)
    return 0 if sweep_summary["passes_benchmark"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
