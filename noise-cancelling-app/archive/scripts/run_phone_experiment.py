#!/usr/bin/env python3
"""Run a phone/Mac demo experiment end to end and print a concise final verdict.

This wrapper is meant to reduce manual supervision:

1. deterministically prepare the phone/Mac testbed
2. run a standard authority diagnostic
3. run one experiment command to completion
4. print a short summary from the resulting report.json

The underlying experiment command still owns its own report and artifacts.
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
PREPARE_SCRIPT = ROOT / "scripts" / "prepare_phone_testbed.py"
AUTHORITY_SCRIPT = ROOT / "scripts" / "run_phone_source_authority.py"
PREPARE_RUN_ROOT = ROOT / "runs" / "phone_testbed_setup"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.phone_noise_lab import resolve_sounddevice_output_device_spec


def latest_run_dir(base_dir: Path, *, exclude_names: set[str] | None = None) -> Path:
    exclude_names = exclude_names or set()
    candidates = [path for path in base_dir.iterdir() if path.is_dir() and path.name not in exclude_names]
    if not candidates:
        raise FileNotFoundError(f"no run subdirectory found under {base_dir}")
    candidates.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    return candidates[0]


def load_report_pointer(base_dir: Path, pointer_name: str) -> Path | None:
    pointer_path = base_dir / pointer_name
    if not pointer_path.exists():
        return None
    try:
        pointer = load_json(pointer_path)
    except (OSError, json.JSONDecodeError):
        return None
    report_path = pointer.get("report_path")
    if not isinstance(report_path, str) or not report_path:
        return None
    candidate = Path(report_path)
    return candidate if candidate.exists() else None


def parse_float_list(value: str) -> list[float]:
    return [float(part.strip()) for part in value.split(",") if part.strip()]


def _command_option(command: list[str], flag: str) -> str | None:
    try:
        index = command.index(flag)
    except ValueError:
        return None
    if index + 1 >= len(command):
        return None
    return command[index + 1]


def _command_float(command: list[str], flag: str) -> float | None:
    value = _command_option(command, flag)
    if value is None:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _command_float_list(command: list[str], flag: str) -> list[float] | None:
    value = _command_option(command, flag)
    if value is None:
        return None
    try:
        return parse_float_list(value)
    except ValueError:
        return None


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


def report_matches_source_device(report: dict[str, Any], source_output_device: str) -> bool:
    config = report.get("config")
    if not isinstance(config, dict):
        return False
    source_device_fields = (
        config.get("source_output_device_spec"),
        config.get("source_output_device_name"),
    )
    source_device = source_output_device.casefold()
    for field in source_device_fields:
        if isinstance(field, str) and source_device in field.casefold():
            return True
    return False


def select_cached_source_visibility_amplitude(
    *,
    source_output_device: str,
    cache_roots: list[Path],
) -> tuple[float | None, Path | None, dict[str, Any] | None]:
    seen_reports: set[Path] = set()
    candidate_reports: list[Path] = []
    for base_dir in cache_roots:
        cached_report_path = load_report_pointer(base_dir, "latest_report.json")
        if cached_report_path is not None and cached_report_path not in seen_reports:
            candidate_reports.append(cached_report_path)
            seen_reports.add(cached_report_path)
        if not base_dir.exists():
            continue
        for report_path in base_dir.rglob("report.json"):
            if report_path in seen_reports:
                continue
            if "source_visibility" not in report_path.as_posix():
                continue
            try:
                report = load_json(report_path)
            except (OSError, json.JSONDecodeError):
                continue
            if not isinstance(report, dict) or not report_matches_source_device(report, source_output_device):
                continue
            candidate_reports.append(report_path)
            seen_reports.add(report_path)

    if not candidate_reports:
        return None, None, None

    candidate_reports.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    report_path = candidate_reports[0]
    try:
        report = load_json(report_path)
    except (OSError, json.JSONDecodeError):
        return None, report_path, None
    if not isinstance(report, dict):
        return None, report_path, None

    visible_amplitudes = report.get("visible_amplitudes")
    chosen_amplitude = None
    if isinstance(visible_amplitudes, list) and visible_amplitudes:
        numeric_visible: list[float] = []
        for amplitude in visible_amplitudes:
            try:
                numeric_visible.append(float(amplitude))
            except (TypeError, ValueError):
                continue
        if numeric_visible:
            chosen_amplitude = float(min(numeric_visible))
    if chosen_amplitude is None:
        results = report.get("results") if isinstance(report.get("results"), list) else []
        visible_results: list[float] = []
        for result_entry in results:
            if not isinstance(result_entry, dict):
                continue
            if result_entry.get("visible") and isinstance(result_entry.get("candidate"), dict):
                try:
                    amplitude = float(result_entry["candidate"].get("amplitude"))
                except (TypeError, ValueError):
                    continue
                visible_results.append(amplitude)
        if visible_results:
            chosen_amplitude = float(min(visible_results))

    calibration = {
        "calibration_source_amplitudes": report.get("config", {}).get("source_amplitudes") if isinstance(report.get("config"), dict) else None,
        "calibration_run_dir": str(report_path.parent),
        "calibration_report": str(report_path),
        "calibration_command": None,
        "selected_source_amplitude": chosen_amplitude,
        "seed_source": "cached_source_visibility",
    }
    if chosen_amplitude is None:
        calibration["seed_source"] = "cached_source_visibility_missing_selection"
    return chosen_amplitude, report_path, calibration


def run_source_visibility_self_calibration(
    *,
    source_output_device: str,
    server_url: str,
    source_frequency_hz: float,
    experiment_run_root: str,
    verbose: bool = False,
) -> tuple[float | None, dict[str, Any] | None]:
    calibration_root = Path(experiment_run_root) / "source_visibility_calibration"
    calibration_root.mkdir(parents=True, exist_ok=True)
    run_root = Path(experiment_run_root).parent
    selected_amplitude, calibration_report_path, calibration = select_cached_source_visibility_amplitude(
        source_output_device=source_output_device,
        cache_roots=[
            calibration_root,
            run_root / "phone_source_visibility",
            run_root / "phone_quiet_spot_search",
        ],
    )
    if calibration is None or selected_amplitude is None:
        calibration = {
            "calibration_source_amplitudes": [],
            "calibration_run_dir": None,
            "calibration_report": None,
            "calibration_command": None,
            "selected_source_amplitude": None,
            "seed_source": "missing_source_visibility_cache",
        }
        if verbose:
            print("[source-calibration] no cached visibility report found; using default diagnostic amplitude", flush=True)
        else:
            print("[source-calibration] no cached visibility report found; using default diagnostic amplitude", flush=True)
        return None, calibration
    if verbose:
        print(
            f"[source-calibration] using cached amplitude {selected_amplitude:g} from {calibration_report_path}",
            flush=True,
        )
    else:
        print(
            f"[source-calibration] using cached amplitude {selected_amplitude:g} from {calibration_report_path}",
            flush=True,
        )
    return selected_amplitude, calibration


def summarize_report(report: dict[str, Any], *, run_dir: Path) -> dict[str, Any]:
    if report.get("mode") == "health_diagnostic":
        return {
            "run_dir": str(run_dir),
            "report": str(run_dir / "report.json"),
            "ok": bool(report.get("all_have_authority")),
            "target_tone_frequency_hz": report.get("config", {}).get("frequency_hz"),
            "source_delta_db": report.get("source_delta_db"),
            "anti_delta_db": report.get("anti_delta_db"),
            "calibrated_anti_amplitude": report.get("calibrated_anti_amplitude"),
            "source_tone_delta_db": report.get("source_tone_delta_db"),
            "anti_tone_delta_db": report.get("anti_tone_delta_db"),
            "source_visible": report.get("source_visible"),
            "anti_visible": report.get("anti_visible"),
            "source_output_device_name": report.get("config", {}).get("source_output_device_name"),
            "anti_output_device_name": report.get("config", {}).get("anti_output_device_name"),
            "same_output_device": report.get("config", {}).get("same_output_device"),
            "segments": report.get("segments"),
            "all_have_authority": report.get("all_have_authority"),
        }
    success_gate = report.get("success_gate") if isinstance(report.get("success_gate"), dict) else {}
    final_score = report.get("final_score") if isinstance(report.get("final_score"), dict) else {}
    best_score = report.get("best_score") if isinstance(report.get("best_score"), dict) else {}
    summary = {
        "run_dir": str(run_dir),
        "report": str(run_dir / "report.json"),
        "ok": bool(success_gate.get("ok")) if success_gate else None,
        "final_reduction_db": final_score.get("reduction_db"),
        "best_reduction_db": best_score.get("reduction_db"),
        "best_candidate": best_score.get("candidate"),
        "success_gate": success_gate,
    }
    if "tone_reduction_db" in final_score:
        summary["final_tone_reduction_db"] = final_score.get("tone_reduction_db")
        if final_score.get("tone_reduction_db") is None:
            final_reason = None
            if isinstance(success_gate.get("reason"), str):
                final_reason = str(success_gate.get("reason"))
            elif isinstance(final_score.get("local_control_score"), dict):
                control = final_score["local_control_score"]
                if control.get("sample_count") in (None, 0):
                    final_reason = "missing final control capture"
            if final_reason is not None:
                summary["final_tone_reduction_db_reason"] = final_reason
    if "tone_reduction_db" in best_score:
        summary["best_tone_reduction_db"] = best_score.get("tone_reduction_db")
    if "all_have_authority" in report:
        summary["all_have_authority"] = report.get("all_have_authority")
    return summary


def format_tone_reduction(value: Any, reason: Any = None) -> str:
    if value is None and isinstance(reason, str) and reason:
        return f"missing({reason})"
    if value is None:
        return "missing"
    return str(value)


def adjust_diagnostic_amplitudes(
    *,
    diag_summary: dict[str, Any],
    source_amplitude: float,
    anti_amplitude: float,
    source_max_amplitude: float = 0.14,
    anti_max_amplitude: float = 0.06,
    source_min_scale: float = 1.25,
    anti_min_scale: float = 1.25,
) -> tuple[float, float]:
    next_source = float(source_amplitude)
    next_anti = float(anti_amplitude)
    source_delta_db = diag_summary.get("source_delta_db")
    if not isinstance(source_delta_db, (int, float)):
        source_delta_db = diag_summary.get("source_tone_delta_db")
    if not isinstance(source_delta_db, (int, float)) or float(source_delta_db) < 0.0:
        if isinstance(source_delta_db, (int, float)):
            source_scale = max(source_min_scale, 10.0 ** ((0.0 - float(source_delta_db)) / 20.0))
        else:
            source_scale = source_min_scale
        next_source = min(source_max_amplitude, float(source_amplitude) * float(source_scale))
    anti_delta_db = diag_summary.get("anti_delta_db")
    if not isinstance(anti_delta_db, (int, float)):
        anti_delta_db = diag_summary.get("anti_tone_delta_db")
    if not isinstance(anti_delta_db, (int, float)) or float(anti_delta_db) < 0.0:
        if isinstance(anti_delta_db, (int, float)):
            anti_scale = max(anti_min_scale, 10.0 ** ((0.0 - float(anti_delta_db)) / 20.0))
        else:
            anti_scale = anti_min_scale
        next_anti = min(anti_max_amplitude, float(anti_amplitude) * float(anti_scale))
    return next_source, next_anti


def summarize_setup(report: dict[str, Any], *, run_dir: Path) -> dict[str, Any]:
    steps = report.get("steps") if isinstance(report.get("steps"), list) else []
    ok = bool(report.get("ok"))
    return {
        "run_dir": str(run_dir),
        "report": str(run_dir / "setup_report.json"),
        "ok": ok,
        "steps": steps,
    }


def summarize_command(command: list[str]) -> dict[str, Any]:
    return {
        "command": command,
        "source_frequency_hz": _command_float(command, "--source-frequency-hz"),
        "source_amplitude": _command_float(command, "--source-amplitude"),
        "source_variance_mode": _command_option(command, "--source-variance-mode"),
        "source_phase_drift_deg": _command_float(command, "--source-phase-drift-deg"),
        "source_phase_drift_rate_hz": _command_float(command, "--source-phase-drift-rate-hz"),
        "source_frequency_drift_hz": _command_float(command, "--source-frequency-drift-hz"),
        "source_frequency_drift_rate_hz": _command_float(command, "--source-frequency-drift-rate-hz"),
        "source_amplitude_mod_depth": _command_float(command, "--source-amplitude-mod-depth"),
        "source_amplitude_mod_rate_hz": _command_float(command, "--source-amplitude-mod-rate-hz"),
        "search_amplitudes": _command_float_list(command, "--search-amplitudes"),
        "search_phases_deg": _command_float_list(command, "--search-phases-deg"),
        "search_frequencies_hz": _command_option(command, "--search-frequencies-hz"),
        "final_hold_predictive_track": "--final-hold-predictive-track" in command,
        "final_hold_predictive_horizon_sec": _command_float(command, "--final-hold-predictive-horizon-sec"),
        "final_hold_predictive_amplitude_step": _command_float(command, "--final-hold-predictive-amplitude-step"),
    }


def resolve_diagnostic_frequencies(command: list[str], diagnostic_frequencies_hz: str) -> str:
    if diagnostic_frequencies_hz != "140":
        return diagnostic_frequencies_hz
    if len(command) >= 2 and Path(command[1]).name == "run_phone_predictive_180hz.py":
        return "180"
    return diagnostic_frequencies_hz


def normalize_experiment_command(command: list[str], *, source_amplitude: float) -> list[str]:
    if len(command) < 2:
        return command
    script_name = Path(command[1]).name
    if script_name != "run_phone_quiet_spot_search.py":
        return command

    normalized = list(command)
    source_flag = "--source-amplitude"
    source_value = f"{source_amplitude:g}"
    try:
        source_index = normalized.index(source_flag)
    except ValueError:
        normalized[2:2] = [source_flag, source_value]
    else:
        if source_index + 1 < len(normalized):
            normalized[source_index + 1] = source_value
        else:
            normalized.append(source_value)
    return normalized


def infer_wrapper_root(command: list[str]) -> Path:
    output_dir = _command_option(command, "--output-dir")
    if output_dir is not None:
        return Path(output_dir)
    if len(command) >= 2:
        script_name = Path(command[1]).name
        if script_name == "run_phone_predictive_180hz.py":
            return ROOT / "runs" / "phone_predictive_180hz"
        if script_name == "run_phone_quiet_spot_search.py":
            return ROOT / "runs" / "phone_quiet_spot_search"
        if script_name == "run_phone_source_authority.py":
            return ROOT / "runs" / "phone_source_authority"
    return ROOT / "runs" / "phone_quiet_spot_search"


def inject_argument(command: list[str], flag: str, value: str) -> list[str]:
    normalized = list(command)
    try:
        index = normalized.index(flag)
    except ValueError:
        normalized[2:2] = [flag, value]
    else:
        if index + 1 < len(normalized):
            normalized[index + 1] = value
        else:
            normalized.append(value)
    return normalized


def write_latest_report_pointer(root: Path, report_path: Path) -> None:
    (root / "latest_report.json").write_text(
        json.dumps(
            {
                "report_path": str(report_path),
                "updated_utc": datetime.now(timezone.utc).isoformat(),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument(
        "--experiment-run-root",
        default="runs/phone_quiet_spot_search",
        help="Root directory where the wrapped experiment writes its run subdirectory.",
    )
    parser.add_argument("--report-name", default="report.json")
    parser.add_argument("--source-output-device", required=True)
    parser.add_argument("--anti-output-device", required=True)
    parser.add_argument("--diagnostic-frequencies-hz", default="140")
    parser.add_argument("--diagnostic-source-amplitude", type=float, default=0.06)
    parser.add_argument("--diagnostic-anti-amplitude", type=float, default=0.018)
    parser.add_argument("--diagnostic-settle-sec", type=float, default=0.2)
    parser.add_argument("--diagnostic-segment-sec", type=float, default=2.0)
    parser.add_argument("--diagnostic-gap-sec", type=float, default=1.0)
    parser.add_argument("--diagnostic-probe-repeats", type=int, default=1)
    parser.add_argument("--diagnostic-round-gap-sec", type=float, default=0.25)
    parser.add_argument("--diagnostic-retries", type=int, default=0, help="How many extra times to retry the health diagnostic if the source gate fails.")
    parser.add_argument("--skip-prepare", action="store_true")
    parser.add_argument("--skip-diagnostic", action="store_true")
    parser.add_argument("--phone-media-volume-steps-from-min", type=int, default=None)
    parser.add_argument("--skip-phone-media-volume-calibration", action="store_true", default=False)
    parser.add_argument("--verbose", action="store_true", help="Print child command output instead of keeping the wrapper quiet.")
    parser.add_argument("--summary-file", default=None)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    started_at = datetime.now(timezone.utc)
    if not args.command:
        raise SystemExit("missing experiment command; pass it after `--`")
    command = list(args.command)
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        raise SystemExit("missing experiment command; pass it after `--`")
    command = normalize_experiment_command(command, source_amplitude=args.diagnostic_source_amplitude)
    wrapper_root = infer_wrapper_root(command)
    summary_file = Path(args.summary_file) if args.summary_file else wrapper_root / f"{started_at.strftime('%Y%m%d-%H%M%S')}_phone_experiment_summary.json"

    source_output_device_index, source_output_device_name = resolve_sounddevice_output_device_spec(
        args.source_output_device,
        role="source",
    )
    anti_output_device_index, anti_output_device_name = resolve_sounddevice_output_device_spec(
        args.anti_output_device,
        role="anti",
    )
    same_output_device = source_output_device_index == anti_output_device_index
    if same_output_device:
        raise SystemExit(
            "source and anti output devices resolve to the same physical output; "
            f"source={args.source_output_device!r}->{source_output_device_index}:{source_output_device_name}, "
            f"anti={args.anti_output_device!r}->{anti_output_device_index}:{anti_output_device_name}"
        )

    prep_summary: dict[str, Any] | None = None
    diag_summary: dict[str, Any] | None = None
    diag_report: dict[str, Any] = {}
    diag_report_path: str | None = None
    diag_attempts: list[dict[str, Any]] = []
    source_visibility_calibration: dict[str, Any] | None = None
    diagnostic_frequencies_hz = args.diagnostic_frequencies_hz
    diagnostic_source_amplitude = float(args.diagnostic_source_amplitude)
    diagnostic_anti_amplitude = float(args.diagnostic_anti_amplitude)

    if not args.skip_prepare:
        prep_cmd = [sys.executable, str(PREPARE_SCRIPT)]
        if not getattr(args, "skip_phone_media_volume_calibration", False) and getattr(args, "phone_media_volume_steps_from_min", None) is not None:
            prep_cmd = inject_argument(
                prep_cmd,
                "--phone-media-volume-steps-from-min",
                str(getattr(args, "phone_media_volume_steps_from_min", None)),
            )
        run_command(prep_cmd, label="prepare", verbose=args.verbose)
        prep_report_path = load_report_pointer(PREPARE_RUN_ROOT, "latest_setup_report.json")
        if prep_report_path is None:
            prep_run_dir = latest_run_dir(PREPARE_RUN_ROOT)
            prep_report_path = prep_run_dir / "setup_report.json"
        else:
            prep_run_dir = prep_report_path.parent
        if not prep_report_path.exists():
            raise FileNotFoundError(f"missing setup_report.json in {prep_run_dir}")
        prep_summary = summarize_setup(load_json(prep_report_path), run_dir=prep_run_dir)
        if not prep_summary.get("ok"):
            raise SystemExit(f"hardware prep failed: {json.dumps(prep_summary, indent=2)}")

    if not args.skip_diagnostic:
        selected_source_amplitude, source_visibility_calibration = run_source_visibility_self_calibration(
            source_output_device=args.source_output_device,
            server_url=args.server_url,
            source_frequency_hz=float(_command_float(command, "--source-frequency-hz") or 180.0),
            experiment_run_root=args.experiment_run_root,
            verbose=args.verbose,
        )
        if selected_source_amplitude is not None:
            args.diagnostic_source_amplitude = float(selected_source_amplitude)
        diagnostic_source_amplitude = float(args.diagnostic_source_amplitude)
        diagnostic_frequencies_hz = resolve_diagnostic_frequencies(command, diagnostic_frequencies_hz)
        print(
            "[diagnostic-route]",
            f"source={args.source_output_device}:{source_output_device_name or 'unknown'}",
            f"anti={args.anti_output_device}:{anti_output_device_name or 'unknown'}",
            f"same_output_device={same_output_device}",
            flush=True,
        )
        diagnostic_cmd = [
            sys.executable,
            str(AUTHORITY_SCRIPT),
            "--health-diagnostic",
            "--server-url",
            args.server_url,
            "--source-output-device",
            str(args.source_output_device),
            "--anti-output-device",
            str(args.anti_output_device),
            "--health-frequency-hz",
            diagnostic_frequencies_hz,
            "--source-amplitude",
            str(args.diagnostic_source_amplitude),
            "--anti-amplitude",
            str(args.diagnostic_anti_amplitude),
            "--settle-sec",
            str(args.diagnostic_settle_sec),
            "--health-segment-sec",
            str(args.diagnostic_segment_sec),
            "--health-gap-sec",
            str(args.diagnostic_gap_sec),
            "--health-probe-repeats",
            str(args.diagnostic_probe_repeats),
            "--health-round-gap-sec",
            str(args.diagnostic_round_gap_sec),
        ]
        diagnostic_attempts = max(1, int(args.diagnostic_retries) + 1)
        max_visibility_rounds = 3
        for visibility_round in range(max_visibility_rounds):
            diagnostic_cmd[diagnostic_cmd.index("--source-amplitude") + 1] = f"{diagnostic_source_amplitude:g}"
            diagnostic_cmd[diagnostic_cmd.index("--anti-amplitude") + 1] = f"{diagnostic_anti_amplitude:g}"
            for attempt_index in range(diagnostic_attempts):
                attempt_label = f"diagnostic[{visibility_round * diagnostic_attempts + attempt_index + 1}]"
                run_command(diagnostic_cmd, label=attempt_label, verbose=args.verbose)
                diag_report_pointer = load_report_pointer(ROOT / "runs" / "phone_source_authority", "latest_report.json")
                if diag_report_pointer is None:
                    diag_run_dir = latest_run_dir(ROOT / "runs" / "phone_source_authority")
                else:
                    diag_run_dir = diag_report_pointer.parent
                diag_report = load_json(diag_run_dir / "report.json")
                diag_report_path = str(diag_run_dir / "report.json")
                diag_summary = summarize_report(diag_report, run_dir=diag_run_dir)
                diag_attempts.append(
                    {
                        "attempt": visibility_round * diagnostic_attempts + attempt_index + 1,
                        "source_amplitude": diagnostic_source_amplitude,
                        "anti_amplitude": diagnostic_anti_amplitude,
                        "run_dir": str(diag_run_dir),
                        "report": diag_report_path,
                        "summary": diag_summary,
                    }
                )
                if diag_report.get("mode") == "health_diagnostic":
                    source_delta_db = diag_summary.get("source_delta_db")
                    anti_delta_db = diag_summary.get("anti_delta_db")
                    source_ready = isinstance(source_delta_db, (int, float)) and float(source_delta_db) >= 0.0
                    anti_ready = isinstance(anti_delta_db, (int, float)) and float(anti_delta_db) >= 0.0
                    if source_ready and anti_ready:
                        break
                    if attempt_index < diagnostic_attempts - 1:
                        print(
                            f"[diagnostic] visibility still below gate; retrying ({attempt_index + 1}/{diagnostic_attempts}): "
                            f"{json.dumps(diag_summary, indent=2)}",
                            flush=True,
                        )
                        continue
                    next_source_amplitude, next_anti_amplitude = adjust_diagnostic_amplitudes(
                        diag_summary=diag_summary,
                        source_amplitude=diagnostic_source_amplitude,
                        anti_amplitude=diagnostic_anti_amplitude,
                    )
                    if next_source_amplitude == diagnostic_source_amplitude and next_anti_amplitude == diagnostic_anti_amplitude:
                        raise SystemExit(f"health check below visibility gate: {json.dumps(diag_summary, indent=2)}")
                    print(
                        f"[diagnostic] adjusting amplitudes to source={next_source_amplitude:g} anti={next_anti_amplitude:g}",
                        flush=True,
                    )
                    diagnostic_source_amplitude = next_source_amplitude
                    diagnostic_anti_amplitude = next_anti_amplitude
                    break
                elif not diag_summary.get("all_have_authority", True):
                    if attempt_index < diagnostic_attempts - 1:
                        print(
                            f"[diagnostic] hardware diagnostic failed; retrying ({attempt_index + 1}/{diagnostic_attempts}): "
                            f"{json.dumps(diag_summary, indent=2)}",
                            flush=True,
                        )
                        continue
                    next_source_amplitude, next_anti_amplitude = adjust_diagnostic_amplitudes(
                        diag_summary=diag_summary,
                        source_amplitude=diagnostic_source_amplitude,
                        anti_amplitude=diagnostic_anti_amplitude,
                    )
                    if next_source_amplitude == diagnostic_source_amplitude and next_anti_amplitude == diagnostic_anti_amplitude:
                        raise SystemExit(f"hardware diagnostic failed: {json.dumps(diag_summary, indent=2)}")
                    print(
                        f"[diagnostic] adjusting amplitudes to source={next_source_amplitude:g} anti={next_anti_amplitude:g}",
                        flush=True,
                    )
                    diagnostic_source_amplitude = next_source_amplitude
                    diagnostic_anti_amplitude = next_anti_amplitude
                    break
                else:
                    break
            if diag_report is not None:
                source_delta_db = diag_summary.get("source_delta_db")
                anti_delta_db = diag_summary.get("anti_delta_db")
                source_ready = isinstance(source_delta_db, (int, float)) and float(source_delta_db) >= 0.0
                anti_ready = isinstance(anti_delta_db, (int, float)) and float(anti_delta_db) >= 0.0
            else:
                source_ready = False
                anti_ready = False
            if source_ready and anti_ready:
                break
        if diag_report is not None:
            source_delta_db = diag_summary.get("source_delta_db")
            anti_delta_db = diag_summary.get("anti_delta_db")
            source_ready = isinstance(source_delta_db, (int, float)) and float(source_delta_db) >= 0.0
            anti_ready = isinstance(anti_delta_db, (int, float)) and float(anti_delta_db) >= 0.0
        else:
            source_ready = False
            anti_ready = False
        if not (source_ready and anti_ready):
            raise SystemExit(f"health check below visibility gate: {json.dumps(diag_summary, indent=2)}")
        calibrated_anti_amplitude = diag_summary.get("calibrated_anti_amplitude")
        if isinstance(calibrated_anti_amplitude, (int, float)):
            diagnostic_anti_amplitude = max(diagnostic_anti_amplitude, float(calibrated_anti_amplitude))
            args.diagnostic_anti_amplitude = diagnostic_anti_amplitude

    if diag_report_path and Path(command[1]).name == "run_phone_quiet_spot_search.py" and "--authority-report" not in command:
        command = inject_argument(command, "--authority-report", diag_report_path)
    run_command(command, label="experiment", verbose=args.verbose)

    report_pointer = load_report_pointer(wrapper_root, "latest_report.json")
    if report_pointer is None:
        run_dir = latest_run_dir(wrapper_root, exclude_names={"source_visibility_calibration"})
    else:
        run_dir = report_pointer.parent
    report_path = run_dir / args.report_name
    if not report_path.exists():
        raise FileNotFoundError(f"missing {args.report_name} in {run_dir}")
    report = load_json(report_path)
    experiment_summary = summarize_report(report, run_dir=run_dir)
    write_latest_report_pointer(wrapper_root, report_path)

    wrapper_summary = {
        "started_utc": started_at.isoformat(),
        "prepare": prep_summary,
        "diagnostic": diag_summary,
        "diagnostic_attempts": diag_attempts,
        "source_visibility_calibration": source_visibility_calibration,
        "experiment": experiment_summary,
        "setup_report": prep_summary.get("report") if prep_summary else None,
        "diagnostic_artifacts": diag_report.get("artifacts") if diag_report.get("mode") == "health_diagnostic" else None,
        "wrapper_parameters": {
            "source_output_device": args.source_output_device,
            "source_output_device_index": source_output_device_index,
            "source_output_device_name": source_output_device_name,
            "anti_output_device": args.anti_output_device,
            "anti_output_device_index": anti_output_device_index,
            "anti_output_device_name": anti_output_device_name,
            "same_output_device": same_output_device,
            "diagnostic_frequencies_hz": parse_float_list(args.diagnostic_frequencies_hz),
            "diagnostic_source_amplitude": diagnostic_source_amplitude,
            "diagnostic_anti_amplitude": diagnostic_anti_amplitude,
            "diagnostic_settle_sec": args.diagnostic_settle_sec,
            "diagnostic_segment_sec": args.diagnostic_segment_sec,
            "diagnostic_gap_sec": args.diagnostic_gap_sec,
            "diagnostic_probe_repeats": args.diagnostic_probe_repeats,
            "diagnostic_round_gap_sec": args.diagnostic_round_gap_sec,
            "diagnostic_frequencies_hz": diagnostic_frequencies_hz,
        },
        "experiment_parameters": summarize_command(command),
        "command": command,
    }
    summary_file.parent.mkdir(parents=True, exist_ok=True)
    summary_file.write_text(json.dumps(wrapper_summary, indent=2) + "\n", encoding="utf-8")
    print(
        "final:",
        f"ok={experiment_summary.get('ok')}",
        f"final_tone_reduction_db={format_tone_reduction(experiment_summary.get('final_tone_reduction_db'), experiment_summary.get('final_tone_reduction_db_reason'))}",
        f"best_tone_reduction_db={experiment_summary.get('best_tone_reduction_db')}",
        f"source_device={source_output_device_name or args.source_output_device}",
        f"anti_device={anti_output_device_name or args.anti_output_device}",
        f"run_dir={run_dir}",
        f"setup_report={wrapper_summary.get('setup_report')}",
        f"summary={summary_file}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
