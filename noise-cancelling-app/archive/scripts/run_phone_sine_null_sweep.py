#!/usr/bin/env python3
"""Deterministic sine null sweep using raw phone audio capture."""

from __future__ import annotations

import argparse
import csv
import json
import math
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import sounddevice as sd
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.run_phone_quiet_spot_search import Candidate, SineCallback, ToneState, collect_score, parse_float_list
from src.phone_noise_lab import (
    build_mic_meter_command,
    make_command_id,
    post_phone_command,
    resolve_sounddevice_output_device_spec,
    wait_for_phone_mic_meter_ready,
    write_json,
)
from src.phone_lab_preflight import find_adb

PREPARE_SCRIPT = ROOT / "scripts" / "prepare_phone_testbed.py"


def sanitize_label(value: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in {"-", "_"} else "_" for ch in value.strip())
    return cleaned[:64] or "raw_capture"


def run_command(cmd: list[str], *, label: str) -> subprocess.CompletedProcess[str]:
    print(f"[{label}] running", flush=True)
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        if result.stdout:
            print(f"[{label}] stdout:\n{result.stdout}", flush=True)
        if result.stderr:
            print(f"[{label}] stderr:\n{result.stderr}", flush=True)
        raise subprocess.CalledProcessError(result.returncode, cmd, output=result.stdout, stderr=result.stderr)
    return result


def parse_phase_list(value: str) -> list[float]:
    return [float(part.strip()) for part in value.split(",") if part.strip()]


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def fetch_json(url: str, timeout_sec: float = 3.0) -> dict[str, Any]:
    with urllib.request.urlopen(url, timeout=timeout_sec) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return payload if isinstance(payload, dict) else {}


def read_adb_devices(adb: str) -> tuple[bool, str]:
    result = subprocess.run([adb, "devices", "-l"], capture_output=True, text=True, check=False)
    if result.returncode != 0:
        detail = (result.stdout or result.stderr or f"adb devices exited {result.returncode}").strip()
        return False, detail
    lines = [line.strip() for line in (result.stdout or "").splitlines() if line.strip()]
    devices = [line for line in lines[1:] if "\tdevice" in line or " device " in line]
    if not devices:
        return False, "no authorized adb devices found"
    return True, "; ".join(devices)


def latest_run_dir(base_dir: Path) -> Path:
    candidates = [path for path in base_dir.iterdir() if path.is_dir()]
    if not candidates:
        raise FileNotFoundError(f"no run subdirectory found under {base_dir}")
    candidates.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    return candidates[0]


def wait_for_file(path: Path, timeout_sec: float = 60.0, poll_sec: float = 0.25) -> None:
    deadline = time.time() + float(timeout_sec)
    while time.time() < deadline:
        if path.exists():
            return
        time.sleep(float(poll_sec))
    raise TimeoutError(f"timed out waiting for artifact: {path}")


def load_wav_float(path: Path) -> tuple[int, np.ndarray]:
    sample_rate, data = wavfile.read(path)
    samples = np.asarray(data, dtype=np.float32)
    if np.issubdtype(data.dtype, np.integer):
        scale = float(np.iinfo(data.dtype).max)
        samples = samples / max(scale, 1.0)
    if samples.ndim > 1:
        samples = samples.reshape(-1)
    return int(sample_rate), samples


def band_rms_dbfs(samples: np.ndarray, sample_rate: int, low_hz: float, high_hz: float) -> float:
    if sample_rate <= 0:
        raise ValueError("sample_rate must be positive")
    if not len(samples):
        raise ValueError("samples must be non-empty")
    low = max(1.0, float(low_hz))
    high = min(float(high_hz), float(sample_rate) * 0.49)
    if low >= high:
        raise ValueError(f"invalid band {low_hz}-{high_hz} Hz for sample rate {sample_rate}")
    centered = np.asarray(samples, dtype=np.float64) - float(np.mean(samples))
    sos = butter(4, [low / (sample_rate / 2.0), high / (sample_rate / 2.0)], btype="bandpass", output="sos")
    filtered = sosfiltfilt(sos, centered)
    rms = float(np.sqrt(np.mean(np.square(filtered))))
    return 20.0 * math.log10(max(rms, 1e-12))


def mean_dbfs(values: list[float]) -> float | None:
    return float(np.mean(values)) if values else None


def median_dbfs(values: list[float]) -> float | None:
    return float(np.median(values)) if values else None


def build_preflight_command(args: argparse.Namespace, *, prep_run_dir: Path) -> list[str]:
    server_url = args.server_url
    cmd = [
        sys.executable,
        str(PREPARE_SCRIPT),
        "--run-dir",
        str(prep_run_dir),
        "--server-url",
        server_url,
        "--public-base-url",
        args.public_base_url,
        "--server-port",
        str(args.server_port),
        "--adb-reverse-port",
        str(args.server_port),
        "--metro-port",
        "8081",
        "--mac-output",
        args.mac_output,
        "--mac-output-volume",
        str(args.mac_output_volume),
    ]
    if not args.skip_phone_media_volume_calibration and args.phone_media_volume_steps_from_min is not None:
        cmd.extend(
            [
                "--phone-media-volume-steps-from-min",
                str(args.phone_media_volume_steps_from_min),
            ]
        )
    return cmd


def build_raw_capture_config(*, capture_id: str, label: str, sample_rate: int, duration_sec: float) -> dict[str, Any]:
    return {
        "enabled": True,
        "capture_id": capture_id,
        "label": label,
        "sample_rate": int(sample_rate),
        "target_duration_sec": float(duration_sec),
    }


def should_capture_raw(phase_label: str) -> bool:
    return phase_label.startswith(("baseline_", "authority_", "best_retest_"))


def prepare_trial_capture(
    *,
    server_url: str,
    capture_id: str,
    label: str,
    sample_rate: int,
    duration_sec: float,
) -> dict[str, Any]:
    payload = build_mic_meter_command(
        True,
        raw_capture=build_raw_capture_config(
            capture_id=capture_id,
            label=label,
            sample_rate=sample_rate,
            duration_sec=duration_sec,
        ),
    )
    return post_phone_command(server_url, payload)


def capture_artifact_path(phone_server_run_dir: Path, capture_id: str, label: str) -> Path:
    return phone_server_run_dir / "phone_raw_audio" / f"{capture_id}_{sanitize_label(label)}.wav"


def run_trial(
    *,
    server_url: str,
    phone_server_run_dir: Path,
    sample_rate: int,
    anti_state: ToneState,
    phase_label: str,
    candidate: Candidate,
    score_sec: float,
    poll_sec: float,
    frequency_hz: float,
    band_low_hz: float,
    band_high_hz: float,
    capture_raw: bool,
) -> dict[str, Any]:
    capture_id = make_command_id("raw")
    raw_label = sanitize_label(f"{phase_label}_{int(round(frequency_hz))}hz")
    wav_path: Path | None = None
    if capture_raw:
        prepare_trial_capture(
            server_url=server_url,
            capture_id=capture_id,
            label=raw_label,
            sample_rate=sample_rate,
            duration_sec=score_sec,
        )
        time.sleep(0.15)
    score = collect_score(
        server_url=server_url,
        duration_sec=score_sec,
        poll_sec=poll_sec,
        phase=phase_label,
        candidate=candidate,
        anti_state=anti_state,
    )
    raw_capture_error: str | None = None
    capture_sample_rate: int | None = None
    capture_samples: np.ndarray | None = None
    band_dbfs: float | None = None
    if capture_raw:
        wav_path = capture_artifact_path(phone_server_run_dir, capture_id, raw_label)
        try:
            wait_for_file(wav_path, timeout_sec=max(20.0, score_sec * 30.0))
            capture_sample_rate, capture_samples = load_wav_float(wav_path)
            band_dbfs = band_rms_dbfs(capture_samples, capture_sample_rate, band_low_hz, band_high_hz)
        except Exception as exc:  # noqa: BLE001 - raw capture remains best-effort.
            raw_capture_error = str(exc)
            telemetry_band = score.get("tone_mag_mean_dbfs")
            if isinstance(telemetry_band, (int, float)):
                band_dbfs = float(telemetry_band)
    else:
        telemetry_band = score.get("tone_mag_mean_dbfs")
        if isinstance(telemetry_band, (int, float)):
            band_dbfs = float(telemetry_band)
        elif isinstance(score.get("rms_mean_dbfs"), (int, float)):
            band_dbfs = float(score["rms_mean_dbfs"])
    result = {
        "phase": phase_label,
        "candidate": candidate.__dict__,
        "raw_capture": (
            {
                "capture_id": capture_id,
                "label": raw_label,
                "wav_path": str(wav_path) if wav_path is not None else None,
                "sample_rate": capture_sample_rate,
                "sample_count": int(capture_samples.size) if capture_samples is not None else None,
                "band_low_hz": float(band_low_hz),
                "band_high_hz": float(band_high_hz),
                "band_rms_dbfs": band_dbfs,
                "error": raw_capture_error,
                "band_source": "raw_audio" if raw_capture_error is None else "phone_telemetry",
            }
            if capture_raw
            else None
        ),
        "phone_telemetry": {
            "tone_mag_mean_dbfs": score.get("tone_mag_mean_dbfs"),
            "tone_confidence_mean_db": score.get("tone_confidence_mean_db"),
            "tone_phase_mean_deg": score.get("tone_phase_mean_deg"),
            "tone_stability_mean": score.get("tone_stability_mean"),
            "rms_mean_dbfs": score.get("rms_mean_dbfs"),
            "peak_max_dbfs": score.get("peak_max_dbfs"),
        },
        "score": score,
        "tone_band_rms_dbfs": band_dbfs,
    }
    return result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-output-device", default="JBL Flip 6")
    parser.add_argument("--anti-output-device", default="MacBook Pro Speakers")
    parser.add_argument("--server-port", type=int, default=8765)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--public-base-url", default="http://127.0.0.1:8765")
    parser.add_argument("--output-dir", default="runs/phone_sine_null_sweep")
    parser.add_argument("--mac-output", default="MacBook Pro Speakers")
    parser.add_argument("--mac-output-volume", type=int, default=70)
    parser.add_argument("--frequencies-hz", default="140,180")
    parser.add_argument("--source-amplitude", type=float, default=0.04)
    parser.add_argument("--baseline-repeats", type=int, default=1)
    parser.add_argument("--authority-amplitudes", default="0.03,0.045,0.06")
    parser.add_argument("--sweep-amplitudes", default="0.03,0.045,0.06")
    parser.add_argument("--sweep-phases-deg", default="0,90,180,270")
    parser.add_argument("--best-retest-repeats", type=int, default=1)
    parser.add_argument("--score-sec", type=float, default=0.4)
    parser.add_argument("--settle-sec", type=float, default=0.1)
    parser.add_argument("--poll-sec", type=float, default=0.25)
    parser.add_argument("--band-half-width-hz", type=float, default=10.0)
    parser.add_argument("--source-only-stability-gate-db", type=float, default=1.5)
    parser.add_argument("--authority-deficit-gate-db", type=float, default=6.0)
    parser.add_argument("--phone-media-volume-steps-from-min", type=int, default=None)
    parser.add_argument("--skip-phone-media-volume-calibration", action="store_true", default=False)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    started_at = datetime.now(timezone.utc)
    output_root = Path(args.output_dir)
    run_dir = output_root / started_at.strftime("%Y%m%d-%H%M%S_phone_sine_null_sweep")
    run_dir.mkdir(parents=True, exist_ok=True)
    prep_root = run_dir / "prep"
    prep_root.mkdir(parents=True, exist_ok=True)

    adb = find_adb()
    if adb is None:
        raise RuntimeError("adb not found on PATH")
    adb_ok, adb_detail = read_adb_devices(adb)
    if not adb_ok:
        raise RuntimeError(f"adb device check failed before prep: {adb_detail}")

    prep_cmd = build_preflight_command(args, prep_run_dir=prep_root)
    prep_result = run_command(prep_cmd, label="prepare")
    prep_run_dir = latest_run_dir(prep_root)
    setup_report_path = prep_run_dir / "setup_report.json"
    setup_report = load_json(setup_report_path)
    if not bool(setup_report.get("ok")):
        raise RuntimeError(f"phone testbed prep failed: {setup_report}")

    server_url = args.server_url
    source_device_index, source_device_name = resolve_sounddevice_output_device_spec(args.source_output_device, role="source")
    anti_device_index, anti_device_name = resolve_sounddevice_output_device_spec(args.anti_output_device, role="anti")
    if source_device_index == anti_device_index:
        raise RuntimeError(
            "source and anti output devices resolve to the same physical output; "
            f"source={args.source_output_device!r}->{source_device_index}:{source_device_name}, "
            f"anti={args.anti_output_device!r}->{anti_device_index}:{anti_device_name}"
        )

    post_phone_command(server_url, build_mic_meter_command(True))
    initial_status = wait_for_phone_mic_meter_ready(server_url, require_fresh=True)
    server_state = fetch_json(f"{server_url}/api/state")
    phone_server_run_dir = Path(server_state.get("run_dir_path") or prep_run_dir)

    frequencies = parse_float_list(args.frequencies_hz)
    authority_amplitudes = parse_float_list(args.authority_amplitudes)
    sweep_amplitudes = parse_float_list(args.sweep_amplitudes)
    sweep_phases = parse_phase_list(args.sweep_phases_deg)

    report: dict[str, Any] = {
        "started_utc": started_at.isoformat(),
        "server_url": server_url,
        "public_base_url": args.public_base_url,
        "source_output_device": {
            "spec": args.source_output_device,
            "index": source_device_index,
            "name": source_device_name,
        },
        "anti_output_device": {
            "spec": args.anti_output_device,
            "index": anti_device_index,
            "name": anti_device_name,
        },
        "mac_output": args.mac_output,
        "mac_output_volume": args.mac_output_volume,
        "source_amplitude": args.source_amplitude,
        "frequencies_hz": frequencies,
        "baseline_repeats": int(args.baseline_repeats),
        "authority_amplitudes": authority_amplitudes,
        "sweep_amplitudes": sweep_amplitudes,
        "sweep_phases_deg": sweep_phases,
        "score_sec": float(args.score_sec),
        "settle_sec": float(args.settle_sec),
        "poll_sec": float(args.poll_sec),
        "band_half_width_hz": float(args.band_half_width_hz),
        "source_only_stability_gate_db": float(args.source_only_stability_gate_db),
        "authority_deficit_gate_db": float(args.authority_deficit_gate_db),
        "setup_report": str(setup_report_path),
        "phone_server_run_dir": str(phone_server_run_dir),
        "initial_phone_status": initial_status,
        "frequencies": [],
    }

    source_stream_cache: dict[float, ToneState] = {}
    anti_stream_cache: dict[float, ToneState] = {}

    for frequency_hz in frequencies:
        source_state = source_stream_cache.setdefault(frequency_hz, ToneState(frequency_hz, args.source_amplitude, 0.0))
        anti_state = anti_stream_cache.setdefault(frequency_hz, ToneState(frequency_hz, 0.0, 0.0))
        freq_dir = run_dir / f"{int(round(frequency_hz))}hz"
        freq_dir.mkdir(parents=True, exist_ok=True)

        source_band_low = max(1.0, frequency_hz - args.band_half_width_hz)
        source_band_high = frequency_hz + args.band_half_width_hz
        authority_band_low = source_band_low
        authority_band_high = source_band_high
        baseline_trials: list[dict[str, Any]] = []

        source_stream = sd.OutputStream(
            device=source_device_index,
            channels=2,
            samplerate=44100,
            dtype="float32",
            callback=SineCallback(source_state, 44100),
        )
        anti_stream = sd.OutputStream(
            device=anti_device_index,
            channels=2,
            samplerate=48000,
            dtype="float32",
            callback=SineCallback(anti_state, 48000),
        )

        with source_stream, anti_stream:
            source_state.set(frequency_hz, args.source_amplitude, 0.0)
            anti_state.set(frequency_hz, 0.0, 0.0)

            for repeat_index in range(int(args.baseline_repeats)):
                time.sleep(float(args.settle_sec))
                trial = run_trial(
                    server_url=server_url,
                    phone_server_run_dir=phone_server_run_dir,
                    sample_rate=48000,
                    anti_state=anti_state,
                    phase_label=f"baseline_{repeat_index + 1}",
                    candidate=Candidate(frequency_hz, 0.0, 0.0),
                    score_sec=float(args.score_sec),
                    poll_sec=float(args.poll_sec),
                    frequency_hz=frequency_hz,
                    band_low_hz=source_band_low,
                    band_high_hz=source_band_high,
                    capture_raw=should_capture_raw(f"baseline_{repeat_index + 1}"),
                )
                baseline_trials.append(trial)

            baseline_band_rms_values = [trial["tone_band_rms_dbfs"] for trial in baseline_trials if isinstance(trial.get("tone_band_rms_dbfs"), (int, float))]
            baseline_band_rms = median_dbfs([float(value) for value in baseline_band_rms_values]) if baseline_band_rms_values else None
            baseline_band_span = (
                float(np.max(baseline_band_rms_values) - np.min(baseline_band_rms_values))
                if len(baseline_band_rms_values) >= 2
                else 0.0
            )

            source_only_stable = baseline_band_span <= float(args.source_only_stability_gate_db)

            authority_trials: list[dict[str, Any]] = []
            source_state.set(frequency_hz, 0.0, 0.0)
            anti_state.set(frequency_hz, 0.0, 0.0)
            for amplitude in authority_amplitudes:
                time.sleep(float(args.settle_sec))
                anti_state.set(frequency_hz, amplitude, 0.0)
                trial = run_trial(
                    server_url=server_url,
                    phone_server_run_dir=phone_server_run_dir,
                    sample_rate=48000,
                    anti_state=anti_state,
                    phase_label=f"authority_{amplitude:g}",
                    candidate=Candidate(frequency_hz, amplitude, 0.0),
                    score_sec=float(args.score_sec),
                    poll_sec=float(args.poll_sec),
                    frequency_hz=frequency_hz,
                    band_low_hz=authority_band_low,
                    band_high_hz=authority_band_high,
                    capture_raw=should_capture_raw(f"authority_{amplitude:g}"),
                )
                authority_trials.append(trial)
            anti_state.set(frequency_hz, 0.0, 0.0)

            best_authority_trial = None
            if baseline_band_rms is not None and authority_trials:
                best_authority_trial = max(
                    authority_trials,
                    key=lambda trial: float(trial["tone_band_rms_dbfs"]),
                )
            best_authority_amplitude = best_authority_trial["candidate"]["amplitude"] if best_authority_trial else None
            best_authority_band_rms = best_authority_trial["tone_band_rms_dbfs"] if best_authority_trial else None
            authority_deficit_db = (
                float(best_authority_band_rms) - float(baseline_band_rms)
                if best_authority_band_rms is not None and baseline_band_rms is not None
                else None
            )
            has_authority = authority_deficit_db is not None and authority_deficit_db >= -float(args.authority_deficit_gate_db)

            sweep_trials: list[dict[str, Any]] = []
            best_candidate: dict[str, Any] | None = None
            if has_authority:
                source_state.set(frequency_hz, args.source_amplitude, 0.0)
                anti_state.set(frequency_hz, 0.0, 0.0)
                for amplitude in sweep_amplitudes:
                    for phase_deg in sweep_phases:
                        time.sleep(float(args.settle_sec))
                        anti_state.set(frequency_hz, amplitude, phase_deg)
                        trial = run_trial(
                            server_url=server_url,
                            phone_server_run_dir=phone_server_run_dir,
                            sample_rate=48000,
                            anti_state=anti_state,
                            phase_label=f"sweep_{amplitude:g}_{phase_deg:g}",
                            candidate=Candidate(frequency_hz, amplitude, phase_deg),
                            score_sec=float(args.score_sec),
                            poll_sec=float(args.poll_sec),
                            frequency_hz=frequency_hz,
                            band_low_hz=source_band_low,
                            band_high_hz=source_band_high,
                            capture_raw=should_capture_raw(f"sweep_{amplitude:g}_{phase_deg:g}"),
                        )
                        if baseline_band_rms is not None and isinstance(trial["tone_band_rms_dbfs"], (int, float)):
                            trial["reduction_db"] = float(baseline_band_rms) - float(trial["tone_band_rms_dbfs"])
                        else:
                            trial["reduction_db"] = None
                        sweep_trials.append(trial)
                        if trial["reduction_db"] is not None and (
                            best_candidate is None or float(trial["reduction_db"]) > float(best_candidate["reduction_db"])
                        ):
                            best_candidate = trial
                anti_state.set(frequency_hz, 0.0, 0.0)

            best_retests: list[dict[str, Any]] = []
            if best_candidate is not None:
                best_candidate_candidate = Candidate(
                    frequency_hz=float(best_candidate["candidate"]["frequency_hz"]),
                    amplitude=float(best_candidate["candidate"]["amplitude"]),
                    phase_deg=float(best_candidate["candidate"]["phase_deg"]),
                )
                for repeat_index in range(int(args.best_retest_repeats)):
                    time.sleep(float(args.settle_sec))
                    anti_state.set(
                        frequency_hz,
                        best_candidate_candidate.amplitude,
                        best_candidate_candidate.phase_deg,
                    )
                    trial = run_trial(
                        server_url=server_url,
                        phone_server_run_dir=phone_server_run_dir,
                        sample_rate=48000,
                        anti_state=anti_state,
                        phase_label=f"best_retest_{repeat_index + 1}",
                        candidate=best_candidate_candidate,
                        score_sec=float(args.score_sec),
                        poll_sec=float(args.poll_sec),
                        frequency_hz=frequency_hz,
                        band_low_hz=source_band_low,
                        band_high_hz=source_band_high,
                        capture_raw=should_capture_raw(f"best_retest_{repeat_index + 1}"),
                    )
                    if baseline_band_rms is not None and isinstance(trial["tone_band_rms_dbfs"], (int, float)):
                        trial["reduction_db"] = float(baseline_band_rms) - float(trial["tone_band_rms_dbfs"])
                    else:
                        trial["reduction_db"] = None
                    best_retests.append(trial)
            anti_state.set(frequency_hz, 0.0, 0.0)
            source_state.set(frequency_hz, 0.0, 0.0)

        frequency_report = {
            "frequency_hz": float(frequency_hz),
            "band_low_hz": float(source_band_low),
            "band_high_hz": float(source_band_high),
            "baseline_trials": baseline_trials,
            "baseline_band_rms_dbfs": baseline_band_rms,
            "baseline_band_span_db": baseline_band_span,
            "source_only_stable": source_only_stable,
            "authority_trials": authority_trials,
            "best_authority_trial": best_authority_trial,
            "best_authority_amplitude": best_authority_amplitude,
            "best_authority_band_rms_dbfs": best_authority_band_rms,
            "authority_deficit_db": authority_deficit_db,
            "has_authority": has_authority,
            "sweep_trials": sweep_trials,
            "best_candidate": best_candidate,
            "best_retests": best_retests,
        }
        csv_path = freq_dir / "sweep_results.csv"
        with csv_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=[
                    "frequency_hz",
                    "amplitude",
                    "phase_deg",
                    "tone_band_rms_dbfs",
                    "reduction_db",
                    "capture_id",
                    "raw_audio_wav",
                ],
            )
            writer.writeheader()
            for trial in sweep_trials:
                candidate = trial["candidate"]
                raw_capture = trial["raw_capture"]
                writer.writerow(
                    {
                        "frequency_hz": frequency_hz,
                        "amplitude": candidate["amplitude"],
                        "phase_deg": candidate["phase_deg"],
                        "tone_band_rms_dbfs": trial["tone_band_rms_dbfs"],
                        "reduction_db": trial.get("reduction_db"),
                        "capture_id": raw_capture["capture_id"] if isinstance(raw_capture, dict) else "",
                        "raw_audio_wav": raw_capture["wav_path"] if isinstance(raw_capture, dict) else "",
                    }
                )
        frequency_report["artifacts"] = {
            "sweep_results_csv": str(csv_path),
            "raw_audio": [
                trial["raw_capture"]["wav_path"]
                for trial in baseline_trials + authority_trials + sweep_trials + best_retests
                if isinstance(trial.get("raw_capture"), dict) and trial["raw_capture"].get("wav_path")
            ],
        }
        report["frequencies"].append(frequency_report)

    report["created_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    report["prep_run_dir"] = str(prep_run_dir)
    report["prep_result"] = {
        "returncode": prep_result.returncode,
        "stdout_line_count": len((prep_result.stdout or "").splitlines()),
        "stderr_line_count": len((prep_result.stderr or "").splitlines()),
    }
    report["report_file"] = str(run_dir / "report.json")
    write_json(run_dir / "report.json", report)
    print(json.dumps(report, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
