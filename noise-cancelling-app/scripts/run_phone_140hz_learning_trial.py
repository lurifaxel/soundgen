#!/usr/bin/env python3
"""Run a paired 140 Hz learning trial: frozen hold vs predictive hold.

This script is intentionally one-shot and reproducible:

1. deterministically prepare the phone/Mac testbed
2. run a quiet health diagnostic once
3. run the quiet 140 Hz quiet-spot search twice, once frozen and once predictive
4. optionally replay the predictive controller offline from saved telemetry
5. write one concise comparison report
"""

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

PREPARE_SCRIPT = ROOT / "scripts" / "prepare_phone_testbed.py"
AUTHORITY_SCRIPT = ROOT / "scripts" / "run_phone_source_authority.py"
QUIET_SPOT_SCRIPT = ROOT / "scripts" / "run_phone_quiet_spot_search.py"
REPLAY_SCRIPT = ROOT / "scripts" / "replay_phone_140hz_controller.py"
DEFAULT_SOURCE_AMPLITUDE = 0.06
DEFAULT_DIAGNOSTIC_ANTI_AMPLITUDE = 0.018


def parse_float_list(value: str) -> list[float]:
    return [float(part.strip()) for part in value.split(",") if part.strip()]


def run_command(cmd: list[str], *, label: str, verbose: bool = False) -> subprocess.CompletedProcess[str]:
    if verbose:
        print(f"[{label}] {' '.join(cmd)}", flush=True)
        return subprocess.run(cmd, check=True, text=True)
    print(f"[{label}] running", flush=True)
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        if result.stdout:
            print(f"[{label}] stdout:\n{result.stdout}", flush=True)
        if result.stderr:
            print(f"[{label}] stderr:\n{result.stderr}", flush=True)
        raise subprocess.CalledProcessError(result.returncode, cmd, output=result.stdout, stderr=result.stderr)
    return result


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def latest_run_dir(base_dir: Path) -> Path:
    candidates = [path for path in base_dir.iterdir() if path.is_dir()]
    if not candidates:
        raise FileNotFoundError(f"no run subdirectory found under {base_dir}")
    candidates.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    return candidates[0]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-output-device", default="JBL Flip 6")
    parser.add_argument("--anti-output-device", default="MacBook Pro Speakers")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--output-dir", default="runs/phone_140hz_learning_trial")
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--skip-replay", action="store_true")
    parser.add_argument("--source-frequency-hz", type=float, default=140.0)
    parser.add_argument("--source-amplitude", type=float, default=DEFAULT_SOURCE_AMPLITUDE)
    parser.add_argument("--diagnostic-source-amplitude", type=float, default=DEFAULT_SOURCE_AMPLITUDE)
    parser.add_argument("--diagnostic-anti-amplitude", type=float, default=DEFAULT_DIAGNOSTIC_ANTI_AMPLITUDE)
    parser.add_argument("--health-visibility-gate-db", type=float, default=1.0)
    parser.add_argument("--health-rms-visibility-gate-db", type=float, default=5.0)
    parser.add_argument("--health-confidence-gate-db", type=float, default=5.0)
    parser.add_argument("--health-probe-repeats", type=int, default=3)
    parser.add_argument("--health-round-gap-sec", type=float, default=0.5)
    parser.add_argument("--health-segment-sec", type=float, default=2.0)
    parser.add_argument("--health-gap-sec", type=float, default=2.0)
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
    parser.add_argument("--settle-sec", type=float, default=0.25)
    parser.add_argument("--diagnostic-settle-sec", type=float, default=0.25)
    parser.add_argument("--phone-media-volume-steps-from-min", type=int, default=None)
    parser.add_argument("--skip-phone-media-volume-calibration", action="store_true", default=False)
    return parser.parse_args()


def build_health_command(args: argparse.Namespace, *, output_dir: Path) -> list[str]:
    return [
        sys.executable,
        str(AUTHORITY_SCRIPT),
        "--health-diagnostic",
        "--server-url",
        args.server_url,
        "--source-output-device",
        args.source_output_device,
        "--anti-output-device",
        args.anti_output_device,
        "--health-frequency-hz",
        f"{args.source_frequency_hz:g}",
        "--source-amplitude",
        f"{args.diagnostic_source_amplitude:g}",
        "--anti-amplitude",
        f"{args.diagnostic_anti_amplitude:g}",
        "--health-visibility-gate-db",
        f"{args.health_visibility_gate_db:g}",
        "--health-rms-visibility-gate-db",
        f"{args.health_rms_visibility_gate_db:g}",
        "--health-confidence-gate-db",
        f"{args.health_confidence_gate_db:g}",
        "--health-probe-repeats",
        str(args.health_probe_repeats),
        "--health-round-gap-sec",
        f"{args.health_round_gap_sec:g}",
        "--health-segment-sec",
        f"{args.health_segment_sec:g}",
        "--health-gap-sec",
        f"{args.health_gap_sec:g}",
        "--settle-sec",
        f"{args.diagnostic_settle_sec:g}",
        "--output-dir",
        str(output_dir),
    ]


def build_quiet_spot_command(
    args: argparse.Namespace,
    *,
    output_dir: Path,
    predictive: bool,
    authority_report: Path,
) -> list[str]:
    cmd = [
        sys.executable,
        str(QUIET_SPOT_SCRIPT),
        "--source-output-device",
        args.source_output_device,
        "--anti-output-device",
        args.anti_output_device,
        "--server-url",
        args.server_url,
        "--output-dir",
        str(output_dir),
        "--source-frequency-hz",
        f"{args.source_frequency_hz:g}",
        "--source-amplitude",
        f"{args.source_amplitude:g}",
        "--skip-source-calibration",
        "--authority-report",
        str(authority_report),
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
        "--settle-sec",
        f"{args.settle_sec:g}",
        "--interleave-control",
    ]
    if predictive:
        cmd.extend(
            [
                "--final-hold-predictive-track",
                "--final-hold-predictive-horizon-sec",
                f"{args.final_hold_predictive_horizon_sec:g}",
                "--final-hold-predictive-amplitude-step",
                f"{args.final_hold_predictive_amplitude_step:g}",
            ]
        )
    return cmd


def summarize_run(report: dict[str, Any], *, run_dir: Path) -> dict[str, Any]:
    summary = {
        "run_dir": str(run_dir),
        "report": str(run_dir / "report.json"),
        "success_gate": report.get("success_gate"),
        "best_tone_reduction_db": None,
        "final_tone_reduction_db": None,
        "best_reduction_db": None,
        "final_reduction_db": None,
        "best_candidate": None,
        "all_have_authority": report.get("all_have_authority"),
    }
    best_score = report.get("best_score") if isinstance(report.get("best_score"), dict) else {}
    final_score = report.get("final_score") if isinstance(report.get("final_score"), dict) else {}
    summary["best_tone_reduction_db"] = best_score.get("tone_reduction_db")
    summary["final_tone_reduction_db"] = final_score.get("tone_reduction_db")
    summary["best_reduction_db"] = best_score.get("reduction_db")
    summary["final_reduction_db"] = final_score.get("reduction_db")
    summary["best_candidate"] = best_score.get("candidate")
    return summary


def choose_winner(frozen: dict[str, Any], predictive: dict[str, Any]) -> str | None:
    frozen_final = frozen.get("final_tone_reduction_db")
    predictive_final = predictive.get("final_tone_reduction_db")
    if isinstance(frozen_final, (int, float)) and isinstance(predictive_final, (int, float)):
        if predictive_final > frozen_final + 1e-9:
            return "predictive"
        if frozen_final > predictive_final + 1e-9:
            return "frozen"
        return "tie"
    frozen_best = frozen.get("best_tone_reduction_db")
    predictive_best = predictive.get("best_tone_reduction_db")
    if isinstance(frozen_best, (int, float)) and isinstance(predictive_best, (int, float)):
        if predictive_best > frozen_best + 1e-9:
            return "predictive"
        if frozen_best > predictive_best + 1e-9:
            return "frozen"
        return "tie"
    return None


def main() -> int:
    args = parse_args()
    started_at = datetime.now(timezone.utc)
    trial_root = Path(args.output_dir) / started_at.strftime("%Y%m%d-%H%M%S_phone_140hz_learning_trial")
    trial_root.mkdir(parents=True, exist_ok=True)
    prep_root = trial_root / "prep"
    health_root = trial_root / "health"
    frozen_root = trial_root / "frozen"
    predictive_root = trial_root / "predictive"
    replay_root = trial_root / "replay"

    source_output_device_index, source_output_device_name = resolve_sounddevice_output_device_spec(
        args.source_output_device,
        role="source",
    )
    anti_output_device_index, anti_output_device_name = resolve_sounddevice_output_device_spec(
        args.anti_output_device,
        role="anti",
    )
    if source_output_device_index == anti_output_device_index:
        raise SystemExit(
            "source and anti output devices resolve to the same physical output; "
            f"source={args.source_output_device!r}->{source_output_device_index}:{source_output_device_name}, "
            f"anti={args.anti_output_device!r}->{anti_output_device_index}:{anti_output_device_name}"
        )

    trial_report: dict[str, Any] = {
        "started_utc": started_at.isoformat(),
        "server_url": args.server_url,
        "source_output_device": args.source_output_device,
        "anti_output_device": args.anti_output_device,
        "source_output_device_index": source_output_device_index,
        "source_output_device_name": source_output_device_name,
        "anti_output_device_index": anti_output_device_index,
        "anti_output_device_name": anti_output_device_name,
        "source_frequency_hz": args.source_frequency_hz,
        "source_amplitude": args.source_amplitude,
        "diagnostic_source_amplitude": args.diagnostic_source_amplitude,
        "diagnostic_anti_amplitude": args.diagnostic_anti_amplitude,
        "trial_root": str(trial_root),
        "artifacts": {},
    }

    prep_cmd = [
        sys.executable,
        str(PREPARE_SCRIPT),
        "--server-url",
        args.server_url,
        "--run-dir",
        str(prep_root),
    ]
    if not getattr(args, "skip_phone_media_volume_calibration", False) and getattr(args, "phone_media_volume_steps_from_min", None) is not None:
        prep_cmd.extend(
            [
                "--phone-media-volume-steps-from-min",
                str(getattr(args, "phone_media_volume_steps_from_min", None)),
            ]
        )
    run_command(prep_cmd, label="prep", verbose=args.verbose)
    prep_run_dir = latest_run_dir(prep_root)
    prep_report = load_json(prep_run_dir / "setup_report.json")
    trial_report["artifacts"]["prep_report"] = str(prep_run_dir / "setup_report.json")
    trial_report["prep"] = {
        "run_dir": str(prep_run_dir),
        "report": str(prep_run_dir / "setup_report.json"),
        "ok": bool(prep_report.get("ok")),
    }

    health_cmd = build_health_command(args, output_dir=health_root)
    run_command(health_cmd, label="health", verbose=args.verbose)
    health_run_dir = latest_run_dir(health_root)
    health_report_path = health_run_dir / "report.json"
    if not health_report_path.exists():
        raise FileNotFoundError(f"missing health report at {health_report_path}")
    health_report = load_json(health_report_path)
    if not bool(health_report.get("all_have_authority")):
        raise SystemExit(f"health diagnostic did not clear the source gate: {json.dumps(health_report, indent=2)}")
    trial_report["artifacts"]["health_report"] = str(health_report_path)
    trial_report["health"] = {
        "run_dir": str(health_run_dir),
        "report": str(health_report_path),
        "source_visible": health_report.get("source_visible"),
        "anti_visible": health_report.get("anti_visible"),
        "all_have_authority": health_report.get("all_have_authority"),
        "source_tone_delta_db": health_report.get("source_tone_delta_db"),
        "anti_tone_delta_db": health_report.get("anti_tone_delta_db"),
    }

    frozen_cmd = build_quiet_spot_command(args, output_dir=frozen_root, predictive=False, authority_report=health_report_path)
    run_command(frozen_cmd, label="frozen", verbose=args.verbose)
    frozen_run_dir = latest_run_dir(frozen_root)
    frozen_report = load_json(frozen_run_dir / "report.json")
    frozen_summary = summarize_run(frozen_report, run_dir=frozen_run_dir)
    trial_report["artifacts"]["frozen_report"] = str(frozen_run_dir / "report.json")
    trial_report["frozen"] = frozen_summary

    predictive_cmd = build_quiet_spot_command(args, output_dir=predictive_root, predictive=True, authority_report=health_report_path)
    run_command(predictive_cmd, label="predictive", verbose=args.verbose)
    predictive_run_dir = latest_run_dir(predictive_root)
    predictive_report = load_json(predictive_run_dir / "report.json")
    predictive_summary = summarize_run(predictive_report, run_dir=predictive_run_dir)
    trial_report["artifacts"]["predictive_report"] = str(predictive_run_dir / "report.json")
    trial_report["predictive"] = predictive_summary

    winner = choose_winner(frozen_summary, predictive_summary)
    comparison = {
        "winner": winner,
        "frozen_final_tone_reduction_db": frozen_summary.get("final_tone_reduction_db"),
        "predictive_final_tone_reduction_db": predictive_summary.get("final_tone_reduction_db"),
        "frozen_best_tone_reduction_db": frozen_summary.get("best_tone_reduction_db"),
        "predictive_best_tone_reduction_db": predictive_summary.get("best_tone_reduction_db"),
        "frozen_success_gate": frozen_summary.get("success_gate"),
        "predictive_success_gate": predictive_summary.get("success_gate"),
    }
    trial_report["comparison"] = comparison

    if not args.skip_replay:
        replay_cmd = [
            sys.executable,
            str(REPLAY_SCRIPT),
            "--run-dir",
            str(predictive_run_dir),
            "--output-dir",
            str(replay_root),
        ]
        run_command(replay_cmd, label="replay", verbose=args.verbose)
        replay_report_path = replay_root / "replay_report.json"
        if not replay_report_path.exists():
            replay_run_dir = latest_run_dir(replay_root)
            replay_report_path = replay_run_dir / "replay_report.json"
        if replay_report_path.exists():
            trial_report["artifacts"]["replay_report"] = str(replay_report_path)
            trial_report["replay"] = load_json(replay_report_path)

    report_path = trial_root / "report.json"
    report_path.write_text(json.dumps(trial_report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(trial_report, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
