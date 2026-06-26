#!/usr/bin/env python3
"""Run the LG default-source cancellation baseline as one bounded command."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import statistics
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PREPARE_SCRIPT = ROOT / "scripts" / "prepare_phone_testbed.py"
QUIET_SPOT_SCRIPT = ROOT / "scripts" / "run_phone_quiet_spot_search.py"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--public-base-url", default="http://127.0.0.1:8765")
    parser.add_argument("--source-output-device", required=True)
    parser.add_argument("--anti-output-device", required=True)
    parser.add_argument("--mac-output", default="MacBook Pro Speakers")
    parser.add_argument("--mac-output-volume", type=int, default=70)
    parser.add_argument("--final-hold-relock-rounds", type=int, default=1)
    parser.add_argument("--final-hold-lock-amplitude-step", type=float, default=0.003)
    parser.add_argument("--final-hold-lock-phase-step-deg", type=float, default=3.0)
    parser.add_argument("--final-hold-predictive-track", action="store_true")
    parser.add_argument("--final-hold-predictive-horizon-sec", type=float, default=0.2)
    parser.add_argument("--final-hold-predictive-amplitude-step", type=float, default=0.004)
    parser.add_argument("--final-hold-predictive-min-confidence-db", type=float, default=0.25)
    parser.add_argument("--final-hold-predictive-min-stability-score", type=float, default=0.0)
    parser.add_argument("--final-hold-predictive-complex-gain", type=float, default=0.75)
    parser.add_argument("--final-hold-anti-floor", type=float, default=0.018)
    parser.add_argument("--final-control-sec", type=float, default=10.0)
    parser.add_argument("--final-hold-segment-sec", type=float, default=10.0)
    parser.add_argument("--phone-media-volume-steps-from-min", type=int, default=None)
    parser.add_argument("--skip-phone-media-volume-calibration", action="store_true", default=False)
    parser.add_argument("--output-dir", default="runs/lg_default_source_cancellation_baseline")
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


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def latest_run_dir(base_dir: Path) -> Path:
    candidates = [path for path in base_dir.iterdir() if path.is_dir()]
    if not candidates:
        raise FileNotFoundError(f"no run subdirectory found under {base_dir}")
    candidates.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    return candidates[0]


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


def main() -> int:
    args = parse_args()
    started_at = datetime.now(timezone.utc)
    run_root = Path(args.output_dir) / started_at.strftime("%Y%m%d-%H%M%S_lg_default_source_cancellation_baseline")
    run_root.mkdir(parents=True, exist_ok=True)

    prep_root = run_root / "prep"
    quiet_root = run_root / "quiet_spot"
    prep_root.mkdir(parents=True, exist_ok=True)
    quiet_root.mkdir(parents=True, exist_ok=True)

    prep_cmd = [
        sys.executable,
        str(PREPARE_SCRIPT),
        "--run-dir",
        str(prep_root),
        "--server-url",
        args.server_url,
        "--public-base-url",
        args.public_base_url,
        "--mac-output",
        args.mac_output,
        "--mac-output-volume",
        str(args.mac_output_volume),
    ]
    if not getattr(args, "skip_phone_media_volume_calibration", False) and getattr(args, "phone_media_volume_steps_from_min", None) is not None:
        prep_cmd.extend(
            [
                "--phone-media-volume-steps-from-min",
                str(getattr(args, "phone_media_volume_steps_from_min", None)),
            ]
        )
    run_command(prep_cmd, label="prepare")

    quiet_cmd = [
        sys.executable,
        str(QUIET_SPOT_SCRIPT),
        "--server-url",
        args.server_url,
        "--source-output-device",
        args.source_output_device,
        "--anti-output-device",
        args.anti_output_device,
        "--source-frequency-hz",
        "180",
        "--source-amplitude",
        "0.04",
        "--skip-source-calibration",
        "--skip-authority-seed",
        "--seed-frequency-hz",
        "180",
        "--seed-amplitude",
        "0.02",
        "--seed-phase-deg",
        "330",
        "--search-frequencies-hz",
        "180",
        "--search-amplitudes",
        "0.015,0.02,0.025",
        "--search-phases-deg",
        "315,330,345,0,15",
        "--search-mode",
        "grid",
        "--baseline-sec",
        "0.5",
        "--score-sec",
        "0.5",
        "--final-hold-sec",
        "10",
        "--final-control-sec",
        str(args.final_control_sec),
        "--final-hold-segment-sec",
        str(args.final_hold_segment_sec),
        "--confirmation-candidates",
        "1",
        "--confirmation-repeats",
        "3",
        "--confirmation-score-sec",
        "0.5",
        "--final-hold-relock-rounds",
        str(args.final_hold_relock_rounds),
        "--final-hold-lock-amplitude-step",
        str(args.final_hold_lock_amplitude_step),
        "--final-hold-lock-phase-step-deg",
        str(args.final_hold_lock_phase_step_deg),
        "--settle-sec",
        "0.15",
        "--source-warmup-sec",
        "2.0",
        "--output-dir",
        str(quiet_root),
    ]
    if args.final_hold_predictive_track:
        quiet_cmd.extend(
            [
                "--final-hold-predictive-track",
                "--final-hold-predictive-horizon-sec",
                str(args.final_hold_predictive_horizon_sec),
                "--final-hold-predictive-amplitude-step",
                str(args.final_hold_predictive_amplitude_step),
                "--final-hold-predictive-min-confidence-db",
                str(args.final_hold_predictive_min_confidence_db),
                "--final-hold-predictive-min-stability-score",
                str(args.final_hold_predictive_min_stability_score),
                "--final-hold-predictive-complex-gain",
                str(args.final_hold_predictive_complex_gain),
                "--final-hold-anti-floor",
                str(args.final_hold_anti_floor),
            ]
        )
    run_command(quiet_cmd, label="quiet-spot")

    latest_quiet_dir = latest_run_dir(quiet_root)
    report_path = latest_quiet_dir / "report.json"
    if not report_path.exists():
        raise RuntimeError(f"quiet-spot report missing: {report_path}")
    report = read_json(report_path)

    summary = {
        "started_utc": started_at.isoformat(),
        "run_dir": str(run_root),
        "prep_run_dir": str(latest_run_dir(prep_root)),
        "quiet_spot_run_dir": str(latest_quiet_dir),
        "quiet_spot_report": str(report_path),
        "summary": summarize_report(report),
        "artifacts": {
            "prep": str(prep_root),
            "quiet_spot": str(latest_quiet_dir),
            "report": str(run_root / "report.json"),
            "summary": str(run_root / "summary.json"),
        },
    }
    write_json(run_root / "summary.json", summary)
    write_json(run_root / "report.json", summary)
    print(json.dumps(summary, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
