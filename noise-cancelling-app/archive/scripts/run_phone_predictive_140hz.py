#!/usr/bin/env python3
"""Run the quiet 140 Hz predictive tracker as a single bounded experiment."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WRAPPER = ROOT / "scripts" / "run_phone_experiment.py"
QUIET_SPOT_SCRIPT = ROOT / "scripts" / "run_phone_quiet_spot_search.py"
DEFAULT_SOURCE_AMPLITUDE = 0.06


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-output-device", default="JBL Flip 6")
    parser.add_argument("--anti-output-device", default="MacBook Pro Speakers")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument(
        "--experiment-run-root",
        default="runs/phone_predictive_140hz",
        help="Root directory where the wrapped predictive experiment writes its run subdirectory.",
    )
    parser.add_argument("--summary-file", default=None)
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--source-amplitude", type=float, default=DEFAULT_SOURCE_AMPLITUDE)
    parser.add_argument("--diagnostic-anti-amplitude", type=float, default=0.018)
    parser.add_argument("--search-amplitudes", default="0.07,0.09,0.11")
    parser.add_argument("--search-phases-deg", default="240,250,260,270")
    parser.add_argument("--spsa-rounds", type=int, default=2)
    parser.add_argument("--baseline-sec", type=float, default=1.0)
    parser.add_argument("--score-sec", type=float, default=1.0)
    parser.add_argument("--confirmation-candidates", type=int, default=1)
    parser.add_argument("--confirmation-repeats", type=int, default=1)
    parser.add_argument("--confirmation-score-sec", type=float, default=1.0)
    parser.add_argument("--final-hold-sec", type=float, default=2.0)
    parser.add_argument("--final-hold-predictive-horizon-sec", type=float, default=0.15)
    parser.add_argument("--final-hold-predictive-amplitude-step", type=float, default=0.0025)
    parser.add_argument("--source-frequency-hz", type=float, default=140.0)
    return parser.parse_args()


def build_command(args: argparse.Namespace) -> list[str]:
    return [
        sys.executable,
        str(WRAPPER),
        "--source-output-device",
        args.source_output_device,
        "--anti-output-device",
        args.anti_output_device,
        "--server-url",
        args.server_url,
        "--experiment-run-root",
        args.experiment_run_root,
        "--diagnostic-source-amplitude",
        f"{args.source_amplitude:g}",
        "--diagnostic-anti-amplitude",
        f"{args.diagnostic_anti_amplitude:g}",
        *(["--summary-file", args.summary_file] if args.summary_file else []),
        *(["--verbose"] if args.verbose else []),
        "--",
        sys.executable,
        str(QUIET_SPOT_SCRIPT),
        "--source-output-device",
        args.source_output_device,
        "--anti-output-device",
        args.anti_output_device,
        "--server-url",
        args.server_url,
        "--output-dir",
        args.experiment_run_root,
        "--source-frequency-hz",
        f"{args.source_frequency_hz:g}",
        "--source-amplitude",
        f"{args.source_amplitude:g}",
        "--skip-source-calibration",
        "--search-frequencies-hz",
        "140",
        "--search-mode",
        "spsa",
        "--search-amplitudes",
        args.search_amplitudes,
        "--search-phases-deg",
        args.search_phases_deg,
        "--spsa-rounds",
        str(args.spsa_rounds),
        "--baseline-sec",
        f"{args.baseline_sec:g}",
        "--score-sec",
        f"{args.score_sec:g}",
        "--confirmation-candidates",
        str(args.confirmation_candidates),
        "--confirmation-repeats",
        str(args.confirmation_repeats),
        "--confirmation-score-sec",
        f"{args.confirmation_score_sec:g}",
        "--final-hold-sec",
        f"{args.final_hold_sec:g}",
        "--final-hold-predictive-track",
        "--final-hold-predictive-horizon-sec",
        f"{args.final_hold_predictive_horizon_sec:g}",
        "--final-hold-predictive-amplitude-step",
        f"{args.final_hold_predictive_amplitude_step:g}",
        "--interleave-control",
    ]


def main() -> int:
    args = parse_args()
    cmd = build_command(args)
    print("running:", " ".join(cmd), flush=True)
    return subprocess.run(cmd, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
