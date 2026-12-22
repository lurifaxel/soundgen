#!/usr/bin/env python3
"""Play a very quiet burst on the JBL speaker every few minutes.

This is a maintenance loop, not an experiment. It keeps the speaker awake
without a constant tone by playing short, quiet bursts on a fixed interval.
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
import sys

import numpy as np
import sounddevice as sd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.phone_noise_lab import generate_tone_wave, make_command_id, resolve_sounddevice_output_device_spec, write_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-device", default="JBL Flip 6")
    parser.add_argument("--frequency-hz", type=float, default=180.0)
    parser.add_argument("--amplitude", type=float, default=0.005)
    parser.add_argument("--burst-sec", type=float, default=2.0)
    parser.add_argument("--interval-sec", type=float, default=300.0)
    parser.add_argument("--cycles", type=int, default=12)
    parser.add_argument("--sample-rate", type=int, default=44100)
    parser.add_argument("--output-dir", default="runs/jbl_keepalive")
    return parser.parse_args()


def build_keepalive_schedule(
    started_at: datetime,
    *,
    interval_sec: float,
    cycles: int,
) -> list[dict[str, str]]:
    if cycles <= 0:
        raise ValueError("cycles must be a positive integer")
    schedule: list[dict[str, str]] = []
    step = timedelta(seconds=float(interval_sec))
    for index in range(cycles):
        scheduled_start = started_at + step * index
        schedule.append(
            {
                "cycle": str(index + 1),
                "scheduled_start_utc": scheduled_start.astimezone(timezone.utc).isoformat(),
            }
        )
    return schedule


def build_keepalive_tone_asset(
    run_dir: Path,
    *,
    sample_rate: int,
    frequency_hz: float,
    amplitude: float,
    burst_sec: float,
) -> dict[str, Any]:
    command_id = make_command_id("keepalive")
    audio_file = f"{command_id}.wav"
    audio_path = run_dir / audio_file
    wave = generate_tone_wave(sample_rate, frequency_hz, amplitude, burst_sec)
    pcm16 = np.asarray(np.round(np.clip(wave, -1.0, 1.0) * 32767.0), dtype=np.int16)
    from scipy.io import wavfile

    wavfile.write(audio_path, int(sample_rate), pcm16)
    return {
        "command_id": command_id,
        "audio_file": audio_file,
        "audio_path": str(audio_path),
        "sample_rate": int(sample_rate),
        "frequency_hz": float(frequency_hz),
        "amplitude": float(amplitude),
        "burst_sec": float(burst_sec),
    }


def main() -> int:
    args = parse_args()
    started_at = datetime.now(timezone.utc)
    run_dir = Path(args.output_dir) / started_at.strftime("%Y%m%d-%H%M%S_jbl_keepalive")
    run_dir.mkdir(parents=True, exist_ok=True)

    device_index, device_name = resolve_sounddevice_output_device_spec(args.output_device, role="keepalive")
    tone_asset = build_keepalive_tone_asset(
        run_dir,
        sample_rate=int(args.sample_rate),
        frequency_hz=float(args.frequency_hz),
        amplitude=float(args.amplitude),
        burst_sec=float(args.burst_sec),
    )
    schedule = build_keepalive_schedule(
        started_at,
        interval_sec=float(args.interval_sec),
        cycles=int(args.cycles),
    )

    tone_wave = generate_tone_wave(
        int(args.sample_rate),
        float(args.frequency_hz),
        float(args.amplitude),
        float(args.burst_sec),
    )
    stereo_wave = np.column_stack([tone_wave, tone_wave])

    report: dict[str, Any] = {
        "started_utc": started_at.isoformat(),
        "output_device": device_index,
        "output_device_name": device_name,
        "output_device_spec": str(args.output_device),
        "frequency_hz": float(args.frequency_hz),
        "amplitude": float(args.amplitude),
        "burst_sec": float(args.burst_sec),
        "interval_sec": float(args.interval_sec),
        "cycles": int(args.cycles),
        "sample_rate": int(args.sample_rate),
        "tone_asset": tone_asset,
        "schedule": schedule,
        "bursts": [],
    }

    print(
        f"[keepalive] device={device_name} freq={args.frequency_hz:.1f}Hz amp={args.amplitude:.4f} "
        f"burst={args.burst_sec:.1f}s interval={args.interval_sec:.1f}s cycles={args.cycles}",
        flush=True,
    )

    for index, item in enumerate(schedule, start=1):
        scheduled_start = datetime.fromisoformat(item["scheduled_start_utc"])
        now = datetime.now(timezone.utc)
        sleep_sec = max(0.0, (scheduled_start - now).total_seconds())
        if sleep_sec > 0:
            time.sleep(sleep_sec)

        actual_start = datetime.now(timezone.utc)
        print(f"[keepalive] cycle {index:02d}/{args.cycles} playing", flush=True)
        sd.play(stereo_wave, samplerate=int(args.sample_rate), device=device_index)
        sd.wait()
        actual_end = datetime.now(timezone.utc)

        report["bursts"].append(
            {
                "cycle": index,
                "scheduled_start_utc": item["scheduled_start_utc"],
                "actual_start_utc": actual_start.isoformat(),
                "actual_end_utc": actual_end.isoformat(),
                "duration_sec": (actual_end - actual_start).total_seconds(),
            }
        )

    report_path = run_dir / "report.json"
    write_json(report_path, report)
    print(json.dumps(report, indent=2))
    print(f"saved report in {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
