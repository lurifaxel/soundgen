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

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.phone_noise_lab import (
    build_mic_meter_command,
    make_command_id,
    post_phone_command,
    wait_for_phone_mic_meter_ready,
    write_json,
)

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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-port", type=int, default=8765)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--public-base-url", default="http://127.0.0.1:8765")
    parser.add_argument("--output-dir", default="runs/phone_mic_mode_explorer")
    parser.add_argument("--capture-sec", type=float, default=0.5)
    parser.add_argument("--wait-sec", type=float, default=60.0)
    parser.add_argument("--sources", nargs="+", default=AUDIO_SOURCES, help="List of Android audio sources to explore")
    return parser.parse_args()


def explore_mode(
    source: str,
    *,
    server_url: str,
    sample_rate: int,
    capture_sec: float,
    wait_sec: float,
) -> dict[str, Any]:
    print(f"\n>>> Exploring mode: {source}", flush=True)

    capture_id = make_command_id(f"raw_{source}")
    capture_label = f"explorer_{source}"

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
            raw_capture = mic_meter.get("raw_audio_capture", {})
            if raw_capture.get("capture_id") == capture_id and (raw_capture.get("uploaded") or raw_capture.get("error")):
                captured_status = mic_meter
                print(f"[{source}] capture completed (uploaded={raw_capture.get('uploaded')})", flush=True)
                break

        time.sleep(1.0)

    if not captured_status:
        print(f"[{source}] TIMEOUT waiting for capture", flush=True)
        # Try to get whatever status we have
        heartbeat = fetch_json(f"{server_url}/api/phone-heartbeat")
        captured_status = heartbeat.get("status", {}).get("mic_meter")

    return {
        "source": source,
        "captured_status": captured_status,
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
    wait_for_phone_mic_meter_ready(args.server_url, timeout_sec=args.wait_sec)

    results = []
    for source in args.sources:
        result = explore_mode(
            source,
            server_url=args.server_url,
            sample_rate=sample_rate,
            capture_sec=args.capture_sec,
            wait_sec=args.wait_sec,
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
    print(f"{'Source':<20} | {'Active Source':<20} | {'AGC':<5} | {'NS':<5} | {'AEC':<5} | {'Status'}")
    print("-" * 85)
    for res in results:
        src = res["source"]
        status = res["captured_status"] or {}
        active_config = status.get("active_mic_config")
        if not isinstance(active_config, dict):
            active_config = {}
        active_src = active_config.get("audio_source", "unknown")
        effects = status.get("audio_effects", {})
        agc = "ON" if effects.get("agc_enabled") else "OFF"
        ns = "ON" if effects.get("ns_enabled") else "OFF"
        aec = "ON" if effects.get("aec_enabled") else "OFF"
        uploaded = "OK" if (status.get("raw_audio_capture") or {}).get("uploaded") else "FAIL"

        print(f"{src:<20} | {active_src:<20} | {agc:<5} | {ns:<5} | {aec:<5} | {uploaded}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
