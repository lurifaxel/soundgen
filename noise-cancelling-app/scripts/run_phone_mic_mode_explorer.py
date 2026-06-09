#!/usr/bin/env python3
"""Explore rawer phone mic capture modes by iterating through Android audio sources."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import urllib.request

import sounddevice as sd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from run_phone_quiet_spot_search import (
    Candidate,
    SineCallback,
    ToneState,
    collect_score,
    low_frequency_estimate_from_status,
    numeric_or_none,
)
from src.phone_noise_lab import (
    build_mic_meter_command,
    make_command_id,
    resolve_sounddevice_output_device_spec,
    post_phone_command,
    wait_for_phone_app_ready,
    write_json,
)
from src.phone_lab_setup import ensure_macos_output_volume

PREPARE_SCRIPT = ROOT / "scripts" / "prepare_phone_testbed.py"

# Standard Android AudioSource values.
# See: https://developer.android.com/reference/android/media/MediaRecorder.AudioSource
AUDIO_SOURCES = [
    "default",
    "unprocessed",
    "voice_recognition",
    "voice_communication",
    "voice_performance",
    "mic",
    "camcorder",
]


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


def fetch_json(url: str, timeout_sec: float = 3.0) -> dict[str, Any]:
    try:
        with urllib.request.urlopen(url, timeout=timeout_sec) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return payload if isinstance(payload, dict) else {}
    except Exception as exc:
        print(f"[fetch] error connecting to {url}: {exc}")
        return {}


def wait_for_requested_mic_source(
    server_url: str,
    source: str,
    *,
    timeout_sec: float,
    poll_sec: float = 0.25,
) -> dict[str, Any]:
    deadline = time.time() + timeout_sec
    last_status: dict[str, Any] | None = None
    while time.time() < deadline:
        heartbeat = fetch_json(f"{server_url}/api/phone-heartbeat")
        status = heartbeat.get("status", {})
        mic_meter = status.get("mic_meter", {})
        active_config = mic_meter.get("active_mic_config")
        if isinstance(active_config, dict) and active_config.get("audio_source") == source:
            return mic_meter if isinstance(mic_meter, dict) else {}
        last_status = mic_meter if isinstance(mic_meter, dict) else None
        time.sleep(poll_sec)
    raise RuntimeError(
        f"mic source {source!r} did not become active before timeout: {last_status or '<missing>'}"
    )


def wait_for_phone_state_command_kind(
    server_url: str,
    command_kind: str,
    *,
    timeout_sec: float,
    poll_sec: float = 0.25,
) -> dict[str, Any]:
    deadline = time.time() + timeout_sec
    last_status: dict[str, Any] | None = None
    while time.time() < deadline:
        state = fetch_json(f"{server_url}/api/state")
        current_command = state.get("current_command", {})
        if isinstance(current_command, dict) and current_command.get("kind") == command_kind:
            return state if isinstance(state, dict) else {}
        last_status = state if isinstance(state, dict) else None
        time.sleep(poll_sec)
    raise RuntimeError(
        f"phone state did not report command kind {command_kind!r} before timeout: {last_status or '<missing>'}"
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-port", type=int, default=8765)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--public-base-url", default="http://127.0.0.1:8765")
    parser.add_argument("--output-dir", default="runs/phone_mic_mode_explorer")
    parser.add_argument("--capture-sec", type=float, default=0.5)
    parser.add_argument("--wait-sec", type=float, default=60.0)
    parser.add_argument("--sources", nargs="+", default=AUDIO_SOURCES, help="List of Android audio sources to explore")
    parser.add_argument("--tone-output-device", default="MacBook Pro Speakers")
    parser.add_argument("--tone-frequency-hz", type=float, default=180.0)
    parser.add_argument("--tone-amplitude", type=float, default=0.04)
    parser.add_argument("--tone-sample-rate", type=int, default=44100)
    parser.add_argument("--tone-mac-output-volume", type=int, default=70)
    parser.add_argument("--tone-warmup-sec", type=float, default=0.5)
    parser.add_argument("--tone-measure-sec", type=float, default=1.5)
    parser.add_argument("--tone-poll-sec", type=float, default=0.25)
    parser.add_argument("--min-tone-delta-db", type=float, default=6.0)
    return parser.parse_args()


def measure_tone_response(
    source: str,
    *,
    server_url: str,
    tone_output_device: str,
    tone_frequency_hz: float,
    tone_amplitude: float,
    tone_sample_rate: int,
    tone_mac_output_volume: int,
    tone_warmup_sec: float,
    tone_measure_sec: float,
    tone_poll_sec: float,
    min_tone_delta_db: float,
) -> dict[str, Any]:
    tone_device_index, tone_device_name = resolve_sounddevice_output_device_spec(
        tone_output_device,
        role="tone",
    )
    mac_volume_result = ensure_macos_output_volume(tone_mac_output_volume)
    post_phone_command(
        server_url,
        build_mic_meter_command(
            True,
            mic_config={"audio_source": source},
            target_tone_frequency_hz=tone_frequency_hz,
        ),
    )
    wait_for_phone_app_ready(server_url)
    wait_for_requested_mic_source(server_url, source, timeout_sec=max(2.0, tone_warmup_sec + tone_measure_sec))

    tone_state = ToneState(tone_frequency_hz, 0.0, 0.0)
    ambient_score: dict[str, Any] | None = None
    tone_score: dict[str, Any] | None = None
    stream = sd.OutputStream(
        device=tone_device_index,
        channels=2,
        samplerate=tone_sample_rate,
        dtype="float32",
        callback=SineCallback(tone_state, tone_sample_rate),
    )
    with stream:
        tone_state.set(tone_frequency_hz, 0.0, 0.0)
        time.sleep(tone_warmup_sec)
        ambient_score = collect_score(
            server_url=server_url,
            duration_sec=tone_measure_sec,
            poll_sec=tone_poll_sec,
            phase=f"{source}_tone_ambient",
            candidate=Candidate(tone_frequency_hz, 0.0, 0.0),
        )
        tone_state.set(tone_frequency_hz, tone_amplitude, 0.0)
        time.sleep(tone_warmup_sec)
        tone_score = collect_score(
            server_url=server_url,
            duration_sec=tone_measure_sec,
            poll_sec=tone_poll_sec,
            phase=f"{source}_tone_{tone_amplitude:g}",
            candidate=Candidate(tone_frequency_hz, tone_amplitude, 0.0),
        )

    ambient_rms = numeric_or_none(ambient_score.get("rms_mean_dbfs")) if ambient_score is not None else None
    ambient_tone = numeric_or_none(ambient_score.get("tone_mag_mean_dbfs")) if ambient_score is not None else None
    tone_rms = numeric_or_none(tone_score.get("rms_mean_dbfs")) if tone_score is not None else None
    tone_tone = numeric_or_none(tone_score.get("tone_mag_mean_dbfs")) if tone_score is not None else None
    rms_delta_db = tone_rms - ambient_rms if tone_rms is not None and ambient_rms is not None else None
    tone_delta_db = tone_tone - ambient_tone if tone_tone is not None and ambient_tone is not None else None
    heartbeat = fetch_json(f"{server_url}/api/phone-heartbeat")
    estimate = low_frequency_estimate_from_status(heartbeat.get("status", {}))
    visible = isinstance(tone_delta_db, (int, float)) and tone_delta_db >= min_tone_delta_db

    return {
        "tone_output_device": tone_device_index,
        "tone_output_device_name": tone_device_name,
        "tone_frequency_hz": float(tone_frequency_hz),
        "tone_amplitude": float(tone_amplitude),
        "tone_sample_rate": int(tone_sample_rate),
        "tone_mac_output_volume": int(tone_mac_output_volume),
        "tone_mac_output_volume_result": mac_volume_result,
        "ambient_score": ambient_score,
        "tone_score": tone_score,
        "ambient_rms_dbfs": ambient_rms,
        "ambient_tone_mag_dbfs": ambient_tone,
        "tone_rms_dbfs": tone_rms,
        "tone_tone_mag_dbfs": tone_tone,
        "rms_delta_db": rms_delta_db,
        "tone_delta_db": tone_delta_db,
        "tone_visible": bool(visible),
        "low_frequency_estimate": estimate,
    }


def explore_mode(
    source: str,
    *,
    server_url: str,
    sample_rate: int,
    capture_sec: float,
    wait_sec: float,
    tone_output_device: str,
    tone_frequency_hz: float,
    tone_amplitude: float,
    tone_sample_rate: int,
    tone_mac_output_volume: int,
    tone_warmup_sec: float,
    tone_measure_sec: float,
    tone_poll_sec: float,
    min_tone_delta_db: float,
) -> dict[str, Any]:
    print(f"\n>>> Exploring mode: {source}", flush=True)

    capture_id = make_command_id(f"raw_{source}")
    capture_label = f"explorer_{source}"

    post_phone_command(server_url, build_mic_meter_command(False))
    wait_for_phone_state_command_kind(server_url, "disable_mic_meter", timeout_sec=max(2.0, wait_sec / 3.0))
    time.sleep(min(1.0, max(0.25, wait_sec / 12.0)))

    command = build_mic_meter_command(
        True,
        mic_config={"audio_source": source},
        raw_capture={
            "enabled": True,
            "capture_id": capture_id,
            "label": capture_label,
            "sample_rate": sample_rate,
            "target_duration_sec": capture_sec,
        },
    )

    print(f"[{source}] sending enable_mic_meter command...", flush=True)
    post_phone_command(server_url, command)

    # Wait for the phone to report the new mode and finish capture
    deadline = time.time() + wait_sec
    captured_status: dict[str, Any] | None = None

    print(f"[{source}] waiting for capture and status reporting...", flush=True)
    while time.time() < deadline:
        heartbeat = fetch_json(f"{server_url}/api/phone-heartbeat")
        status = heartbeat.get("status", {})
        mic_meter = status.get("mic_meter", {})

        # Check if the requested source is active
        active_config = mic_meter.get("active_mic_config")
        if not isinstance(active_config, dict):
            active_config = {}
        if active_config.get("audio_source") == source:
            raw_capture = mic_meter.get("raw_audio_capture")
            if isinstance(raw_capture, dict) and raw_capture.get("capture_id") == capture_id and (
                raw_capture.get("uploaded") or raw_capture.get("error")
            ):
                captured_status = mic_meter
                print(f"[{source}] capture completed (uploaded={raw_capture.get('uploaded')})", flush=True)
                break

        time.sleep(1.0)

    if not captured_status:
        print(f"[{source}] TIMEOUT waiting for capture", flush=True)
        # Try to get whatever status we have
        heartbeat = fetch_json(f"{server_url}/api/phone-heartbeat")
        captured_status = heartbeat.get("status", {}).get("mic_meter")

    print(f"[{source}] running tone probe...", flush=True)
    try:
        tone_probe = measure_tone_response(
            source,
            server_url=server_url,
            tone_output_device=tone_output_device,
            tone_frequency_hz=tone_frequency_hz,
            tone_amplitude=tone_amplitude,
            tone_sample_rate=tone_sample_rate,
            tone_mac_output_volume=tone_mac_output_volume,
            tone_warmup_sec=tone_warmup_sec,
            tone_measure_sec=tone_measure_sec,
            tone_poll_sec=tone_poll_sec,
            min_tone_delta_db=min_tone_delta_db,
        )
    except Exception as exc:
        tone_probe = {
            "tone_output_device_name": tone_output_device,
            "tone_frequency_hz": float(tone_frequency_hz),
            "tone_amplitude": float(tone_amplitude),
            "tone_visible": False,
            "error": str(exc),
        }
        print(f"[{source}] tone probe failed: {exc}", flush=True)

    return {
        "source": source,
        "captured_status": captured_status,
        "tone_probe": tone_probe,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }


def build_prepare_command(args: argparse.Namespace, prep_dir: Path) -> list[str]:
    return [
        sys.executable,
        str(PREPARE_SCRIPT),
        "--run-dir",
        str(prep_dir),
        "--restart-phone-server",
        "--server-url",
        args.server_url,
        "--public-base-url",
        args.public_base_url,
        "--server-port",
        str(args.server_port),
    ]


def main() -> int:
    args = parse_args()
    started_at = datetime.now(timezone.utc)
    run_dir = Path(args.output_dir) / started_at.strftime("%Y%m%d-%H%M%S_phone_mic_mode_explorer")
    run_dir.mkdir(parents=True, exist_ok=True)

    print(f"--- Phone Mic Mode Explorer ---")
    print(f"Run directory: {run_dir}")

    # Prepare the testbed
    prep_dir = run_dir / "prep"
    prep_dir.mkdir(parents=True, exist_ok=True)
    prep_cmd = build_prepare_command(args, prep_dir)
    run_command(prep_cmd, label="prepare")

    # Get initial state
    state = fetch_json(f"{args.server_url}/api/state")
    sample_rate = int(state.get("sample_rate") or 48000)

    # Wait for phone
    print("Waiting for phone to be ready...")
    wait_for_phone_app_ready(args.server_url, timeout_sec=args.wait_sec)

    results = []
    for source in args.sources:
        result = explore_mode(
            source,
            server_url=args.server_url,
            sample_rate=sample_rate,
            capture_sec=args.capture_sec,
            wait_sec=args.wait_sec,
            tone_output_device=args.tone_output_device,
            tone_frequency_hz=args.tone_frequency_hz,
            tone_amplitude=args.tone_amplitude,
            tone_sample_rate=args.tone_sample_rate,
            tone_mac_output_volume=args.tone_mac_output_volume,
            tone_warmup_sec=args.tone_warmup_sec,
            tone_measure_sec=args.tone_measure_sec,
            tone_poll_sec=args.tone_poll_sec,
            min_tone_delta_db=args.min_tone_delta_db,
        )
        results.append(result)

    # Final report
    report = {
        "started_at": started_at.isoformat(),
        "args": vars(args),
        "results": results,
        "completed_at": datetime.now(timezone.utc).isoformat(),
    }

    report_path = run_dir / "report.json"
    write_json(report_path, report)

    print(f"\n--- Exploration Finished ---")
    print(f"Report saved to: {report_path}")

    # Summary table
    print("\nSummary:")
    print(f"{'Source':<20} | {'Active Source':<20} | {'AGC':<5} | {'NS':<5} | {'AEC':<5} | {'Tone Δ':<8} | {'Status'}")
    print("-" * 100)
    for res in results:
        src = res["source"]
        status = res["captured_status"] or {}
        tone_probe = res.get("tone_probe") or {}
        active_config = status.get("active_mic_config")
        if not isinstance(active_config, dict):
            active_config = {}
        active_src = active_config.get("audio_source", "unknown")
        effects = status.get("audio_effects", {})
        agc = "ON" if effects.get("agc_enabled") else "OFF"
        ns = "ON" if effects.get("ns_enabled") else "OFF"
        aec = "ON" if effects.get("aec_enabled") else "OFF"
        uploaded = "OK" if (status.get("raw_audio_capture") or {}).get("uploaded") else "FAIL"
        tone_delta = tone_probe.get("tone_delta_db")
        tone_delta_text = "n/a" if tone_delta is None else f"{float(tone_delta):.1f}"

        print(f"{src:<20} | {active_src:<20} | {agc:<5} | {ns:<5} | {aec:<5} | {tone_delta_text:<8} | {uploaded}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
