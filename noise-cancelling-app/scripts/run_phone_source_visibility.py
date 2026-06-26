#!/usr/bin/env python3
"""Measure whether the phone can see a JBL source tone before ANC search."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import sounddevice as sd

from run_phone_quiet_spot_search import (
    Candidate,
    SineCallback,
    ToneState,
    collect_score,
    build_mic_meter_command,
    fetch_heartbeat,
    post_phone_command,
    low_frequency_estimate_from_status,
    numeric_or_none,
    parse_float_list,
)
from src.phone_noise_lab import resolve_sounddevice_output_device_spec
from src.phone_noise_lab import phone_app_is_ready
from src.phone_noise_lab import phone_heartbeat_is_fresh
from src.phone_noise_lab import wait_for_phone_app_ready
from src.phone_noise_lab import wait_for_phone_mic_meter_ready
from src.phone_lab_setup import ensure_macos_output_volume


PREPARE_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "prepare_phone_testbed.py"


def _run_prepare_phone_testbed(*, server_url: str, output_dir: Path, mac_output_volume: int) -> dict[str, Any]:
    parsed = urlparse(server_url)
    port = int(parsed.port or 8765)
    prep_dir = output_dir / "phone_testbed_prep"
    prep_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable,
        str(PREPARE_SCRIPT),
        "--server-url",
        server_url,
        "--public-base-url",
        server_url,
        "--server-port",
        str(port),
        "--adb-reverse-port",
        str(port),
        "--metro-port",
        "8081",
        "--mac-output-volume",
        str(int(mac_output_volume)),
        "--run-dir",
        str(prep_dir),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.stdout:
        print(result.stdout, end="" if result.stdout.endswith("\n") else "\n", flush=True)
    if result.stderr:
        print(result.stderr, end="" if result.stderr.endswith("\n") else "\n", flush=True)
    if result.returncode != 0:
        raise RuntimeError(f"phone testbed prep failed with code {result.returncode}")
    return {
        "ok": True,
        "detail": "phone testbed prepared",
        "returncode": result.returncode,
        "command": cmd,
        "run_dir": str(prep_dir),
    }


def run(args: argparse.Namespace) -> dict[str, Any]:
    started_at = datetime.now(timezone.utc)
    run_dir = Path(args.output_dir) / f"{started_at.strftime('%Y%m%d-%H%M%S')}_phone_source_visibility"
    run_dir.mkdir(parents=True, exist_ok=True)

    source_device_index, source_device_name = resolve_sounddevice_output_device_spec(
        args.source_output_device,
        role="source",
    )

    amplitudes = parse_float_list(args.source_amplitudes)
    config = {
        "started_utc": started_at.isoformat(),
        "server_url": args.server_url,
        "source_output_device": source_device_index,
        "source_output_device_spec": str(args.source_output_device),
        "source_output_device_name": source_device_name,
        "source_frequency_hz": args.source_frequency_hz,
        "source_amplitudes": amplitudes,
        "source_sample_rate": args.source_sample_rate,
        "mac_output_volume": args.mac_output_volume,
        "warmup_sec": args.warmup_sec,
        "measure_sec": args.measure_sec,
        "poll_sec": args.poll_sec,
        "min_confidence_db": args.min_confidence_db,
        "max_frequency_error_hz": args.max_frequency_error_hz,
    }
    (run_dir / "config.json").write_text(json.dumps(config, indent=2) + "\n")

    mac_volume_result = ensure_macos_output_volume(args.mac_output_volume)
    print(f"mac output volume: {mac_volume_result}", flush=True)

    initial_status = fetch_heartbeat(args.server_url)
    if not phone_app_is_ready(initial_status) or not phone_heartbeat_is_fresh(initial_status):
        print("phone state is stale or not ready; running phone testbed prep", flush=True)
        prep_result = _run_prepare_phone_testbed(
            server_url=args.server_url,
            output_dir=run_dir,
            mac_output_volume=args.mac_output_volume,
        )
        print(f"prep result: {prep_result}", flush=True)
        initial_status = wait_for_phone_app_ready(args.server_url, require_fresh=True)
    else:
        initial_status = wait_for_phone_app_ready(args.server_url, require_fresh=True)

    post_phone_command(
        args.server_url,
        build_mic_meter_command(True, target_tone_frequency_hz=args.source_frequency_hz),
    )
    if initial_status.get("screen") != "phone-noise-source":
        raise RuntimeError(f"phone is not on expected app screen: {initial_status}")
    initial_status = wait_for_phone_mic_meter_ready(args.server_url, require_fresh=True)

    source_state = ToneState(args.source_frequency_hz, 0.0, 0.0)
    all_samples: list[dict[str, Any]] = []
    results: list[dict[str, Any]] = []
    ambient_score: dict[str, Any] | None = None

    stream = sd.OutputStream(
        device=source_device_index,
        channels=2,
        samplerate=args.source_sample_rate,
        dtype="float32",
        callback=SineCallback(source_state, args.source_sample_rate),
    )

    try:
        with stream:
            source_state.set(args.source_frequency_hz, 0.0, 0.0)
            print(f"source ambient baseline: warming {args.warmup_sec:.1f}s", flush=True)
            time.sleep(args.warmup_sec)
            ambient_score = collect_score(
                server_url=args.server_url,
                duration_sec=args.measure_sec,
                poll_sec=args.poll_sec,
                phase="ambient",
                candidate=Candidate(args.source_frequency_hz, 0.0, 0.0),
            )
            all_samples.extend(ambient_score.pop("samples"))
            print(
                f"  ambient rms={ambient_score['rms_mean_dbfs']} tone={ambient_score['tone_mag_mean_dbfs']}",
                flush=True,
            )

            for amplitude in amplitudes:
                candidate = Candidate(args.source_frequency_hz, amplitude, 0.0)
                source_state.set(candidate.frequency_hz, candidate.amplitude, candidate.phase_deg)
                print(f"source amplitude {amplitude}: warming {args.warmup_sec:.1f}s", flush=True)
                time.sleep(args.warmup_sec)
                score = collect_score(
                    server_url=args.server_url,
                    duration_sec=args.measure_sec,
                    poll_sec=args.poll_sec,
                    phase=f"source_{amplitude:g}",
                    candidate=candidate,
                )
                all_samples.extend(score.pop("samples"))
                ambient_rms = numeric_or_none(ambient_score.get("rms_mean_dbfs")) if ambient_score is not None else None
                ambient_tone = numeric_or_none(ambient_score.get("tone_mag_mean_dbfs")) if ambient_score is not None else None
                source_rms = numeric_or_none(score.get("rms_mean_dbfs"))
                source_tone = numeric_or_none(score.get("tone_mag_mean_dbfs"))
                rms_delta_db = source_rms - ambient_rms if source_rms is not None and ambient_rms is not None else None
                tone_delta_db = source_tone - ambient_tone if source_tone is not None and ambient_tone is not None else None
                estimate = low_frequency_estimate_from_status(fetch_heartbeat(args.server_url))
                visible = isinstance(tone_delta_db, (int, float)) and tone_delta_db >= args.min_tone_delta_db
                result = {
                    "candidate": candidate.__dict__,
                    "ambient_score": ambient_score,
                    "warmup_estimate": estimate,
                    "frequency_error_hz": None,
                    "ambient_rms_dbfs": ambient_rms,
                    "ambient_tone_mag_dbfs": ambient_tone,
                    "source_rms_dbfs": source_rms,
                    "source_tone_mag_dbfs": source_tone,
                    "rms_delta_db": rms_delta_db,
                    "tone_delta_db": tone_delta_db,
                    "visible": bool(visible),
                    "score": score,
                }
                print(
                    f"  estimate={estimate} rms={score['rms_mean_dbfs']} tone_delta={tone_delta_db} visible={visible}",
                    flush=True,
                )
                results.append(result)
    finally:
        try:
            post_phone_command(args.server_url, build_mic_meter_command(False))
        except Exception as exc:  # noqa: BLE001 - best-effort cleanup.
            print(f"failed to disable phone mic meter during cleanup: {exc}", flush=True)

    source_state.set(args.source_frequency_hz, 0.0, 0.0)

    samples_path = run_dir / "phone_mic_samples.jsonl"
    with samples_path.open("w") as sample_file:
        for sample in all_samples:
            sample_file.write(json.dumps(sample) + "\n")

    report = {
        "run_dir": str(run_dir),
        "config": config,
        "initial_phone_status": initial_status,
        "mac_output_volume_result": mac_volume_result,
        "ambient_score": ambient_score,
        "results": results,
        "visible_amplitudes": [
            result["candidate"]["amplitude"]
            for result in results
            if result["visible"]
        ],
        "artifacts": {
            "config": str(run_dir / "config.json"),
            "samples": str(samples_path),
            "report": str(run_dir / "report.json"),
        },
    }
    (run_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    (Path(args.output_dir) / "latest_report.json").write_text(
        json.dumps(
            {
                "report_path": str(run_dir / "report.json"),
                "updated_utc": started_at.isoformat(),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2), flush=True)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--source-output-device", required=True)
    parser.add_argument("--source-frequency-hz", type=float, default=80.0)
    parser.add_argument("--source-amplitudes", default="0.04,0.06,0.08,0.10,0.12")
    parser.add_argument("--source-sample-rate", type=int, default=44100)
    parser.add_argument("--mac-output-volume", type=int, default=70)
    parser.add_argument("--warmup-sec", type=float, default=8.0)
    parser.add_argument("--measure-sec", type=float, default=3.0)
    parser.add_argument("--poll-sec", type=float, default=0.25)
    parser.add_argument("--min-tone-delta-db", type=float, default=6.0)
    parser.add_argument("--min-confidence-db", type=float, default=6.0)
    parser.add_argument("--max-frequency-error-hz", type=float, default=5.0)
    parser.add_argument("--output-dir", default="runs/phone_source_visibility")
    args = parser.parse_args()
    run(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
