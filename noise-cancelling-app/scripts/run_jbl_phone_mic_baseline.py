#!/usr/bin/env python3
"""Play a Mac-output tone and measure Android phone mic telemetry."""

from __future__ import annotations

import argparse
import json
import math
import time
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import sounddevice as sd


@dataclass
class PhaseSummary:
    count: int
    rms_mean_dbfs: float | None
    rms_max_dbfs: float | None
    peak_max_dbfs: float | None


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")


def fetch_heartbeat(server_url: str, timeout_sec: float = 1.0) -> dict[str, Any]:
    url = server_url.rstrip("/") + "/api/phone-heartbeat"
    with urllib.request.urlopen(url, timeout=timeout_sec) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not payload.get("ok"):
        raise RuntimeError(f"phone heartbeat was not ok: {payload}")
    return payload["status"]


def phase_for_elapsed(elapsed: float, pre_sec: float, tone_sec: float) -> str:
    if elapsed < pre_sec:
        return "pre"
    if elapsed < pre_sec + tone_sec:
        return "tone"
    return "post"


def summarize_phase(samples: list[dict[str, Any]], phase: str) -> PhaseSummary:
    phase_samples = [sample for sample in samples if sample["phase"] == phase]
    rms_values = [
        sample["mic_meter"]["rms_dbfs"]
        for sample in phase_samples
        if isinstance(sample.get("mic_meter"), dict)
        and isinstance(sample["mic_meter"].get("rms_dbfs"), (int, float))
    ]
    peak_values = [
        sample["mic_meter"]["peak_dbfs"]
        for sample in phase_samples
        if isinstance(sample.get("mic_meter"), dict)
        and isinstance(sample["mic_meter"].get("peak_dbfs"), (int, float))
    ]
    return PhaseSummary(
        count=len(phase_samples),
        rms_mean_dbfs=float(np.mean(rms_values)) if rms_values else None,
        rms_max_dbfs=float(np.max(rms_values)) if rms_values else None,
        peak_max_dbfs=float(np.max(peak_values)) if peak_values else None,
    )


def generate_tone(frequency_hz: float, amplitude: float, duration_sec: float, sample_rate: int) -> np.ndarray:
    sample_count = int(math.ceil(duration_sec * sample_rate))
    t = np.arange(sample_count, dtype=np.float32) / float(sample_rate)
    tone = amplitude * np.sin(2.0 * math.pi * frequency_hz * t)
    stereo = np.column_stack([tone, tone]).astype(np.float32)
    return stereo


def run(args: argparse.Namespace) -> dict[str, Any]:
    started_at = datetime.now(timezone.utc)
    run_dir = Path(args.output_dir) / f"{started_at.strftime('%Y%m%d-%H%M%S')}_{int(args.frequency_hz)}hz_jbl_phone_baseline"
    run_dir.mkdir(parents=True, exist_ok=True)

    config = {
        "started_utc": started_at.isoformat(),
        "server_url": args.server_url,
        "output_device": args.output_device,
        "frequency_hz": args.frequency_hz,
        "amplitude": args.amplitude,
        "sample_rate": args.sample_rate,
        "pre_sec": args.pre_sec,
        "tone_sec": args.tone_sec,
        "post_sec": args.post_sec,
        "poll_sec": args.poll_sec,
    }
    (run_dir / "config.json").write_text(json.dumps(config, indent=2) + "\n")

    initial_status = fetch_heartbeat(args.server_url)
    if initial_status.get("screen") != "phone-noise-source":
        raise RuntimeError(f"phone is not on expected screen: {initial_status}")
    mic_meter = initial_status.get("mic_meter")
    if not isinstance(mic_meter, dict) or not mic_meter.get("ok"):
        raise RuntimeError(f"phone mic meter is not ready: {initial_status}")

    total_sec = args.pre_sec + args.tone_sec + args.post_sec
    tone = generate_tone(args.frequency_hz, args.amplitude, args.tone_sec, args.sample_rate)
    samples: list[dict[str, Any]] = []

    start_monotonic = time.monotonic()
    playback_started = False
    playback_done = False
    while True:
        elapsed = time.monotonic() - start_monotonic
        if elapsed >= args.pre_sec and not playback_started:
            sd.play(tone, samplerate=args.sample_rate, device=args.output_device, blocking=False)
            playback_started = True
        if playback_started and elapsed >= args.pre_sec + args.tone_sec:
            sd.stop()
            playback_done = True
        if elapsed > total_sec:
            break

        try:
            status = fetch_heartbeat(args.server_url)
            sample = {
                "elapsed_sec": elapsed,
                "phase": phase_for_elapsed(elapsed, args.pre_sec, args.tone_sec),
                "screen": status.get("screen"),
                "connection_state": status.get("connection_state"),
                "mic_meter": status.get("mic_meter"),
                "phone_updated_utc": status.get("updated_utc"),
            }
            samples.append(sample)
            print(
                f"{sample['phase']:>4} {elapsed:5.2f}s "
                f"rms={sample['mic_meter'].get('rms_dbfs') if isinstance(sample['mic_meter'], dict) else None} "
                f"peak={sample['mic_meter'].get('peak_dbfs') if isinstance(sample['mic_meter'], dict) else None}",
                flush=True,
            )
        except Exception as exc:  # noqa: BLE001 - keep collecting after transient heartbeat misses.
            samples.append(
                {
                    "elapsed_sec": elapsed,
                    "phase": phase_for_elapsed(elapsed, args.pre_sec, args.tone_sec),
                    "error": str(exc),
                }
            )
            print(f"heartbeat error at {elapsed:.2f}s: {exc}", flush=True)

        time.sleep(args.poll_sec)
    sd.stop()

    samples_path = run_dir / "phone_mic_samples.jsonl"
    with samples_path.open("w") as sample_file:
        for sample in samples:
            sample_file.write(json.dumps(sample) + "\n")

    summaries = {phase: asdict(summarize_phase(samples, phase)) for phase in ("pre", "tone", "post")}
    pre_rms = summaries["pre"]["rms_mean_dbfs"]
    tone_rms = summaries["tone"]["rms_mean_dbfs"]
    tone_vs_pre = None
    if isinstance(pre_rms, (int, float)) and isinstance(tone_rms, (int, float)):
        tone_vs_pre = tone_rms - pre_rms

    report = {
        "run_dir": str(run_dir),
        "config": config,
        "initial_phone_status": initial_status,
        "playback_started": playback_started,
        "playback_done": playback_done,
        "phase_summaries": summaries,
        "tone_vs_pre_rms_mean_delta_db": tone_vs_pre,
        "artifacts": {
            "config": str(run_dir / "config.json"),
            "samples": str(samples_path),
            "report": str(run_dir / "report.json"),
        },
    }
    (run_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--output-device", type=int, required=True)
    parser.add_argument("--frequency-hz", type=float, default=80.0)
    parser.add_argument("--amplitude", type=float, default=0.16)
    parser.add_argument("--sample-rate", type=int, default=44100)
    parser.add_argument("--pre-sec", type=float, default=2.0)
    parser.add_argument("--tone-sec", type=float, default=10.0)
    parser.add_argument("--post-sec", type=float, default=2.0)
    parser.add_argument("--poll-sec", type=float, default=0.25)
    parser.add_argument("--output-dir", default="runs/jbl_phone_mic_baseline")
    args = parser.parse_args()
    run(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
