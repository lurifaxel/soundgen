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
import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from run_phone_quiet_spot_search import Candidate, SineCallback, ToneState, collect_score, mic_rms_dbfs, parse_float_list
from src.phone_noise_lab import build_mic_meter_command, generate_tone_wave, post_phone_command, wait_for_phone_mic_meter_ready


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


def summarize_health_segment(score: dict[str, Any]) -> dict[str, Any]:
    return {
        "phase": score.get("phase"),
        "candidate": score.get("candidate"),
        "duration_sec": score.get("duration_sec"),
        "sample_count": score.get("sample_count"),
        "rms_mean_dbfs": score.get("rms_mean_dbfs"),
        "rms_min_dbfs": score.get("rms_min_dbfs"),
        "rms_max_dbfs": score.get("rms_max_dbfs"),
        "peak_max_dbfs": score.get("peak_max_dbfs"),
        "tone_mag_mean_dbfs": score.get("tone_mag_mean_dbfs"),
        "tone_mag_min_dbfs": score.get("tone_mag_min_dbfs"),
        "tone_mag_max_dbfs": score.get("tone_mag_max_dbfs"),
        "tone_confidence_mean_db": score.get("tone_confidence_mean_db"),
        "tone_phase_mean_deg": score.get("tone_phase_mean_deg"),
        "tone_stability_mean": score.get("tone_stability_mean"),
        "tone_clipping_fraction": score.get("tone_clipping_fraction"),
    }


def _svg_rect(x: float, y: float, w: float, h: float, *, fill: str, stroke: str = "none") -> str:
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{fill}" stroke="{stroke}" />'


def _svg_text(x: float, y: float, text: str, *, size: int = 12, fill: str = "#20322f", anchor: str = "start") -> str:
    from xml.sax.saxutils import escape

    return (
        f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{fill}" '
        f'text-anchor="{anchor}" font-family="Helvetica, Arial, sans-serif">{escape(text)}</text>'
    )


def _svg_polyline(points: list[tuple[float, float]], *, stroke: str, width: float = 2.0, fill: str = "none") -> str:
    coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    return f'<polyline points="{coords}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round" />'


def _build_health_waveforms(
    *,
    source_sample_rate: int,
    anti_sample_rate: int,
    frequency_hz: float,
    source_amplitude: float,
    anti_amplitude: float,
    ambient_start_sec: float,
    source_sec: float,
    gap_sec: float,
    anti_sec: float,
) -> dict[str, Any]:
    ambient_start_source_samples = max(1, int(round(ambient_start_sec * source_sample_rate)))
    source_source_samples = max(1, int(round(source_sec * source_sample_rate)))
    gap_source_samples = max(1, int(round(gap_sec * source_sample_rate)))
    anti_source_samples = max(1, int(round(anti_sec * source_sample_rate)))

    ambient_start_anti_samples = max(1, int(round(ambient_start_sec * anti_sample_rate)))
    source_anti_samples = max(1, int(round(source_sec * anti_sample_rate)))
    gap_anti_samples = max(1, int(round(gap_sec * anti_sample_rate)))
    anti_anti_samples = max(1, int(round(anti_sec * anti_sample_rate)))

    source_wave = np.concatenate(
        [
            np.zeros(ambient_start_source_samples, dtype=np.float32),
            generate_tone_wave(source_sample_rate, frequency_hz, source_amplitude, source_sec, fade_sec=0.0),
            np.zeros(gap_source_samples, dtype=np.float32),
            np.zeros(anti_source_samples, dtype=np.float32),
        ]
    )
    anti_wave = np.concatenate(
        [
            np.zeros(ambient_start_anti_samples, dtype=np.float32),
            np.zeros(source_anti_samples, dtype=np.float32),
            np.zeros(gap_anti_samples, dtype=np.float32),
            generate_tone_wave(anti_sample_rate, frequency_hz, anti_amplitude, anti_sec, fade_sec=0.0),
        ]
    )
    return {
        "source_wave": source_wave,
        "anti_wave": anti_wave,
        "segments": {
            "source": {
                "ambient_start": (0, ambient_start_source_samples),
                "source": (ambient_start_source_samples, ambient_start_source_samples + source_source_samples),
                "ambient_gap": (ambient_start_source_samples + source_source_samples, ambient_start_source_samples + source_source_samples + gap_source_samples),
                "anti": (ambient_start_source_samples + source_source_samples + gap_source_samples, ambient_start_source_samples + source_source_samples + gap_source_samples + anti_source_samples),
            },
            "anti": {
                "ambient_start": (0, ambient_start_anti_samples),
                "source": (ambient_start_anti_samples, ambient_start_anti_samples + source_anti_samples),
                "ambient_gap": (ambient_start_anti_samples + source_anti_samples, ambient_start_anti_samples + source_anti_samples + gap_anti_samples),
                "anti": (ambient_start_anti_samples + source_anti_samples + gap_anti_samples, ambient_start_anti_samples + source_anti_samples + gap_anti_samples + anti_anti_samples),
            },
        },
    }


def _render_wave_preview(points: np.ndarray, *, x: float, y: float, w: float, h: float, stroke: str, fill: str, label: str, sample_rate: int, segment_sec: float) -> list[str]:
    values = np.asarray(points, dtype=np.float32).reshape(-1)
    if values.size < 2:
        values = np.pad(values, (0, 2 - values.size))
    y_min = float(np.min(values))
    y_max = float(np.max(values))
    if y_max <= y_min:
        y_max = y_min + 1.0

    def map_x(idx: float) -> float:
        return x + 12.0 + (idx / max(1.0, float(values.size - 1))) * (w - 24.0)

    def map_y(value: float) -> float:
        return y + h - 18.0 - (value - y_min) / (y_max - y_min) * (h - 42.0)

    poly_points = [(map_x(float(i)), map_y(float(v))) for i, v in enumerate(values.tolist())]
    return [
        _svg_rect(x, y, w, h, fill=fill, stroke="#d7d0c6"),
        _svg_text(x + 12, y + 20, label, size=15, fill="#17302d"),
        _svg_text(x + 12, y + 38, f"{segment_sec:.1f}s | {values.size} samples @ {sample_rate} Hz", size=11, fill="#57606d"),
        _svg_polyline(poly_points, stroke=stroke, width=2.0),
        _svg_text(x + 12, y + h - 6, f"{y_min:.3f}", size=10, fill="#57606d"),
    ]


def render_health_diagnostic_summary_svg(report: dict[str, Any], run_dir: Path) -> Path | None:
    waveforms = report.get("artifacts", {}).get("waveforms")
    if not isinstance(waveforms, dict):
        return None
    source_path = run_dir / str(Path(waveforms.get("source", "")).name)
    anti_path = run_dir / str(Path(waveforms.get("anti", "")).name)
    if not source_path.exists() or not anti_path.exists():
        return None
    source_sr, source_wave = wavfile.read(source_path)
    anti_sr, anti_wave = wavfile.read(anti_path)
    if int(source_sr) != int(report.get("config", {}).get("source_sample_rate", 44100)):
        return None
    if int(anti_sr) != int(report.get("config", {}).get("anti_sample_rate", 48000)):
        return None
    source = np.asarray(source_wave, dtype=np.float32).reshape(-1)
    anti = np.asarray(anti_wave, dtype=np.float32).reshape(-1)
    source_sr = int(source_sr)
    anti_sr = int(anti_sr)
    segments = report.get("segments", {})
    source_seg = segments.get("source", {})
    anti_seg = segments.get("anti", {})
    ambient_seg = segments.get("ambient_start", {})

    width = 1200.0
    height = 760.0
    header_h = 88.0
    margin = 36.0
    left_x = 36.0
    left_y = header_h + 18.0
    left_w = 330.0
    left_h = height - left_y - margin
    chart_x = left_x + left_w + 18.0
    chart_y = left_y
    chart_w = width - chart_x - margin
    chart_h = height - chart_y - margin

    source_seg_range = report["waveform_segments"]["source"]["source"]
    anti_seg_range = report["waveform_segments"]["anti"]["anti"]
    source_view = source[source_seg_range[0] : min(source_seg_range[0] + 640, source_seg_range[1])]
    anti_view = anti[anti_seg_range[0] : min(anti_seg_range[0] + 640, anti_seg_range[1])]
    if source_view.size < 2:
        source_view = np.pad(source_view, (0, 2 - source_view.size))
    if anti_view.size < 2:
        anti_view = np.pad(anti_view, (0, 2 - anti_view.size))

    svg = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="760" viewBox="0 0 1200 760">',
        '<rect x="0" y="0" width="1200" height="760" fill="#f7f3ea" />',
        _svg_rect(0, 0, 1200, header_h, fill="#17302d"),
        _svg_text(36, 34, "Health Diagnostic Waveforms", size=28, fill="#ffffff"),
        _svg_text(
            36,
            60,
            f"Source delta {float(report.get('source_delta_db') or 0.0):+.2f} dB | Anti delta {float(report.get('anti_delta_db') or 0.0):+.2f} dB | Visibility gate {report.get('visibility_gate_db', 1.0):.2f} dB",
            size=15,
            fill="#d4e6df",
        ),
        _svg_rect(left_x, left_y, left_w, left_h, fill="#fffdf9", stroke="#d7d0c6"),
        _svg_text(left_x + 20, left_y + 28, "Segment summary", size=22, fill="#17302d"),
        _svg_text(left_x + 20, left_y + 56, f"Source visible: {report.get('source_visible')}", size=12),
        _svg_text(left_x + 20, left_y + 78, f"Anti visible: {report.get('anti_visible')}", size=12),
        _svg_text(left_x + 20, left_y + 100, f"Source amp: {report.get('config', {}).get('source_amplitude', '<none>')}", size=12),
        _svg_text(left_x + 20, left_y + 122, f"Anti amp: {report.get('config', {}).get('anti_amplitude', '<none>')}", size=12),
        _svg_text(left_x + 20, left_y + 144, f"Source wave: {Path(waveforms.get('source', '')).name}", size=11),
        _svg_text(left_x + 20, left_y + 166, f"Anti wave: {Path(waveforms.get('anti', '')).name}", size=11),
        _svg_text(left_x + 20, left_y + 188, f"Source sample rate: {source_sr}", size=12),
        _svg_text(left_x + 20, left_y + 210, f"Anti sample rate: {anti_sr}", size=12),
        _svg_text(left_x + 20, left_y + 232, f"Ambient rms: {ambient_seg.get('rms_mean_dbfs')}", size=12),
        _svg_text(left_x + 20, left_y + 254, f"Source rms: {source_seg.get('rms_mean_dbfs')}", size=12),
        _svg_text(left_x + 20, left_y + 276, f"Anti rms: {anti_seg.get('rms_mean_dbfs')}", size=12),
        _svg_text(left_x + 20, left_y + 308, "Wave previews", size=16, fill="#17302d"),
        _svg_text(left_x + 20, left_y + 330, "The source and anti traces are recorded as actual diagnostic output waves.", size=12),
        _svg_text(left_x + 20, left_y + 352, "The preview shows the generated waveform for each output path.", size=12),
    ]

    svg.extend(
        _render_wave_preview(
            source_view,
            x=chart_x,
            y=chart_y,
            w=chart_w,
            h=180.0,
            stroke="#33658a",
            fill="#ffffff",
            label="Source output waveform",
            sample_rate=source_sr,
            segment_sec=float(report["config"].get("segment_sec", 2.0)),
        )
    )
    svg.extend(
        _render_wave_preview(
            anti_view,
            x=chart_x,
            y=chart_y + 200.0,
            w=chart_w,
            h=180.0,
            stroke="#6a994e",
            fill="#ffffff",
            label="Anti output waveform",
            sample_rate=anti_sr,
            segment_sec=float(report["config"].get("segment_sec", 2.0)),
        )
    )

    timeline_y = chart_y + 400.0
    svg.append(_svg_rect(chart_x, timeline_y, chart_w, 180.0, fill="#ffffff", stroke="#d7d0c6"))
    svg.append(_svg_text(chart_x + 12, timeline_y + 20, "Segment timeline", size=15, fill="#17302d"))
    total_samples = int(sum(end - start for start, end in report["waveform_segments"]["source"].values()))
    if total_samples > 0:
        scale = (chart_w - 24.0) / total_samples
        x_cursor = chart_x + 12.0
        colors = {
            "ambient_start": "#c8d5b9",
            "source": "#33658a",
            "ambient_gap": "#e9c46a",
            "anti": "#6a994e",
        }
        for name in ["ambient_start", "source", "ambient_gap", "anti"]:
            start, end = report["waveform_segments"]["source"][name]
            w = max(1.0, float(end - start) * scale)
            svg.append(_svg_rect(x_cursor, timeline_y + 52.0, w, 42.0, fill=colors[name]))
            svg.append(_svg_text(x_cursor + w / 2.0, timeline_y + 78.0, name, size=11, fill="#ffffff", anchor="middle"))
            x_cursor += w
    svg.append(_svg_text(chart_x + 12.0, timeline_y + 130.0, "The timeline shows when each wave was played during the health check.", size=11, fill="#57606d"))

    trace_path = run_dir / "health_diagnostic_summary.svg"
    trace_path.write_text("\n".join(svg + ["</svg>"]), encoding="utf-8")
    return trace_path


def run_health_diagnostic(args: argparse.Namespace) -> dict[str, Any]:
    started_at = datetime.now(timezone.utc)
    run_dir = Path(args.output_dir) / started_at.strftime("%Y%m%d-%H%M%S_phone_health_diagnostic")
    run_dir.mkdir(parents=True, exist_ok=True)

    post_phone_command(args.server_url, build_mic_meter_command(True))
    initial_status = wait_for_phone_mic_meter_ready(args.server_url)
    if initial_status.get("screen") != "phone-noise-source":
        raise RuntimeError(f"phone is not on expected app screen: {initial_status}")
    if mic_rms_dbfs(initial_status) is None:
        raise RuntimeError(f"phone mic meter is not ready: {initial_status}")

    frequency_hz = float(args.health_frequency_hz)
    source_state = ToneState(frequency_hz, 0.0, 0.0)
    anti_state = ToneState(frequency_hz, 0.0, 0.0)
    all_samples: list[dict[str, Any]] = []

    config = {
        "started_utc": started_at.isoformat(),
        "server_url": args.server_url,
        "frequency_hz": frequency_hz,
        "source_output_device": args.source_output_device,
        "anti_output_device": args.anti_output_device,
        "source_amplitude": args.source_amplitude,
        "anti_amplitude": args.anti_amplitude,
        "settle_sec": args.settle_sec,
        "segment_sec": args.health_segment_sec,
        "gap_sec": args.health_gap_sec,
        "poll_sec": args.poll_sec,
        "rms_visibility_gate_db": args.health_visibility_gate_db,
    }
    (run_dir / "config.json").write_text(json.dumps(config, indent=2) + "\n")

    waveform_info = _build_health_waveforms(
        source_sample_rate=args.source_sample_rate,
        anti_sample_rate=args.anti_sample_rate,
        frequency_hz=frequency_hz,
        source_amplitude=args.source_amplitude,
        anti_amplitude=args.anti_amplitude,
        ambient_start_sec=args.health_segment_sec,
        source_sec=args.health_segment_sec,
        gap_sec=args.health_gap_sec,
        anti_sec=args.health_segment_sec,
    )
    source_waveform_path = run_dir / "health_diagnostic_source_waveform.wav"
    anti_waveform_path = run_dir / "health_diagnostic_anti_waveform.wav"
    wavfile.write(source_waveform_path, args.source_sample_rate, waveform_info["source_wave"].astype(np.float32))
    wavfile.write(anti_waveform_path, args.anti_sample_rate, waveform_info["anti_wave"].astype(np.float32))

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
            print(f"health diagnostic {frequency_hz:.1f} Hz: ambient_start", flush=True)
            source_state.set(frequency_hz, 0.0, 0.0)
            anti_state.set(frequency_hz, 0.0, 0.0)
            time.sleep(args.settle_sec)
            ambient_start = collect_score(
                server_url=args.server_url,
                duration_sec=args.health_segment_sec,
                poll_sec=args.poll_sec,
                phase="ambient_start",
                candidate=Candidate(frequency_hz, 0.0, 0.0),
            )
            all_samples.extend(ambient_start.pop("samples"))

            print(f"health diagnostic {frequency_hz:.1f} Hz: source", flush=True)
            source_state.set(frequency_hz, args.source_amplitude, 0.0)
            anti_state.set(frequency_hz, 0.0, 0.0)
            time.sleep(args.settle_sec)
            source_score = collect_score(
                server_url=args.server_url,
                duration_sec=args.health_segment_sec,
                poll_sec=args.poll_sec,
                phase="source",
                candidate=Candidate(frequency_hz, args.source_amplitude, 0.0),
            )
            all_samples.extend(source_score.pop("samples"))
            source_state.set(frequency_hz, 0.0, 0.0)

            print(f"health diagnostic {frequency_hz:.1f} Hz: ambient_gap", flush=True)
            anti_state.set(frequency_hz, 0.0, 0.0)
            time.sleep(args.health_gap_sec)
            ambient_gap = collect_score(
                server_url=args.server_url,
                duration_sec=args.health_segment_sec,
                poll_sec=args.poll_sec,
                phase="ambient_gap",
                candidate=Candidate(frequency_hz, 0.0, 0.0),
            )
            all_samples.extend(ambient_gap.pop("samples"))

            print(f"health diagnostic {frequency_hz:.1f} Hz: anti", flush=True)
            anti_state.set(frequency_hz, args.anti_amplitude, 0.0)
            time.sleep(args.settle_sec)
            anti_score = collect_score(
                server_url=args.server_url,
                duration_sec=args.health_segment_sec,
                poll_sec=args.poll_sec,
                phase="anti",
                candidate=Candidate(frequency_hz, args.anti_amplitude, 0.0),
            )
            all_samples.extend(anti_score.pop("samples"))
            anti_state.set(frequency_hz, 0.0, 0.0)
    finally:
        try:
            post_phone_command(args.server_url, build_mic_meter_command(False))
        except Exception as exc:  # noqa: BLE001 - best-effort cleanup only.
            print(f"failed to disable phone mic meter during cleanup: {exc}", flush=True)

    samples_path = run_dir / "phone_mic_samples.jsonl"
    with samples_path.open("w") as sample_file:
        for sample in all_samples:
            sample_file.write(json.dumps(sample) + "\n")

    source_delta_db = None
    if ambient_start.get("rms_mean_dbfs") is not None and source_score.get("rms_mean_dbfs") is not None:
        source_delta_db = float(source_score["rms_mean_dbfs"]) - float(ambient_start["rms_mean_dbfs"])
    anti_delta_db = None
    if ambient_start.get("rms_mean_dbfs") is not None and anti_score.get("rms_mean_dbfs") is not None:
        anti_delta_db = float(anti_score["rms_mean_dbfs"]) - float(ambient_start["rms_mean_dbfs"])

    source_visible = source_delta_db is not None and source_delta_db >= args.health_visibility_gate_db
    anti_visible = anti_delta_db is not None and anti_delta_db >= args.health_visibility_gate_db
    report = {
        "mode": "health_diagnostic",
        "run_dir": str(run_dir),
        "config": config,
        "initial_phone_status": initial_status,
        "segments": {
            "ambient_start": summarize_health_segment(ambient_start),
            "source": summarize_health_segment(source_score),
            "ambient_gap": summarize_health_segment(ambient_gap),
            "anti": summarize_health_segment(anti_score),
        },
        "source_delta_db": source_delta_db,
        "anti_delta_db": anti_delta_db,
        "visibility_gate_db": args.health_visibility_gate_db,
        "source_visible": source_visible,
        "anti_visible": anti_visible,
        "all_have_authority": bool(source_visible and anti_visible),
        "waveform_segments": waveform_info["segments"],
        "artifacts": {
            "config": str(run_dir / "config.json"),
            "samples": str(samples_path),
            "waveforms": {
                "source": str(source_waveform_path),
                "anti": str(anti_waveform_path),
            },
            "report": str(run_dir / "report.json"),
        },
    }
    svg_path = render_health_diagnostic_summary_svg(report, run_dir)
    if svg_path is not None:
        report["artifacts"]["summary_svg"] = str(svg_path)
    (run_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2), flush=True)
    return report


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
    parser.add_argument("--health-diagnostic", action="store_true")
    parser.add_argument("--frequencies-hz", default="80,140,200")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--source-output-device", type=int, required=True)
    parser.add_argument("--anti-output-device", type=int, required=True)
    parser.add_argument("--source-amplitude", type=float, default=0.16)
    parser.add_argument("--anti-amplitude", type=float, default=0.024)
    parser.add_argument("--anti-amplitudes", default="0.03,0.06,0.09,0.12,0.18")
    parser.add_argument("--source-sample-rate", type=int, default=44100)
    parser.add_argument("--anti-sample-rate", type=int, default=48000)
    parser.add_argument("--settle-sec", type=float, default=1.0)
    parser.add_argument("--score-sec", type=float, default=2.0)
    parser.add_argument("--poll-sec", type=float, default=0.25)
    parser.add_argument("--health-frequency-hz", type=float, default=140.0)
    parser.add_argument("--health-segment-sec", type=float, default=2.0)
    parser.add_argument("--health-gap-sec", type=float, default=2.0)
    parser.add_argument("--health-visibility-gate-db", type=float, default=1.0)
    parser.add_argument("--allowed-anti-deficit-db", type=float, default=6.0)
    parser.add_argument("--output-dir", default="runs/phone_source_authority")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.health_diagnostic:
        run_health_diagnostic(args)
    else:
        run(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
