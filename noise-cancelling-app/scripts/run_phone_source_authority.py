#!/usr/bin/env python3
"""Measure whether the anti-noise speaker has enough level at the phone mic."""

from __future__ import annotations

import argparse
import json
import time
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import sounddevice as sd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from run_phone_quiet_spot_search import Candidate, SineCallback, ToneState, collect_score, mic_rms_dbfs, parse_float_list
from src.phone_noise_lab import build_mic_meter_command, post_phone_command, wait_for_phone_mic_meter_ready


def summarize_frequency(
    *,
    frequency_hz: float,
    ambient_score: dict[str, Any],
    source_score: dict[str, Any],
    anti_scores: list[dict[str, Any]],
    allowed_anti_deficit_db: float,
) -> dict[str, Any]:
    source_rms = source_score.get("rms_mean_dbfs")
    ambient_rms = ambient_score.get("rms_mean_dbfs")
    source_tone_mag = source_score.get("tone_mag_mean_dbfs")
    source_tone_phase = source_score.get("tone_phase_mean_deg")
    source_tone_confidence = source_score.get("tone_confidence_mean_db")
    source_tone_stability = source_score.get("tone_stability_mean")
    best_anti = max(
        anti_scores,
        key=lambda score: float(score.get("rms_mean_dbfs") if isinstance(score.get("rms_mean_dbfs"), (int, float)) else -999.0),
        default=None,
    )
    best_anti_rms = best_anti.get("rms_mean_dbfs") if best_anti else None
    source_vs_ambient_db = (
        float(source_rms) - float(ambient_rms)
        if isinstance(source_rms, (int, float)) and isinstance(ambient_rms, (int, float))
        else None
    )
    anti_vs_source_db = (
        float(best_anti_rms) - float(source_rms)
        if isinstance(best_anti_rms, (int, float)) and isinstance(source_rms, (int, float))
        else None
    )
    has_authority = anti_vs_source_db is not None and anti_vs_source_db >= -allowed_anti_deficit_db
    return {
        "frequency_hz": frequency_hz,
        "source_rms_dbfs": source_rms,
        "ambient_rms_dbfs": ambient_rms,
        "source_tone_mag_dbfs": source_tone_mag,
        "source_tone_phase_deg": source_tone_phase,
        "source_tone_confidence_db": source_tone_confidence,
        "source_tone_stability_mean": source_tone_stability,
        "source_vs_ambient_db": source_vs_ambient_db,
        "best_anti_rms_dbfs": best_anti_rms,
        "best_anti_amplitude": best_anti.get("candidate", {}).get("amplitude") if best_anti else None,
        "best_anti_tone_mag_dbfs": best_anti.get("tone_mag_mean_dbfs") if best_anti else None,
        "best_anti_tone_phase_deg": best_anti.get("tone_phase_mean_deg") if best_anti else None,
        "best_anti_tone_confidence_db": best_anti.get("tone_confidence_mean_db") if best_anti else None,
        "best_anti_tone_stability_mean": best_anti.get("tone_stability_mean") if best_anti else None,
        "anti_vs_source_db": anti_vs_source_db,
        "allowed_anti_deficit_db": allowed_anti_deficit_db,
        "has_authority": has_authority,
        "anti_scores": anti_scores,
    }


def summarize_authority(frequency_summaries: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "frequency_count": len(frequency_summaries),
        "authority_count": sum(1 for summary in frequency_summaries if summary.get("has_authority")),
        "all_have_authority": bool(frequency_summaries) and all(bool(summary.get("has_authority")) for summary in frequency_summaries),
        "frequencies": frequency_summaries,
    }


def run(args: argparse.Namespace) -> dict[str, Any]:
    started_at = datetime.now(timezone.utc)
    run_dir = Path(args.output_dir) / started_at.strftime("%Y%m%d-%H%M%S_phone_source_authority")
    run_dir.mkdir(parents=True, exist_ok=True)

    post_phone_command(args.server_url, build_mic_meter_command(True))
    initial_status = wait_for_phone_mic_meter_ready(args.server_url)
    if initial_status.get("screen") != "phone-noise-source":
        raise RuntimeError(f"phone is not on expected app screen: {initial_status}")
    if mic_rms_dbfs(initial_status) is None:
        raise RuntimeError(f"phone mic meter is not ready: {initial_status}")

    frequencies = parse_float_list(args.frequencies_hz)
    anti_amplitudes = parse_float_list(args.anti_amplitudes)
    source_state = ToneState(80.0, 0.0, 0.0)
    anti_state = ToneState(80.0, 0.0, 0.0)
    all_samples: list[dict[str, Any]] = []
    frequency_summaries: list[dict[str, Any]] = []

    config = {
        "started_utc": started_at.isoformat(),
        "server_url": args.server_url,
        "frequencies_hz": frequencies,
        "source_output_device": args.source_output_device,
        "anti_output_device": args.anti_output_device,
        "source_amplitude": args.source_amplitude,
        "anti_amplitudes": anti_amplitudes,
        "source_sample_rate": args.source_sample_rate,
        "anti_sample_rate": args.anti_sample_rate,
        "settle_sec": args.settle_sec,
        "score_sec": args.score_sec,
        "poll_sec": args.poll_sec,
        "allowed_anti_deficit_db": args.allowed_anti_deficit_db,
    }
    (run_dir / "config.json").write_text(json.dumps(config, indent=2) + "\n")

    source_stream = sd.OutputStream(
        device=args.source_output_device,
        channels=2,
        samplerate=args.source_sample_rate,
        dtype="float32",
        callback=SineCallback(source_state, args.source_sample_rate),
    )
    anti_stream = sd.OutputStream(
        device=args.anti_output_device,
        channels=2,
        samplerate=args.anti_sample_rate,
        dtype="float32",
        callback=SineCallback(anti_state, args.anti_sample_rate),
    )

    try:
        with source_stream, anti_stream:
            for frequency_hz in frequencies:
                print(f"frequency {frequency_hz:.1f} Hz: ambient", flush=True)
                source_state.set(frequency_hz, 0.0, 0.0)
                anti_state.set(frequency_hz, 0.0, 0.0)
                time.sleep(args.settle_sec)
                ambient_score = collect_score(
                    server_url=args.server_url,
                    duration_sec=args.score_sec,
                    poll_sec=args.poll_sec,
                    phase="ambient",
                    candidate=Candidate(frequency_hz, 0.0, 0.0),
                )
                all_samples.extend(ambient_score.pop("samples"))

                print(f"frequency {frequency_hz:.1f} Hz: JBL source", flush=True)
                source_state.set(frequency_hz, args.source_amplitude, 0.0)
                anti_state.set(frequency_hz, 0.0, 0.0)
                time.sleep(args.settle_sec)
                source_score = collect_score(
                    server_url=args.server_url,
                    duration_sec=args.score_sec,
                    poll_sec=args.poll_sec,
                    phase="source_only",
                    candidate=Candidate(frequency_hz, args.source_amplitude, 0.0),
                )
                all_samples.extend(source_score.pop("samples"))
                source_state.set(frequency_hz, 0.0, 0.0)

                anti_scores: list[dict[str, Any]] = []
                for amplitude in anti_amplitudes:
                    print(f"frequency {frequency_hz:.1f} Hz: Mac anti amplitude {amplitude:.3f}", flush=True)
                    anti_state.set(frequency_hz, amplitude, 0.0)
                    time.sleep(args.settle_sec)
                    anti_score = collect_score(
                        server_url=args.server_url,
                        duration_sec=args.score_sec,
                        poll_sec=args.poll_sec,
                        phase="anti_only",
                        candidate=Candidate(frequency_hz, amplitude, 0.0),
                    )
                    all_samples.extend(anti_score.pop("samples"))
                    anti_scores.append(anti_score)
                anti_state.set(frequency_hz, 0.0, 0.0)

                summary = summarize_frequency(
                    frequency_hz=frequency_hz,
                    ambient_score=ambient_score,
                    source_score=source_score,
                    anti_scores=anti_scores,
                    allowed_anti_deficit_db=args.allowed_anti_deficit_db,
                )
                frequency_summaries.append(summary)
                print(
                    f"  source={summary['source_rms_dbfs']} dBFS "
                    f"best_anti={summary['best_anti_rms_dbfs']} dBFS "
                    f"anti_vs_source={summary['anti_vs_source_db']} dB",
                    flush=True,
                )
    finally:
        try:
            post_phone_command(args.server_url, build_mic_meter_command(False))
        except Exception as exc:  # noqa: BLE001 - best-effort cleanup only.
            print(f"failed to disable phone mic meter during cleanup: {exc}", flush=True)

    samples_path = run_dir / "phone_mic_samples.jsonl"
    with samples_path.open("w") as sample_file:
        for sample in all_samples:
            sample_file.write(json.dumps(sample) + "\n")

    report = summarize_authority(frequency_summaries)
    report.update(
        {
            "run_dir": str(run_dir),
            "config": config,
            "initial_phone_status": initial_status,
            "artifacts": {
                "config": str(run_dir / "config.json"),
                "samples": str(samples_path),
                "report": str(run_dir / "report.json"),
            },
        }
    )
    (run_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2), flush=True)
    return report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frequencies-hz", default="80,140,200")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--source-output-device", type=int, required=True)
    parser.add_argument("--anti-output-device", type=int, required=True)
    parser.add_argument("--source-amplitude", type=float, default=0.16)
    parser.add_argument("--anti-amplitudes", default="0.03,0.06,0.09,0.12,0.18")
    parser.add_argument("--source-sample-rate", type=int, default=44100)
    parser.add_argument("--anti-sample-rate", type=int, default=48000)
    parser.add_argument("--settle-sec", type=float, default=1.0)
    parser.add_argument("--score-sec", type=float, default=2.0)
    parser.add_argument("--poll-sec", type=float, default=0.25)
    parser.add_argument("--allowed-anti-deficit-db", type=float, default=6.0)
    parser.add_argument("--output-dir", default="runs/phone_source_authority")
    return parser.parse_args()


def main() -> int:
    run(parse_args())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
