#!/usr/bin/env python3
"""Run the LG default-source acceptance benchmark across repeated baseline runs."""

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
    parser.add_argument("--output-dir", default="runs/lg_default_acceptance_benchmark")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--public-base-url", default="http://127.0.0.1:8765")
    parser.add_argument("--mac-output", default="MacBook Pro Speakers")
    parser.add_argument("--mac-output-volume", type=int, default=70)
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


def summarize_run(run_summary: dict[str, Any], run_dir: Path) -> dict[str, Any]:
    summary = run_summary.get("summary") if isinstance(run_summary.get("summary"), dict) else {}
    return {
        "run_dir": str(run_dir),
        "summary_json": str(run_dir / "summary.json"),
        "report_json": str(run_dir / "report.json"),
        "baseline_rms_dbfs": summary.get("baseline_rms_dbfs"),
        "baseline_tone_mag_dbfs": summary.get("baseline_tone_mag_dbfs"),
        "final_candidate_rms_dbfs": summary.get("final_candidate_rms_dbfs"),
        "final_control_rms_dbfs": summary.get("final_control_rms_dbfs"),
        "final_control_tone_mag_dbfs": summary.get("final_control_tone_mag_dbfs"),
        "confirmation_count": summary.get("confirmation_count"),
        "confirmation_reduction_mean_db": summary.get("confirmation_reduction_mean_db"),
        "confirmation_reduction_std_db": summary.get("confirmation_reduction_std_db"),
        "final_hold_reduction_mean_db": summary.get("final_hold_reduction_mean_db"),
        "final_hold_reduction_std_db": summary.get("final_hold_reduction_std_db"),
        "success_gate_ok": summary.get("success_gate_ok"),
        "success_gate_failed_checks": summary.get("success_gate_failed_checks"),
        "success_gate_reason": summary.get("success_gate_reason"),
    }


def aggregate_runs(rounds: list[dict[str, Any]]) -> dict[str, Any]:
    source_only = [
        float(round_info["baseline_rms_dbfs"])
        for round_info in rounds
        if isinstance(round_info.get("baseline_rms_dbfs"), (int, float))
    ]
    cancellation = [
        float(round_info["final_candidate_rms_dbfs"])
        for round_info in rounds
        if isinstance(round_info.get("final_candidate_rms_dbfs"), (int, float))
    ]
    control = [
        float(round_info["final_control_rms_dbfs"])
        for round_info in rounds
        if isinstance(round_info.get("final_control_rms_dbfs"), (int, float))
    ]
    confirmation_means = [
        float(round_info["confirmation_reduction_mean_db"])
        for round_info in rounds
        if isinstance(round_info.get("confirmation_reduction_mean_db"), (int, float))
    ]
    confirmation_stds = [
        float(round_info["confirmation_reduction_std_db"])
        for round_info in rounds
        if isinstance(round_info.get("confirmation_reduction_std_db"), (int, float))
    ]
    final_hold_means = [
        float(round_info["final_hold_reduction_mean_db"])
        for round_info in rounds
        if isinstance(round_info.get("final_hold_reduction_mean_db"), (int, float))
    ]
    final_hold_stds = [
        float(round_info["final_hold_reduction_std_db"])
        for round_info in rounds
        if isinstance(round_info.get("final_hold_reduction_std_db"), (int, float))
    ]
    success_gates = [
        bool(round_info["success_gate_ok"])
        for round_info in rounds
        if round_info.get("success_gate_ok") is not None
    ]
    return {
        "round_count": len(rounds),
        "source_only_rms_dbfs": numeric_stats(source_only),
        "cancellation_rms_dbfs": numeric_stats(cancellation),
        "control_rms_dbfs": numeric_stats(control),
        "confirmation_reduction_mean_db": numeric_stats(confirmation_means),
        "confirmation_reduction_std_db": numeric_stats(confirmation_stds),
        "final_hold_reduction_mean_db": numeric_stats(final_hold_means),
        "final_hold_reduction_std_db": numeric_stats(final_hold_stds),
        "positive_final_hold_count": sum(1 for value in final_hold_means if value > 0.0),
        "positive_confirmation_count": sum(1 for value in confirmation_means if value > 0.0),
        "all_success_gates_ok": bool(success_gates) and all(success_gates),
        "passes_benchmark": bool(final_hold_means) and all(value > 0.0 for value in final_hold_means),
        "rounds": rounds,
    }


def main() -> int:
    args = parse_args()
    started_at = datetime.now(timezone.utc)
    output_root = Path(args.output_dir) / started_at.strftime("%Y%m%d-%H%M%S_lg_default_acceptance_benchmark")
    output_root.mkdir(parents=True, exist_ok=True)

    rounds: list[dict[str, Any]] = []
    repeat_count = max(1, int(args.repeats))
    for round_index in range(1, repeat_count + 1):
        round_dir = output_root / f"round_{round_index:02d}"
        round_dir.mkdir(parents=True, exist_ok=True)
        baseline_dir = round_dir / "baseline"
        baseline_dir.mkdir(parents=True, exist_ok=True)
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
            "--output-dir",
            str(baseline_dir),
        ]
        run_command(baseline_cmd, label=f"baseline_{round_index:02d}")
        run_dir = latest_run_dir(baseline_dir)
        summary_path = run_dir / "summary.json"
        if not summary_path.exists():
            raise FileNotFoundError(f"missing summary.json in {run_dir}")
        run_summary = read_json(summary_path)
        rounds.append(
            {
                "round": round_index,
                **summarize_run(run_summary, run_dir),
            }
        )

    benchmark = {
        "created_utc": started_at.isoformat(),
        "output_dir": str(output_root),
        "round_count": len(rounds),
        "rounds": rounds,
    }
    benchmark.update(aggregate_runs(rounds))

    summary_path = output_root / "summary.json"
    summary_path.write_text(json.dumps(benchmark, indent=2) + "\n", encoding="utf-8")
    (output_root / "report.json").write_text(json.dumps(benchmark, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(benchmark, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
