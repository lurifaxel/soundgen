#!/usr/bin/env python3
"""Run phone-feedback quiet-spot validation across the target low frequencies."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.phone_noise_lab import resolve_sounddevice_output_device_spec


def parse_float_list(value: str) -> list[float]:
    return [float(part.strip()) for part in value.split(",") if part.strip()]


def latest_run_dir(base_dir: Path) -> Path:
    candidates = [path for path in base_dir.iterdir() if path.is_dir()]
    if not candidates:
        raise FileNotFoundError(f"no run subdirectory found under {base_dir}")
    candidates.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    return candidates[0]


def build_trial_command(args: argparse.Namespace, *, frequency_hz: float, output_dir: Path) -> list[str]:
    script = Path(__file__).resolve().parent / "run_phone_quiet_spot_search.py"
    return [
        sys.executable,
        str(script),
        "--source-output-device",
        str(args.source_output_device),
        "--anti-output-device",
        str(args.anti_output_device),
        "--server-url",
        args.server_url,
        "--source-frequency-hz",
        str(frequency_hz),
        "--source-amplitude",
        str(args.source_amplitude),
        "--source-sample-rate",
        str(args.source_sample_rate),
        "--anti-sample-rate",
        str(args.anti_sample_rate),
        "--initial-anti-frequency-hz",
        str(frequency_hz),
        "--search-frequencies-hz",
        args.search_frequencies_hz,
        "--search-amplitudes",
        args.search_amplitudes,
        "--search-phases-deg",
        args.search_phases_deg,
        "--search-mode",
        args.search_mode,
        "--adaptive-rounds",
        str(args.adaptive_rounds),
        "--adaptive-frequency-step-hz",
        str(args.adaptive_frequency_step_hz),
        "--adaptive-amplitude-step",
        str(args.adaptive_amplitude_step),
        "--adaptive-phase-step-deg",
        str(args.adaptive_phase_step_deg),
        "--adaptive-step-decay",
        str(args.adaptive_step_decay),
        "--min-search-frequency-hz",
        str(args.min_search_frequency_hz),
        "--max-search-frequency-hz",
        str(args.max_search_frequency_hz),
        "--min-search-amplitude",
        str(args.min_search_amplitude),
        "--max-search-amplitude",
        str(args.max_search_amplitude),
        "--source-warmup-sec",
        str(args.source_warmup_sec),
        "--settle-sec",
        str(args.settle_sec),
        "--score-sec",
        str(args.score_sec),
        "--baseline-sec",
        str(args.baseline_sec),
        "--final-hold-sec",
        str(args.final_hold_sec),
        "--final-control-sec",
        str(args.final_control_sec),
        "--target-reduction-db",
        str(args.target_reduction_db),
        "--required-success-sec",
        str(args.required_success_sec),
        "--max-instant-worsening-db",
        str(args.max_instant_worsening_db),
        "--max-peak-dbfs",
        str(args.max_peak_dbfs),
        "--poll-sec",
        str(args.poll_sec),
        "--output-dir",
        str(output_dir),
        "--interleave-control",
    ]


def summarize_report(frequency_hz: float, run_dir: Path, report: dict[str, Any]) -> dict[str, Any]:
    success_gate = report.get("success_gate") if isinstance(report.get("success_gate"), dict) else {}
    final_score = report.get("final_score") if isinstance(report.get("final_score"), dict) else {}
    best_score = report.get("best_score") if isinstance(report.get("best_score"), dict) else {}
    return {
        "frequency_hz": frequency_hz,
        "run_dir": str(run_dir),
        "ok": bool(success_gate.get("ok")),
        "failed_checks": success_gate.get("failed_checks", []),
        "final_reduction_db": final_score.get("reduction_db"),
        "best_reduction_db": best_score.get("reduction_db"),
        "best_candidate": best_score.get("candidate"),
        "success_gate": success_gate,
        "report": str(run_dir / "report.json"),
    }


def summarize_suite(trials: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "trial_count": len(trials),
        "passed_count": sum(1 for trial in trials if trial.get("ok")),
        "all_passed": bool(trials) and all(bool(trial.get("ok")) for trial in trials),
        "trials": trials,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frequencies-hz", default="80,140,200")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--source-output-device", required=True)
    parser.add_argument("--anti-output-device", required=True)
    parser.add_argument("--source-amplitude", type=float, default=0.16)
    parser.add_argument("--source-sample-rate", type=int, default=44100)
    parser.add_argument("--anti-sample-rate", type=int, default=48000)
    parser.add_argument("--search-frequencies-hz", default="auto")
    parser.add_argument("--search-amplitudes", default="0.03,0.06,0.09")
    parser.add_argument("--search-phases-deg", default="0,90,180,270")
    parser.add_argument("--search-mode", choices=("grid", "adaptive"), default="adaptive")
    parser.add_argument("--adaptive-rounds", type=int, default=2)
    parser.add_argument("--adaptive-frequency-step-hz", type=float, default=10.0)
    parser.add_argument("--adaptive-amplitude-step", type=float, default=0.03)
    parser.add_argument("--adaptive-phase-step-deg", type=float, default=45.0)
    parser.add_argument("--adaptive-step-decay", type=float, default=0.5)
    parser.add_argument("--min-search-frequency-hz", type=float, default=40.0)
    parser.add_argument("--max-search-frequency-hz", type=float, default=260.0)
    parser.add_argument("--min-search-amplitude", type=float, default=0.0)
    parser.add_argument("--max-search-amplitude", type=float, default=0.18)
    parser.add_argument("--source-warmup-sec", type=float, default=5.0)
    parser.add_argument("--settle-sec", type=float, default=0.8)
    parser.add_argument("--score-sec", type=float, default=1.2)
    parser.add_argument("--baseline-sec", type=float, default=2.0)
    parser.add_argument("--final-hold-sec", type=float, default=10.0)
    parser.add_argument("--final-control-sec", type=float, default=10.0)
    parser.add_argument("--target-reduction-db", type=float, default=10.0)
    parser.add_argument("--required-success-sec", type=float, default=10.0)
    parser.add_argument("--max-instant-worsening-db", type=float, default=1.0)
    parser.add_argument("--max-peak-dbfs", type=float, default=-3.0)
    parser.add_argument("--poll-sec", type=float, default=0.25)
    parser.add_argument("--output-dir", default="runs/phone_quiet_spot_suite")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    started_at = datetime.now(timezone.utc)
    suite_dir = Path(args.output_dir) / started_at.strftime("%Y%m%d-%H%M%S_phone_quiet_spot_suite")
    suite_dir.mkdir(parents=True, exist_ok=True)
    source_device_index, source_device_name = resolve_sounddevice_output_device_spec(
        args.source_output_device,
        role="source",
    )
    anti_device_index, anti_device_name = resolve_sounddevice_output_device_spec(
        args.anti_output_device,
        role="anti",
    )
    if source_device_index == anti_device_index:
        raise SystemExit(
            "source and anti output devices resolve to the same physical output; "
            f"source={args.source_output_device!r}->{source_device_index}:{source_device_name}, "
            f"anti={args.anti_output_device!r}->{anti_device_index}:{anti_device_name}"
        )
    frequencies = parse_float_list(args.frequencies_hz)
    trials: list[dict[str, Any]] = []

    for frequency_hz in frequencies:
        trial_output_dir = suite_dir / f"{int(frequency_hz)}hz"
        trial_output_dir.mkdir(parents=True, exist_ok=True)
        cmd = build_trial_command(args, frequency_hz=frequency_hz, output_dir=trial_output_dir)
        print("running:", " ".join(cmd), flush=True)
        subprocess.run(cmd, check=True)
        run_dir = latest_run_dir(trial_output_dir)
        report_path = run_dir / "report.json"
        report = json.loads(report_path.read_text())
        trials.append(summarize_report(frequency_hz, run_dir, report))

    summary = summarize_suite(trials)
    summary["started_utc"] = started_at.isoformat()
    summary["suite_dir"] = str(suite_dir)
    summary["frequencies_hz"] = frequencies
    summary["summary_path"] = str(suite_dir / "summary.json")
    (suite_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2), flush=True)
    return 0 if summary["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
