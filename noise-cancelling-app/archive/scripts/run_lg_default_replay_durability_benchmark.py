#!/usr/bin/env python3
"""Run the LG default hold benchmark using replay-selected durable settings."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
BENCHMARK_SCRIPT = ROOT / "scripts" / "run_lg_default_hold_margin_benchmark.py"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay-report", required=True, help="Replay report.json with selected_durability_matrix_cell.")
    parser.add_argument("--source-output-device", required=True)
    parser.add_argument("--anti-output-device", required=True)
    parser.add_argument("--output-dir", default="runs/lg_default_replay_durability_benchmark")
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--public-base-url", default="http://127.0.0.1:8765")
    parser.add_argument("--mac-output", default="MacBook Pro Speakers")
    parser.add_argument("--mac-output-volume", type=int, default=70)
    parser.add_argument("--candidate-final-hold-relock-rounds", type=int, default=1)
    parser.add_argument("--candidate-final-hold-lock-amplitude-step", type=float, default=0.0025)
    parser.add_argument("--candidate-final-hold-lock-phase-step-deg", type=float, default=2.0)
    parser.add_argument("--candidate-final-hold-predictive-horizon-sec", type=float, default=0.2)
    parser.add_argument("--candidate-final-hold-predictive-amplitude-step", type=float, default=0.004)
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


def selected_durability_settings(replay_report: dict[str, Any]) -> dict[str, Any]:
    selected = replay_report.get("selected_durability_matrix_cell")
    if not isinstance(selected, dict):
        selected = replay_report.get("selected_matrix_cell")
    if not isinstance(selected, dict):
        raise ValueError("replay report must include selected_durability_matrix_cell or selected_matrix_cell")
    settings = selected.get("settings")
    if not isinstance(settings, dict):
        raise ValueError("selected replay cell must include settings")
    return settings


def main() -> int:
    args = parse_args()
    replay_report_path = Path(args.replay_report)
    replay_report = read_json(replay_report_path)
    settings = selected_durability_settings(replay_report)

    benchmark_cmd = [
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
        "--repeats",
        str(args.repeats),
        "--candidate-final-hold-relock-rounds",
        str(args.candidate_final_hold_relock_rounds),
        "--candidate-final-hold-lock-amplitude-step",
        str(args.candidate_final_hold_lock_amplitude_step),
        "--candidate-final-hold-lock-phase-step-deg",
        str(args.candidate_final_hold_lock_phase_step_deg),
        "--candidate-final-hold-predictive-track",
        "--candidate-final-hold-predictive-horizon-sec",
        str(args.candidate_final_hold_predictive_horizon_sec),
        "--candidate-final-hold-predictive-amplitude-step",
        str(args.candidate_final_hold_predictive_amplitude_step),
        "--candidate-final-hold-predictive-min-confidence-db",
        str(float(settings.get("min_confidence_db", 0.25))),
        "--candidate-final-hold-predictive-min-stability-score",
        str(float(settings.get("min_stability_score", 0.0))),
        "--candidate-final-hold-predictive-complex-gain",
        str(float(settings.get("complex_gain", 0.75))),
        "--candidate-final-hold-anti-floor",
        str(args.candidate_final_hold_anti_floor),
        "--output-dir",
        str(args.output_dir),
    ]
    run_command(benchmark_cmd, label="lg-default-replay-durability-benchmark")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
