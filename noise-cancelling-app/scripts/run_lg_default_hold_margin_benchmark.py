#!/usr/bin/env python3
"""Compare a candidate LG hold profile against the canonical benchmark."""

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
BASELINE_SCRIPT = ROOT / "scripts" / "run_lg_default_source_cancellation_baseline.py"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-output-device", required=True)
    parser.add_argument("--anti-output-device", required=True)
    parser.add_argument("--output-dir", default="runs/lg_default_hold_margin_benchmark")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--public-base-url", default="http://127.0.0.1:8765")
    parser.add_argument("--mac-output", default="MacBook Pro Speakers")
    parser.add_argument("--mac-output-volume", type=int, default=70)
    parser.add_argument("--candidate-final-hold-relock-rounds", type=int, default=2)
    parser.add_argument("--candidate-final-hold-lock-amplitude-step", type=float, default=0.0025)
    parser.add_argument("--candidate-final-hold-lock-phase-step-deg", type=float, default=2.0)
    parser.add_argument("--candidate-final-hold-predictive-track", action="store_true")
    parser.add_argument("--candidate-final-hold-predictive-horizon-sec", type=float, default=0.2)
    parser.add_argument("--candidate-final-hold-predictive-amplitude-step", type=float, default=0.004)
    parser.add_argument("--candidate-final-hold-predictive-min-confidence-db", type=float, default=0.25)
    parser.add_argument("--candidate-final-hold-predictive-min-stability-score", type=float, default=0.0)
    parser.add_argument("--candidate-final-hold-predictive-complex-gain", type=float, default=0.75)
    parser.add_argument("--candidate-final-hold-anti-floor", type=float, default=0.018)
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


def numeric_stddev(values: list[float]) -> float | None:
    if len(values) < 2:
        return None
    return float(statistics.pstdev(values))


def summarize_report(report: dict[str, Any]) -> dict[str, Any]:
    baseline_score = report.get("baseline_score") if isinstance(report.get("baseline_score"), dict) else {}
    best_score = report.get("best_score") if isinstance(report.get("best_score"), dict) else {}
    confirmed = report.get("confirmed_best_summary") if isinstance(report.get("confirmed_best_summary"), dict) else {}
    final_score = report.get("final_score") if isinstance(report.get("final_score"), dict) else {}
    success_gate = report.get("success_gate") if isinstance(report.get("success_gate"), dict) else {}
    confirmation_scores = confirmed.get("scores") if isinstance(confirmed.get("scores"), list) else []
    confirmation_reduction_values = [
        float(score["reduction_db"])
        for score in confirmation_scores
        if isinstance(score, dict) and isinstance(score.get("reduction_db"), (int, float))
    ]
    confirmation_tone_reduction_values = [
        float(score["tone_reduction_db"])
        for score in confirmation_scores
        if isinstance(score, dict) and isinstance(score.get("tone_reduction_db"), (int, float))
    ]
    final_segments = final_score.get("segment_summary") if isinstance(final_score.get("segment_summary"), list) else []
    final_hold_reduction_values = []
    final_hold_tone_reduction_values = []
    for segment in final_segments:
        if not isinstance(segment, dict):
            continue
        candidate = segment.get("candidate") if isinstance(segment.get("candidate"), dict) else {}
        control = segment.get("control") if isinstance(segment.get("control"), dict) else {}
        candidate_rms = candidate.get("rms_mean_dbfs") if isinstance(candidate, dict) else None
        control_rms = control.get("rms_mean_dbfs") if isinstance(control, dict) else None
        candidate_tone = candidate.get("tone_mag_mean_dbfs") if isinstance(candidate, dict) else None
        control_tone = control.get("tone_mag_mean_dbfs") if isinstance(control, dict) else None
        if isinstance(candidate_rms, (int, float)) and isinstance(control_rms, (int, float)):
            final_hold_reduction_values.append(float(control_rms) - float(candidate_rms))
        if isinstance(candidate_tone, (int, float)) and isinstance(control_tone, (int, float)):
            final_hold_tone_reduction_values.append(float(control_tone) - float(candidate_tone))
    return {
        "baseline_rms_dbfs": baseline_score.get("rms_mean_dbfs"),
        "baseline_tone_mag_dbfs": baseline_score.get("tone_mag_mean_dbfs"),
        "best_candidate": best_score.get("candidate"),
        "best_reduction_db": best_score.get("reduction_db"),
        "best_tone_reduction_db": best_score.get("tone_reduction_db"),
        "confirmed_candidate": confirmed.get("candidate"),
        "confirmation_count": confirmed.get("repeat_count"),
        "confirmation_reduction_mean_db": confirmed.get("reduction_mean_db"),
        "confirmation_reduction_min_db": confirmed.get("reduction_min_db"),
        "confirmation_reduction_max_db": confirmed.get("reduction_max_db"),
        "confirmation_reduction_std_db": numeric_stddev(confirmation_reduction_values),
        "confirmation_rms_mean_dbfs": confirmed.get("rms_mean_dbfs"),
        "confirmation_tone_reduction_std_db": numeric_stddev(confirmation_tone_reduction_values),
        "final_candidate": final_score.get("candidate"),
        "final_candidate_rms_dbfs": final_score.get("rms_mean_dbfs"),
        "final_control_candidate": (final_score.get("local_control_score") or {}).get("candidate") if isinstance(final_score.get("local_control_score"), dict) else None,
        "final_control_rms_dbfs": (final_score.get("local_control_score") or {}).get("rms_mean_dbfs") if isinstance(final_score.get("local_control_score"), dict) else None,
        "final_control_tone_mag_dbfs": (final_score.get("local_control_score") or {}).get("tone_mag_mean_dbfs") if isinstance(final_score.get("local_control_score"), dict) else None,
        "final_hold_reduction_mean_db": final_score.get("reduction_db"),
        "final_hold_reduction_min_db": min(final_hold_reduction_values) if final_hold_reduction_values else None,
        "final_hold_reduction_max_db": max(final_hold_reduction_values) if final_hold_reduction_values else None,
        "final_hold_reduction_std_db": numeric_stddev(final_hold_reduction_values),
        "final_hold_tone_reduction_std_db": numeric_stddev(final_hold_tone_reduction_values),
        "success_gate_ok": success_gate.get("ok"),
        "success_gate_failed_checks": success_gate.get("failed_checks"),
        "success_gate_reason": success_gate.get("reason"),
    }


def run_baseline_variant(
    args: argparse.Namespace,
    output_dir: Path,
    *,
    label: str,
    relock_rounds: int,
    relock_amp_step: float,
    relock_phase_step_deg: float,
    predictive_track: bool = False,
) -> tuple[Path, dict[str, Any]]:
    baseline_cmd = [
        sys.executable,
        str(BASELINE_SCRIPT),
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
        "--final-control-sec",
        "10",
        "--final-hold-segment-sec",
        "10",
        "--final-hold-relock-rounds",
        str(relock_rounds),
        "--final-hold-lock-amplitude-step",
        str(relock_amp_step),
        "--final-hold-lock-phase-step-deg",
        str(relock_phase_step_deg),
        "--output-dir",
        str(output_dir),
    ]
    if predictive_track:
            baseline_cmd[baseline_cmd.index("--output-dir"):baseline_cmd.index("--output-dir")] = [
                "--final-hold-predictive-track",
                "--final-hold-predictive-horizon-sec",
                str(args.candidate_final_hold_predictive_horizon_sec),
                "--final-hold-predictive-amplitude-step",
                str(args.candidate_final_hold_predictive_amplitude_step),
                "--final-hold-predictive-min-confidence-db",
                str(args.candidate_final_hold_predictive_min_confidence_db),
                "--final-hold-predictive-min-stability-score",
                str(args.candidate_final_hold_predictive_min_stability_score),
                "--final-hold-predictive-complex-gain",
                str(args.candidate_final_hold_predictive_complex_gain),
                "--final-hold-anti-floor",
                str(args.candidate_final_hold_anti_floor),
            ]
    run_command(baseline_cmd, label=label)
    run_dir = latest_run_dir(output_dir)
    summary_path = run_dir / "summary.json"
    if not summary_path.exists():
        raise FileNotFoundError(f"missing summary.json in {run_dir}")
    run_summary = read_json(summary_path)
    return run_dir, run_summary


def summarize_run(run_summary: dict[str, Any], run_dir: Path) -> dict[str, Any]:
    summary = run_summary.get("summary") if isinstance(run_summary.get("summary"), dict) else {}
    baseline_rms_dbfs = summary.get("baseline_rms_dbfs")
    final_candidate_rms_dbfs = summary.get("final_candidate_rms_dbfs")
    baseline_minus_candidate_final_hold_reduction_db = (
        float(baseline_rms_dbfs) - float(final_candidate_rms_dbfs)
        if isinstance(baseline_rms_dbfs, (int, float)) and isinstance(final_candidate_rms_dbfs, (int, float))
        else None
    )
    return {
        "run_dir": str(run_dir),
        "summary_json": str(run_dir / "summary.json"),
        "report_json": str(run_dir / "report.json"),
        "baseline_rms_dbfs": baseline_rms_dbfs,
        "baseline_tone_mag_dbfs": summary.get("baseline_tone_mag_dbfs"),
        "final_candidate_rms_dbfs": final_candidate_rms_dbfs,
        "final_control_rms_dbfs": summary.get("final_control_rms_dbfs"),
        "final_control_tone_mag_dbfs": summary.get("final_control_tone_mag_dbfs"),
        "baseline_minus_candidate_final_hold_reduction_db": baseline_minus_candidate_final_hold_reduction_db,
        "confirmation_count": summary.get("confirmation_count"),
        "confirmation_reduction_mean_db": summary.get("confirmation_reduction_mean_db"),
        "confirmation_reduction_std_db": summary.get("confirmation_reduction_std_db"),
        "final_hold_reduction_mean_db": summary.get("final_hold_reduction_mean_db"),
        "final_hold_reduction_std_db": summary.get("final_hold_reduction_std_db"),
        "success_gate_ok": summary.get("success_gate_ok"),
        "success_gate_failed_checks": summary.get("success_gate_failed_checks"),
        "success_gate_reason": summary.get("success_gate_reason"),
    }


def numeric_or_none(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return None


def aggregate_rounds(rounds: list[dict[str, Any]]) -> dict[str, Any]:
    canonical_final_hold_means = [
        float(round_info["canonical"]["final_hold_reduction_mean_db"])
        for round_info in rounds
        if isinstance(round_info.get("canonical", {}).get("final_hold_reduction_mean_db"), (int, float))
    ]
    candidate_final_hold_means = [
        float(round_info["candidate"]["final_hold_reduction_mean_db"])
        for round_info in rounds
        if isinstance(round_info.get("candidate", {}).get("final_hold_reduction_mean_db"), (int, float))
    ]
    candidate_deltas = [
        float(round_info["candidate"]["final_hold_reduction_mean_db"]) - float(round_info["canonical"]["final_hold_reduction_mean_db"])
        for round_info in rounds
        if isinstance(round_info.get("candidate", {}).get("final_hold_reduction_mean_db"), (int, float))
        and isinstance(round_info.get("canonical", {}).get("final_hold_reduction_mean_db"), (int, float))
    ]
    candidate_baseline_deltas = [
        float(round_info["candidate"]["baseline_minus_candidate_final_hold_reduction_db"])
        for round_info in rounds
        if isinstance(round_info.get("candidate", {}).get("baseline_minus_candidate_final_hold_reduction_db"), (int, float))
    ]
    canonical_success_gates = [
        bool(round_info["canonical"]["success_gate_ok"])
        for round_info in rounds
        if round_info.get("canonical", {}).get("success_gate_ok") is not None
    ]
    candidate_success_gates = [
        bool(round_info["candidate"]["success_gate_ok"])
        for round_info in rounds
        if round_info.get("candidate", {}).get("success_gate_ok") is not None
    ]
    return {
        "round_count": len(rounds),
        "canonical_final_hold_reduction_mean_db": numeric_stats(canonical_final_hold_means),
        "candidate_final_hold_reduction_mean_db": numeric_stats(candidate_final_hold_means),
        "candidate_minus_canonical_final_hold_reduction_mean_db": numeric_stats(candidate_deltas),
        "baseline_minus_candidate_final_hold_reduction_db": numeric_stats(candidate_baseline_deltas),
        "positive_canonical_final_hold_count": sum(1 for value in canonical_final_hold_means if value > 0.0),
        "positive_candidate_final_hold_count": sum(1 for value in candidate_final_hold_means if value > 0.0),
        "positive_candidate_baseline_reduction_count": sum(1 for value in candidate_baseline_deltas if value > 0.0),
        "canonical_all_success_gates_ok": bool(canonical_success_gates) and all(canonical_success_gates),
        "candidate_all_success_gates_ok": bool(candidate_success_gates) and all(candidate_success_gates),
        "passes_benchmark": bool(candidate_deltas) and float(statistics.mean(candidate_deltas)) >= 0.5,
        "passes_stronger_target": bool(candidate_deltas) and float(statistics.mean(candidate_deltas)) >= 1.0,
        "rounds": rounds,
    }


def main() -> int:
    args = parse_args()
    started_at = datetime.now(timezone.utc)
    output_root = Path(args.output_dir) / started_at.strftime("%Y%m%d-%H%M%S_lg_default_hold_margin_benchmark")
    output_root.mkdir(parents=True, exist_ok=True)

    rounds: list[dict[str, Any]] = []
    repeat_count = max(1, int(args.repeats))
    for round_index in range(1, repeat_count + 1):
        round_dir = output_root / f"round_{round_index:02d}"
        round_dir.mkdir(parents=True, exist_ok=True)

        canonical_dir = round_dir / "canonical"
        canonical_dir.mkdir(parents=True, exist_ok=True)
        canonical_run_dir, canonical_summary = run_baseline_variant(
            args,
            canonical_dir,
            label=f"canonical_{round_index:02d}",
            relock_rounds=1,
            relock_amp_step=0.003,
            relock_phase_step_deg=3.0,
        )

        candidate_dir = round_dir / "candidate"
        candidate_dir.mkdir(parents=True, exist_ok=True)
        if args.candidate_final_hold_predictive_track:
            candidate_run_dir, candidate_summary = run_baseline_variant(
                args,
                candidate_dir,
                label=f"candidate_{round_index:02d}",
                relock_rounds=args.candidate_final_hold_relock_rounds,
                relock_amp_step=args.candidate_final_hold_lock_amplitude_step,
                relock_phase_step_deg=args.candidate_final_hold_lock_phase_step_deg,
                predictive_track=True,
            )
        else:
            candidate_run_dir, candidate_summary = run_baseline_variant(
                args,
                candidate_dir,
                label=f"candidate_{round_index:02d}",
                relock_rounds=args.candidate_final_hold_relock_rounds,
                relock_amp_step=args.candidate_final_hold_lock_amplitude_step,
                relock_phase_step_deg=args.candidate_final_hold_lock_phase_step_deg,
            )

        rounds.append(
            {
                "round": round_index,
                "canonical": summarize_run(canonical_summary, canonical_run_dir),
                "candidate": summarize_run(candidate_summary, candidate_run_dir),
                "delta": {
                    "final_hold_reduction_mean_db": (
                        numeric_or_none(candidate_summary["summary"].get("final_hold_reduction_mean_db"))
                        - numeric_or_none(canonical_summary["summary"].get("final_hold_reduction_mean_db"))
                        if numeric_or_none(candidate_summary["summary"].get("final_hold_reduction_mean_db")) is not None
                        and numeric_or_none(canonical_summary["summary"].get("final_hold_reduction_mean_db")) is not None
                        else None
                    ),
                    "confirmation_reduction_mean_db": (
                        numeric_or_none(candidate_summary["summary"].get("confirmation_reduction_mean_db"))
                        - numeric_or_none(canonical_summary["summary"].get("confirmation_reduction_mean_db"))
                        if numeric_or_none(candidate_summary["summary"].get("confirmation_reduction_mean_db")) is not None
                        and numeric_or_none(canonical_summary["summary"].get("confirmation_reduction_mean_db")) is not None
                        else None
                    ),
                },
            }
        )

    benchmark = {
        "created_utc": started_at.isoformat(),
        "output_dir": str(output_root),
        "round_count": len(rounds),
        "candidate_final_hold_relock_rounds": args.candidate_final_hold_relock_rounds,
        "candidate_final_hold_lock_amplitude_step": args.candidate_final_hold_lock_amplitude_step,
        "candidate_final_hold_lock_phase_step_deg": args.candidate_final_hold_lock_phase_step_deg,
        "candidate_final_hold_predictive_track": bool(args.candidate_final_hold_predictive_track),
        "candidate_final_hold_predictive_horizon_sec": args.candidate_final_hold_predictive_horizon_sec,
        "candidate_final_hold_predictive_amplitude_step": args.candidate_final_hold_predictive_amplitude_step,
        "candidate_final_hold_predictive_min_confidence_db": args.candidate_final_hold_predictive_min_confidence_db,
        "candidate_final_hold_anti_floor": args.candidate_final_hold_anti_floor,
        "rounds": rounds,
    }
    benchmark.update(aggregate_rounds(rounds))

    summary_path = output_root / "summary.json"
    summary_path.write_text(json.dumps(benchmark, indent=2) + "\n", encoding="utf-8")
    (output_root / "report.json").write_text(json.dumps(benchmark, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(benchmark, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
