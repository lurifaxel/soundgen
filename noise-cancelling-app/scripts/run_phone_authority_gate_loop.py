#!/usr/bin/env python3
"""Run a bounded authority gate loop for the current phone/Mac setup."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from run_phone_source_authority import run_health_diagnostic  # noqa: E402


def _parse_csv_floats(value: str) -> list[float]:
    return [float(item.strip()) for item in value.split(",") if item.strip()]


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.exists():
        return rows
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        payload = json.loads(line)
        if isinstance(payload, dict):
            rows.append(payload)
    return rows


def _numeric(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _parse_utc(value: str | None) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _spread(values: list[float | None]) -> float | None:
    filtered = [float(value) for value in values if isinstance(value, (int, float))]
    if len(filtered) < 2:
        return 0.0 if filtered else None
    return float(max(filtered) - min(filtered))


def _max_clipping_fraction(report: dict[str, Any]) -> float | None:
    fractions: list[float] = []
    segments = report.get("segments")
    if isinstance(segments, dict):
        for name in ("source", "anti"):
            segment = segments.get(name)
            if isinstance(segment, dict):
                fraction = _numeric(segment.get("tone_clipping_fraction"))
                if fraction is not None:
                    fractions.append(fraction)
    for round_record in report.get("probe_rounds") or []:
        if not isinstance(round_record, dict):
            continue
        for name in ("source", "anti"):
            segment = round_record.get(name)
            if isinstance(segment, dict):
                fraction = _numeric(segment.get("tone_clipping_fraction"))
                if fraction is not None:
                    fractions.append(fraction)
        for attempt in round_record.get("anti_attempts") or []:
            if not isinstance(attempt, dict):
                continue
            summary = attempt.get("summary")
            if isinstance(summary, dict):
                fraction = _numeric(summary.get("tone_clipping_fraction"))
                if fraction is not None:
                    fractions.append(fraction)
    if not fractions:
        return None
    return float(max(fractions))


def _freshness_summary(report: dict[str, Any], samples: list[dict[str, Any]]) -> dict[str, Any]:
    initial_status = report.get("initial_phone_status")
    initial_seen = isinstance(initial_status, dict) and bool(initial_status.get("updated_utc"))
    updated_values = [
        _parse_utc(str(sample.get("phone_updated_utc") or ""))
        for sample in samples
        if isinstance(sample, dict)
    ]
    updated_values = [value for value in updated_values if value is not None]
    unique_times = sorted({value for value in updated_values})
    span_sec = None
    if len(unique_times) >= 2:
        span_sec = float((unique_times[-1] - unique_times[0]).total_seconds())
    return {
        "initial_phone_status_seen": initial_seen,
        "phone_updated_utc_count": len(updated_values),
        "phone_updated_utc_unique_count": len(unique_times),
        "phone_updated_utc_span_sec": span_sec,
        "telemetry_fresh": bool(initial_seen and len(unique_times) >= 2 and span_sec is not None and span_sec > 0.0),
    }


def summarize_candidate(report: dict[str, Any], samples: list[dict[str, Any]]) -> dict[str, Any]:
    source_over_ambient_db = _numeric(report.get("source_tone_delta_db"))
    if source_over_ambient_db is None:
        source_over_ambient_db = _numeric(report.get("source_delta_db"))
    anti_over_ambient_db = _numeric(report.get("anti_tone_delta_db"))
    if anti_over_ambient_db is None:
        anti_over_ambient_db = _numeric(report.get("anti_delta_db"))
    anti_vs_source_db = (
        float(anti_over_ambient_db - source_over_ambient_db)
        if anti_over_ambient_db is not None and source_over_ambient_db is not None
        else None
    )
    source_repeat_variation_db = _spread([
        _numeric(round_record.get("source_tone_delta_db"))
        for round_record in report.get("probe_rounds") or []
        if isinstance(round_record, dict)
    ])
    anti_repeat_variation_db = _spread([
        _numeric(round_record.get("anti_tone_delta_db"))
        for round_record in report.get("probe_rounds") or []
        if isinstance(round_record, dict)
    ])
    repeat_variation_db = None
    if source_repeat_variation_db is not None or anti_repeat_variation_db is not None:
        repeat_variation_db = float(max(source_repeat_variation_db or 0.0, anti_repeat_variation_db or 0.0))

    freshness = _freshness_summary(report, samples)
    clipping_fraction = _max_clipping_fraction(report)
    source_amp = _numeric((report.get("config") or {}).get("source_amplitude"))
    anti_amp = _numeric(report.get("calibrated_anti_amplitude"))
    frequency_hz = _numeric((report.get("config") or {}).get("frequency_hz"))
    reject_reasons: list[str] = []

    if source_over_ambient_db is None:
        reject_reasons.append("missing source-over-ambient tone delta")
    elif source_over_ambient_db < 8.0:
        reject_reasons.append("source-over-ambient tone delta below 8 dB")
    elif source_over_ambient_db > 15.0:
        reject_reasons.append("source-over-ambient tone delta above 15 dB")

    if anti_vs_source_db is None:
        reject_reasons.append("missing anti-vs-source tone delta")
    elif anti_vs_source_db < -10.0:
        reject_reasons.append("anti-only tone more than 10 dB below source-only")

    if repeat_variation_db is None:
        reject_reasons.append("missing repeat variation")
    elif repeat_variation_db > 3.0:
        reject_reasons.append("repeat variation above 3 dB")

    if not freshness["telemetry_fresh"]:
        reject_reasons.append("telemetry or capture freshness not proven")

    if clipping_fraction is None:
        reject_reasons.append("missing clipping telemetry")
    elif clipping_fraction > 0.0:
        reject_reasons.append("clipping or saturation detected")

    return {
        "frequency_hz": frequency_hz,
        "source_amplitude": source_amp,
        "anti_amplitude": anti_amp,
        "source_over_ambient_db": source_over_ambient_db,
        "anti_vs_source_db": anti_vs_source_db,
        "repeat_variation_db": repeat_variation_db,
        "telemetry_fresh": freshness["telemetry_fresh"],
        "phone_updated_utc_count": freshness["phone_updated_utc_count"],
        "phone_updated_utc_unique_count": freshness["phone_updated_utc_unique_count"],
        "phone_updated_utc_span_sec": freshness["phone_updated_utc_span_sec"],
        "clipping_fraction": clipping_fraction,
        "passes": not reject_reasons,
        "reject_reasons": reject_reasons,
        "report_path": report.get("artifacts", {}).get("report"),
        "samples_path": report.get("artifacts", {}).get("samples"),
    }


def select_recommended_candidate(candidates: list[dict[str, Any]]) -> dict[str, Any] | None:
    passing = [candidate for candidate in candidates if candidate.get("passes")]
    if not passing:
        return None

    def score(candidate: dict[str, Any]) -> tuple[float, float, float, float]:
        source = _numeric(candidate.get("source_over_ambient_db")) or 0.0
        anti_vs_source = _numeric(candidate.get("anti_vs_source_db")) or -999.0
        repeat = _numeric(candidate.get("repeat_variation_db")) or 999.0
        source_margin = min(source - 8.0, 15.0 - source)
        anti_margin = anti_vs_source + 10.0
        stability_margin = 3.0 - repeat
        viability_margin = min(source_margin, anti_margin, stability_margin)
        return (viability_margin, source, anti_vs_source, -repeat)

    return max(passing, key=score)


def run_prep(args: argparse.Namespace, *, run_dir: Path) -> dict[str, Any]:
    prep_script = ROOT / "scripts" / "prepare_phone_testbed.py"
    cmd = [
        sys.executable,
        str(prep_script),
        "--run-dir",
        str(run_dir),
    ]
    if not args.skip_phone_media_volume_calibration and args.phone_media_volume_steps_from_min is not None:
        cmd.extend(
            [
                "--phone-media-volume-steps-from-min",
                str(args.phone_media_volume_steps_from_min),
            ]
        )
    subprocess.run(cmd, check=True, cwd=str(ROOT))
    latest = run_dir / "latest_setup_report.json"
    if latest.exists():
        return json.loads(latest.read_text(encoding="utf-8"))
    return {"report_path": str(run_dir)}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-output-device", required=True)
    parser.add_argument("--anti-output-device", required=True)
    parser.add_argument("--frequencies-hz", default="180,140,200")
    parser.add_argument("--source-amplitudes", default="0.04,0.06")
    parser.add_argument("--anti-amplitude", type=float, default=0.018)
    parser.add_argument("--health-probe-repeats", type=int, default=3)
    parser.add_argument("--health-segment-sec", type=float, default=2.0)
    parser.add_argument("--health-gap-sec", type=float, default=1.0)
    parser.add_argument("--health-round-gap-sec", type=float, default=0.5)
    parser.add_argument("--health-visibility-gate-db", type=float, default=1.0)
    parser.add_argument("--health-rms-visibility-gate-db", type=float, default=5.0)
    parser.add_argument("--health-confidence-gate-db", type=float, default=5.0)
    parser.add_argument("--health-anti-target-db", type=float, default=3.0)
    parser.add_argument("--health-anti-retries", type=int, default=1)
    parser.add_argument("--health-anti-max-amplitude", type=float, default=0.30)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--mic-source", default="default")
    parser.add_argument("--skip-prep", action="store_true")
    parser.add_argument("--phone-media-volume-steps-from-min", type=int, default=None)
    parser.add_argument("--skip-phone-media-volume-calibration", action="store_true", default=False)
    parser.add_argument("--output-dir", default="runs/phone_authority_gate_loop")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    started_at = datetime.now(timezone.utc)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    run_dir = output_dir / started_at.strftime("%Y%m%d-%H%M%S_phone_authority_gate_loop")
    run_dir.mkdir(parents=True, exist_ok=True)

    prep_report = None
    if not args.skip_prep:
        prep_report = run_prep(args, run_dir=output_dir / "prep")

    frequencies = _parse_csv_floats(args.frequencies_hz)
    source_amplitudes = _parse_csv_floats(args.source_amplitudes)
    candidates: list[dict[str, Any]] = []
    selected: dict[str, Any] | None = None

    for source_amplitude in source_amplitudes:
        for frequency_hz in frequencies:
            print(f"authority gate: {frequency_hz:.1f} Hz @ source {source_amplitude:.3f}", flush=True)
            health_args = SimpleNamespace(
                health_diagnostic=True,
                frequencies_hz=str(frequency_hz),
                server_url=args.server_url,
                mic_source=args.mic_source,
                source_output_device=args.source_output_device,
                anti_output_device=args.anti_output_device,
                source_amplitude=source_amplitude,
                anti_amplitude=args.anti_amplitude,
                source_sample_rate=44100,
                anti_sample_rate=48000,
                settle_sec=1.0,
                health_segment_sec=args.health_segment_sec,
                health_gap_sec=args.health_gap_sec,
                poll_sec=0.25,
                health_frequency_hz=frequency_hz,
                health_probe_repeats=args.health_probe_repeats,
                health_round_gap_sec=args.health_round_gap_sec,
                health_visibility_gate_db=args.health_visibility_gate_db,
                health_rms_visibility_gate_db=args.health_rms_visibility_gate_db,
                health_confidence_gate_db=args.health_confidence_gate_db,
                health_anti_target_db=args.health_anti_target_db,
                health_anti_retries=args.health_anti_retries,
                health_anti_max_amplitude=args.health_anti_max_amplitude,
                output_dir=str(output_dir),
            )
            report = run_health_diagnostic(health_args)
            samples_path = Path(report["artifacts"]["samples"])
            samples = _load_jsonl(samples_path)
            candidate = summarize_candidate(report, samples)
            candidates.append(candidate)
            if candidate["passes"]:
                selected = candidate
                break
        if selected is not None:
            break

    recommended = selected or select_recommended_candidate(candidates)
    final_report = {
        "started_utc": started_at.isoformat(),
        "decision": "pass" if recommended is not None else "fail",
        "recommended_frequency_hz": recommended.get("frequency_hz") if recommended else None,
        "recommended_source_amplitude": recommended.get("source_amplitude") if recommended else None,
        "recommended_anti_amplitude": recommended.get("anti_amplitude") if recommended else None,
        "source_over_ambient_db": recommended.get("source_over_ambient_db") if recommended else None,
        "anti_vs_source_db": recommended.get("anti_vs_source_db") if recommended else None,
        "repeat_variation_db": recommended.get("repeat_variation_db") if recommended else None,
        "telemetry_fresh": recommended.get("telemetry_fresh") if recommended else False,
        "clipping_fraction": recommended.get("clipping_fraction") if recommended else None,
        "reject_reasons": [
            {
                "frequency_hz": candidate["frequency_hz"],
                "source_amplitude": candidate["source_amplitude"],
                "reject_reasons": candidate["reject_reasons"],
            }
            for candidate in candidates
            if candidate["reject_reasons"]
        ],
        "candidates": candidates,
        "prep_report": prep_report,
        "artifacts": {
            "report": str(run_dir / "report.json"),
        },
    }
    _write_json(run_dir / "report.json", final_report)
    _write_json(
        output_dir / "latest_report.json",
        {
            "report_path": str(run_dir / "report.json"),
            "updated_utc": datetime.now(timezone.utc).isoformat(),
        },
    )
    print(json.dumps(final_report, indent=2), flush=True)
    return 0 if recommended is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
