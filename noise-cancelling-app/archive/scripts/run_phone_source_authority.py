#!/usr/bin/env python3
"""Measure whether the anti-noise speaker has enough level at the phone mic."""

from __future__ import annotations

import argparse
import json
import math
import statistics
import time
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from types import SimpleNamespace

import sounddevice as sd
import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from run_phone_quiet_spot_search import (
    Candidate,
    SineCallback,
    ToneState,
    build_authority_seed_candidate_from_report,
    collect_score,
    mic_rms_dbfs,
    parse_float_list,
)
from src.phone_noise_lab import (
    build_mic_meter_command,
    generate_tone_wave,
    post_phone_command,
    resolve_sounddevice_output_device_spec,
    wait_for_phone_mic_meter_ready,
)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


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


def _median_or_none(values: list[float | int | None]) -> float | None:
    filtered = [float(value) for value in values if isinstance(value, (int, float))]
    if not filtered:
        return None
    return float(statistics.median(filtered))


def _median_segment_summary(summaries: list[dict[str, Any]]) -> dict[str, Any]:
    if not summaries:
        return {}
    numeric_fields = [
        "duration_sec",
        "sample_count",
        "rms_mean_dbfs",
        "rms_min_dbfs",
        "rms_max_dbfs",
        "peak_max_dbfs",
        "tone_mag_mean_dbfs",
        "tone_mag_min_dbfs",
        "tone_mag_max_dbfs",
        "tone_confidence_mean_db",
        "tone_phase_mean_deg",
        "tone_stability_mean",
        "tone_clipping_fraction",
    ]
    summary = {
        "phase": summaries[0].get("phase"),
        "candidate": summaries[0].get("candidate"),
    }
    for field in numeric_fields:
        summary[field] = _median_or_none([summary_item.get(field) for summary_item in summaries])
    return summary


def _adjust_measured_amplitude(
    *,
    amplitude: float,
    measured_delta_db: float | None,
    target_delta_db: float,
    max_amplitude: float,
    min_scale: float = 1.25,
) -> float:
    next_amplitude = float(amplitude)
    if not isinstance(measured_delta_db, (int, float)) or float(measured_delta_db) < float(target_delta_db):
        if isinstance(measured_delta_db, (int, float)):
            scale = max(min_scale, 10.0 ** ((float(target_delta_db) - float(measured_delta_db)) / 20.0))
        else:
            scale = min_scale
        next_amplitude = min(float(max_amplitude), float(amplitude) * float(scale))
    return next_amplitude


def _round_visible(
    *,
    rms_delta_db: float | None,
    tone_delta_db: float | None,
    tone_confidence_db: float | None,
    rms_gate_db: float,
    tone_gate_db: float,
    confidence_gate_db: float,
) -> bool:
    if not isinstance(tone_confidence_db, (int, float)) or float(tone_confidence_db) < confidence_gate_db:
        return False
    if isinstance(rms_delta_db, (int, float)) and float(rms_delta_db) >= rms_gate_db:
        return True
    if isinstance(tone_delta_db, (int, float)) and float(tone_delta_db) >= tone_gate_db:
        return True
    return False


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
    repeats: int,
    round_gap_sec: float,
) -> dict[str, Any]:
    ambient_start_source_samples = max(1, int(round(ambient_start_sec * source_sample_rate)))
    source_source_samples = max(1, int(round(source_sec * source_sample_rate)))
    gap_source_samples = max(1, int(round(gap_sec * source_sample_rate)))
    anti_source_samples = max(1, int(round(anti_sec * source_sample_rate)))

    ambient_start_anti_samples = max(1, int(round(ambient_start_sec * anti_sample_rate)))
    source_anti_samples = max(1, int(round(source_sec * anti_sample_rate)))
    gap_anti_samples = max(1, int(round(gap_sec * anti_sample_rate)))
    anti_anti_samples = max(1, int(round(anti_sec * anti_sample_rate)))

    source_chunks: list[np.ndarray] = [np.zeros(ambient_start_source_samples, dtype=np.float32)]
    anti_chunks: list[np.ndarray] = [np.zeros(ambient_start_anti_samples, dtype=np.float32)]
    source_ranges: list[dict[str, tuple[int, int]]] = []
    anti_ranges: list[dict[str, tuple[int, int]]] = []
    source_cursor = ambient_start_source_samples
    anti_cursor = ambient_start_anti_samples
    for round_index in range(max(1, repeats)):
        source_wave = generate_tone_wave(source_sample_rate, frequency_hz, source_amplitude, source_sec, fade_sec=0.0)
        anti_wave = generate_tone_wave(anti_sample_rate, frequency_hz, anti_amplitude, anti_sec, fade_sec=0.0)
        source_chunks.append(source_wave)
        source_ranges.append(
            {
                "ambient_start": (source_cursor, source_cursor + ambient_start_source_samples),
                "source": (source_cursor, source_cursor + source_source_samples),
                "ambient_gap": (source_cursor + source_source_samples, source_cursor + source_source_samples + gap_source_samples),
                "anti": (
                    source_cursor + source_source_samples + gap_source_samples,
                    source_cursor + source_source_samples + gap_source_samples + anti_source_samples,
                ),
            }
        )
        source_cursor += source_source_samples
        source_chunks.append(np.zeros(gap_source_samples, dtype=np.float32))
        source_cursor += gap_source_samples
        source_chunks.append(np.zeros(anti_source_samples, dtype=np.float32))
        source_cursor += anti_source_samples
        if round_index < repeats - 1:
            source_chunks.append(np.zeros(max(1, int(round(round_gap_sec * source_sample_rate))), dtype=np.float32))
            source_cursor += max(1, int(round(round_gap_sec * source_sample_rate)))

        anti_chunks.append(np.zeros(source_anti_samples, dtype=np.float32))
        anti_ranges.append(
            {
                "ambient_start": (anti_cursor, anti_cursor + ambient_start_anti_samples),
                "source": (anti_cursor, anti_cursor + source_anti_samples),
                "ambient_gap": (anti_cursor + source_anti_samples, anti_cursor + source_anti_samples + gap_anti_samples),
                "anti": (
                    anti_cursor + source_anti_samples + gap_anti_samples,
                    anti_cursor + source_anti_samples + gap_anti_samples + anti_anti_samples,
                ),
            }
        )
        anti_cursor += source_anti_samples
        anti_chunks.append(np.zeros(gap_anti_samples, dtype=np.float32))
        anti_cursor += gap_anti_samples
        anti_chunks.append(anti_wave)
        anti_cursor += anti_anti_samples
        if round_index < repeats - 1:
            anti_chunks.append(np.zeros(max(1, int(round(round_gap_sec * anti_sample_rate))), dtype=np.float32))
            anti_cursor += max(1, int(round(round_gap_sec * anti_sample_rate)))

    source_waveform = np.concatenate(source_chunks) if source_chunks else np.zeros(1, dtype=np.float32)
    anti_waveform = np.concatenate(anti_chunks) if anti_chunks else np.zeros(1, dtype=np.float32)
    return {
        "source_wave": source_waveform,
        "anti_wave": anti_waveform,
        "segments": {
            "source": {
                "ambient_start": (0, ambient_start_source_samples),
                "source": (ambient_start_source_samples, ambient_start_source_samples + source_source_samples),
                "ambient_gap": (ambient_start_source_samples + source_source_samples, ambient_start_source_samples + source_source_samples + gap_source_samples),
                "anti": (ambient_start_source_samples + source_source_samples + gap_source_samples, ambient_start_source_samples + source_source_samples + gap_source_samples + anti_source_samples),
                "rounds": source_ranges,
            },
            "anti": {
                "ambient_start": (0, ambient_start_anti_samples),
                "source": (ambient_start_anti_samples, ambient_start_anti_samples + source_anti_samples),
                "ambient_gap": (ambient_start_anti_samples + source_anti_samples, ambient_start_anti_samples + source_anti_samples + gap_anti_samples),
                "anti": (ambient_start_anti_samples + source_anti_samples + gap_anti_samples, ambient_start_anti_samples + source_anti_samples + gap_anti_samples + anti_anti_samples),
                "rounds": anti_ranges,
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


def _windowed_rms_dbfs_trace(points: np.ndarray, *, sample_rate: int, window_sec: float = 0.02, hop_sec: float = 0.02) -> list[tuple[float, float]]:
    values = np.asarray(points, dtype=np.float32).reshape(-1)
    if values.size == 0:
        return [(0.0, -120.0)]
    window = max(1, int(round(window_sec * sample_rate)))
    hop = max(1, int(round(hop_sec * sample_rate)))
    trace: list[tuple[float, float]] = []
    for start in range(0, values.size, hop):
        end = min(values.size, start + window)
        if end <= start:
            break
        window_values = values[start:end]
        rms = float(np.sqrt(np.mean(np.square(window_values), dtype=np.float64))) if window_values.size else 0.0
        rms_dbfs = 20.0 * math.log10(max(rms, 1e-6))
        center_time = (start + end) * 0.5 / float(sample_rate)
        trace.append((center_time, rms_dbfs))
    if not trace:
        trace.append((0.0, -120.0))
    return trace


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
    source_trace = _windowed_rms_dbfs_trace(source, sample_rate=source_sr)
    anti_trace = _windowed_rms_dbfs_trace(anti, sample_rate=anti_sr)
    total_sec = float(report["config"].get("segment_sec", 2.0)) * 3.0 + float(report["config"].get("gap_sec", 2.0))
    if total_sec <= 0.0:
        total_sec = max(source[-1] if source.size else 1.0, anti[-1] if anti.size else 1.0)
    y_min = -120.0
    y_max = 0.0

    def map_trace_x(time_sec: float) -> float:
        return chart_x + 12.0 + (time_sec / max(total_sec, 1e-6)) * (chart_w - 24.0)

    def map_trace_y(dbfs: float) -> float:
        return chart_y + 20.0 + (1.0 - (dbfs - y_min) / (y_max - y_min)) * (chart_h - 90.0)

    source_trace_points = [(map_trace_x(t), map_trace_y(v)) for t, v in source_trace]
    anti_trace_points = [(map_trace_x(t), map_trace_y(v)) for t, v in anti_trace]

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
        _svg_text(left_x + 20, left_y + 308, "Wave magnitude timeline", size=16, fill="#17302d"),
        _svg_text(left_x + 20, left_y + 330, "The chart shows the entire health check using the actual output waveforms.", size=12),
        _svg_text(left_x + 20, left_y + 352, "Both traces share the same dBFS axis so their magnitudes are directly comparable.", size=12),
    ]

    svg.append(_svg_rect(chart_x, chart_y, chart_w, chart_h, fill="#ffffff", stroke="#d7d0c6"))
    svg.append(_svg_text(chart_x + 12, chart_y + 20, "Source and anti output magnitude over the entire health check", size=18, fill="#17302d"))
    svg.append(_svg_text(chart_x + 12, chart_y + 38, "Y-axis is dBFS from silence to full scale; x-axis is elapsed time across ambient, source, gap, and anti segments.", size=11, fill="#57606d"))
    for tick in [-120, -90, -60, -30, 0]:
        y = map_trace_y(float(tick))
        svg.append(f'<line x1="{chart_x + 12:.2f}" y1="{y:.2f}" x2="{chart_x + chart_w - 12:.2f}" y2="{y:.2f}" stroke="#efe7da" />')
        svg.append(_svg_text(chart_x + 4, y + 4, f"{tick}", size=10, anchor="end"))
    for frac, label in [(0.0, "ambient"), (0.25, "source"), (0.5, "gap"), (0.75, "anti"), (1.0, "end")]:
        x = chart_x + 12.0 + frac * (chart_w - 24.0)
        svg.append(f'<line x1="{x:.2f}" y1="{chart_y + 56:.2f}" x2="{x:.2f}" y2="{chart_y + chart_h - 24:.2f}" stroke="#efe7da" />')
        svg.append(_svg_text(x, chart_y + chart_h - 8, label, size=10, anchor="middle"))

    segment_durations = [
        ("ambient", float(report["config"].get("segment_sec", 2.0))),
        ("source", float(report["config"].get("segment_sec", 2.0))),
        ("gap", float(report["config"].get("gap_sec", 2.0))),
        ("anti", float(report["config"].get("segment_sec", 2.0))),
    ]
    segment_colors = {
        "ambient": "#c8d5b9",
        "source": "#33658a",
        "gap": "#e9c46a",
        "anti": "#6a994e",
    }
    x_cursor = chart_x + 12.0
    for name, duration_sec in segment_durations:
        w = max(1.0, (duration_sec / max(total_sec, 1e-6)) * (chart_w - 24.0))
        svg.append(_svg_rect(x_cursor, chart_y + 58.0, w, 18.0, fill=segment_colors[name]))
        svg.append(_svg_text(x_cursor + w / 2.0, chart_y + 71.0, name, size=9, fill="#ffffff", anchor="middle"))
        x_cursor += w

    svg.append(_svg_polyline(source_trace_points, stroke="#33658a", width=2.2))
    svg.append(_svg_polyline(anti_trace_points, stroke="#6a994e", width=2.2))
    svg.append(_svg_text(chart_x + chart_w - 180.0, chart_y + 22.0, "source trace", size=11, fill="#33658a"))
    svg.append(_svg_text(chart_x + chart_w - 180.0, chart_y + 40.0, "anti trace", size=11, fill="#6a994e"))
    svg.append(_svg_text(chart_x + 12.0, chart_y + chart_h - 18.0, "The source trace should rise during the source segment; the anti trace should rise during the anti segment.", size=11, fill="#57606d"))

    trace_path = run_dir / "health_diagnostic_summary.svg"
    trace_path.write_text("\n".join(svg + ["</svg>"]), encoding="utf-8")
    return trace_path


def write_latest_report_pointer(run_root: Path, report_path: Path) -> None:
    pointer_path = run_root / "latest_report.json"
    pointer_path.write_text(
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


def build_latest_seed_payload(report_path: Path, report: dict[str, Any]) -> dict[str, Any] | None:
    config = report.get("config") if isinstance(report.get("config"), dict) else {}
    candidate, calibration = build_authority_seed_candidate_from_report(
        SimpleNamespace(
            source_frequency_hz=180.0,
            source_amplitude=float(config.get("source_amplitude") or 0.04),
            min_search_amplitude=0.0,
            max_search_amplitude=0.30,
        ),
        report,
        authority_report_path=str(report_path),
        seed_source="authority_report",
    )
    if candidate is None or calibration is None:
        return None
    return {
        "report_path": str(report_path),
        "seed_candidate": calibration["seed_candidate"],
        "seed_source": calibration.get("seed_source"),
        "source_output_device_spec": config.get("source_output_device_spec"),
        "source_output_device_name": config.get("source_output_device_name"),
        "authority_frequency_hz": calibration.get("authority_frequency_hz"),
        "updated_utc": datetime.now(timezone.utc).isoformat(),
    }


def write_latest_seed_pointer(run_root: Path, payload: dict[str, Any]) -> None:
    _write_json(run_root / "latest_seed.json", payload)


def run_health_diagnostic(args: argparse.Namespace) -> dict[str, Any]:
    started_at = datetime.now(timezone.utc)
    run_dir = Path(args.output_dir) / started_at.strftime("%Y%m%d-%H%M%S_phone_health_diagnostic")
    run_dir.mkdir(parents=True, exist_ok=True)

    source_device_index, source_device_name = resolve_sounddevice_output_device_spec(
        args.source_output_device,
        role="source",
    )
    anti_device_index, anti_device_name = resolve_sounddevice_output_device_spec(
        args.anti_output_device,
        role="anti",
    )
    if source_device_index == anti_device_index:
        raise RuntimeError(
            "source and anti output devices resolve to the same physical output; "
            f"source={args.source_output_device!r}->{source_device_index}:{source_device_name}, "
            f"anti={args.anti_output_device!r}->{anti_device_index}:{anti_device_name}"
        )

    post_phone_command(
        args.server_url,
        build_mic_meter_command(
            True,
            mic_config={"audio_source": args.mic_source},
            target_tone_frequency_hz=float(args.health_frequency_hz),
        ),
    )
    initial_status = wait_for_phone_mic_meter_ready(args.server_url, require_fresh=True)
    if initial_status.get("screen") != "phone-noise-source":
        raise RuntimeError(f"phone is not on expected app screen: {initial_status}")
    if mic_rms_dbfs(initial_status) is None:
        raise RuntimeError(f"phone mic meter is not ready: {initial_status}")

    frequency_hz = float(args.health_frequency_hz)
    source_state = ToneState(frequency_hz, 0.0, 0.0)
    anti_state = ToneState(frequency_hz, 0.0, 0.0)
    all_samples: list[dict[str, Any]] = []
    probe_rounds: list[dict[str, Any]] = []
    probe_repeats = max(1, int(args.health_probe_repeats))
    probe_round_gap_sec = max(0.0, float(args.health_round_gap_sec))
    anti_target_delta_db = float(getattr(args, "health_anti_target_db", 3.0))
    anti_retry_count = max(0, int(getattr(args, "health_anti_retries", 1)))
    anti_max_amplitude = float(getattr(args, "health_anti_max_amplitude", max(0.06, float(args.anti_amplitude))))
    calibrated_anti_amplitudes: list[float] = []

    config = {
        "started_utc": started_at.isoformat(),
        "server_url": args.server_url,
        "frequency_hz": frequency_hz,
        "source_output_device": source_device_index,
        "source_output_device_spec": str(args.source_output_device),
        "source_output_device_name": source_device_name,
        "anti_output_device": anti_device_index,
        "anti_output_device_spec": str(args.anti_output_device),
        "anti_output_device_name": anti_device_name,
        "same_output_device": source_device_index == anti_device_index,
        "source_amplitude": args.source_amplitude,
        "anti_amplitude": args.anti_amplitude,
        "settle_sec": args.settle_sec,
        "segment_sec": args.health_segment_sec,
        "gap_sec": args.health_gap_sec,
        "poll_sec": args.poll_sec,
        "tone_visibility_gate_db": args.health_visibility_gate_db,
        "rms_visibility_gate_db": args.health_rms_visibility_gate_db,
        "confidence_visibility_gate_db": args.health_confidence_gate_db,
        "health_probe_repeats": probe_repeats,
        "health_round_gap_sec": probe_round_gap_sec,
        "health_anti_target_db": anti_target_delta_db,
        "health_anti_retries": anti_retry_count,
        "health_anti_max_amplitude": anti_max_amplitude,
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
        repeats=probe_repeats,
        round_gap_sec=probe_round_gap_sec,
    )
    source_waveform_path = run_dir / "health_diagnostic_source_waveform.wav"
    anti_waveform_path = run_dir / "health_diagnostic_anti_waveform.wav"
    wavfile.write(source_waveform_path, args.source_sample_rate, waveform_info["source_wave"].astype(np.float32))
    wavfile.write(anti_waveform_path, args.anti_sample_rate, waveform_info["anti_wave"].astype(np.float32))

    source_stream = sd.OutputStream(
        device=source_device_index,
        channels=2,
        samplerate=args.source_sample_rate,
        dtype="float32",
        callback=SineCallback(source_state, args.source_sample_rate),
    )
    anti_stream = sd.OutputStream(
        device=anti_device_index,
        channels=2,
        samplerate=args.anti_sample_rate,
        dtype="float32",
        callback=SineCallback(anti_state, args.anti_sample_rate),
    )

    try:
        with source_stream, anti_stream:
            for probe_index in range(probe_repeats):
                round_label = f"{probe_index + 1}/{probe_repeats}"
                print(f"health diagnostic {frequency_hz:.1f} Hz round {round_label}: ambient_start", flush=True)
                source_state.set(frequency_hz, 0.0, 0.0)
                anti_state.set(frequency_hz, 0.0, 0.0)
                time.sleep(args.settle_sec)
                ambient_start = collect_score(
                    server_url=args.server_url,
                    duration_sec=args.health_segment_sec,
                    poll_sec=args.poll_sec,
                    phase=f"ambient_start_{probe_index + 1}",
                    candidate=Candidate(frequency_hz, 0.0, 0.0),
                )
                all_samples.extend(ambient_start.pop("samples"))

                print(f"health diagnostic {frequency_hz:.1f} Hz round {round_label}: source", flush=True)
                source_state.set(frequency_hz, args.source_amplitude, 0.0)
                anti_state.set(frequency_hz, 0.0, 0.0)
                time.sleep(args.settle_sec)
                source_score = collect_score(
                    server_url=args.server_url,
                    duration_sec=args.health_segment_sec,
                    poll_sec=args.poll_sec,
                    phase=f"source_{probe_index + 1}",
                    candidate=Candidate(frequency_hz, args.source_amplitude, 0.0),
                )
                all_samples.extend(source_score.pop("samples"))
                source_state.set(frequency_hz, 0.0, 0.0)

                print(f"health diagnostic {frequency_hz:.1f} Hz round {round_label}: ambient_gap", flush=True)
                anti_state.set(frequency_hz, 0.0, 0.0)
                time.sleep(args.health_gap_sec)
                ambient_gap = collect_score(
                    server_url=args.server_url,
                    duration_sec=args.health_segment_sec,
                    poll_sec=args.poll_sec,
                    phase=f"ambient_gap_{probe_index + 1}",
                    candidate=Candidate(frequency_hz, 0.0, 0.0),
                )
                all_samples.extend(ambient_gap.pop("samples"))

                print(f"health diagnostic {frequency_hz:.1f} Hz round {round_label}: anti", flush=True)
                anti_attempts: list[dict[str, Any]] = []
                calibrated_anti_amplitude = float(args.anti_amplitude)
                anti_score: dict[str, Any] | None = None
                anti_rms_delta_db: float | None = None
                anti_tone_delta_db: float | None = None
                for anti_retry_index in range(anti_retry_count + 1):
                    anti_state.set(frequency_hz, calibrated_anti_amplitude, 0.0)
                    time.sleep(args.settle_sec)
                    anti_score = collect_score(
                        server_url=args.server_url,
                        duration_sec=args.health_segment_sec,
                        poll_sec=args.poll_sec,
                        phase=f"anti_{probe_index + 1}_{anti_retry_index + 1}",
                        candidate=Candidate(frequency_hz, calibrated_anti_amplitude, 0.0),
                    )
                    all_samples.extend(anti_score.pop("samples"))

                    anti_rms_delta_db = None
                    if ambient_gap.get("rms_mean_dbfs") is not None and anti_score.get("rms_mean_dbfs") is not None:
                        anti_rms_delta_db = float(anti_score["rms_mean_dbfs"]) - float(ambient_gap["rms_mean_dbfs"])

                    anti_tone_delta_db = None
                    if ambient_gap.get("tone_mag_mean_dbfs") is not None and anti_score.get("tone_mag_mean_dbfs") is not None:
                        anti_tone_delta_db = float(anti_score["tone_mag_mean_dbfs"]) - float(ambient_gap["tone_mag_mean_dbfs"])

                    anti_attempts.append(
                        {
                            "attempt_index": anti_retry_index + 1,
                            "anti_amplitude": calibrated_anti_amplitude,
                            "summary": summarize_health_segment(anti_score),
                            "anti_rms_delta_db": anti_rms_delta_db,
                            "anti_tone_delta_db": anti_tone_delta_db,
                            "anti_visible": _round_visible(
                                rms_delta_db=anti_rms_delta_db,
                                tone_delta_db=anti_tone_delta_db,
                                tone_confidence_db=anti_score.get("tone_confidence_mean_db"),
                                rms_gate_db=args.health_rms_visibility_gate_db,
                                tone_gate_db=args.health_visibility_gate_db,
                                confidence_gate_db=args.health_confidence_gate_db,
                            ),
                        }
                    )
                    anti_visible_now = bool(anti_attempts[-1]["anti_visible"])
                    if anti_visible_now and (
                        (anti_rms_delta_db is not None and anti_rms_delta_db >= anti_target_delta_db)
                        or (anti_tone_delta_db is not None and anti_tone_delta_db >= anti_target_delta_db)
                    ):
                        break
                    next_anti_amplitude = _adjust_measured_amplitude(
                        amplitude=calibrated_anti_amplitude,
                        measured_delta_db=anti_rms_delta_db if anti_rms_delta_db is not None else anti_tone_delta_db,
                        target_delta_db=anti_target_delta_db,
                        max_amplitude=anti_max_amplitude,
                    )
                    if next_anti_amplitude == calibrated_anti_amplitude:
                        break
                    print(
                        f"  anti amplitude still low at {calibrated_anti_amplitude:.3f}; trying {next_anti_amplitude:.3f}",
                        flush=True,
                    )
                    calibrated_anti_amplitude = next_anti_amplitude
                if anti_score is None:
                    raise RuntimeError("anti calibration did not produce a score")

                anti_state.set(frequency_hz, 0.0, 0.0)

                source_rms_delta_db = None
                if ambient_start.get("rms_mean_dbfs") is not None and source_score.get("rms_mean_dbfs") is not None:
                    source_rms_delta_db = float(source_score["rms_mean_dbfs"]) - float(ambient_start["rms_mean_dbfs"])
                source_tone_delta_db = None
                if ambient_start.get("tone_mag_mean_dbfs") is not None and source_score.get("tone_mag_mean_dbfs") is not None:
                    source_tone_delta_db = float(source_score["tone_mag_mean_dbfs"]) - float(ambient_start["tone_mag_mean_dbfs"])

                anti_visible = bool(anti_attempts[-1]["anti_visible"]) if anti_attempts else False

                probe_rounds.append(
                    {
                        "round_index": probe_index + 1,
                        "ambient_start": summarize_health_segment(ambient_start),
                        "source": summarize_health_segment(source_score),
                        "ambient_gap": summarize_health_segment(ambient_gap),
                        "anti": summarize_health_segment(anti_score),
                        "source_rms_delta_db": source_rms_delta_db,
                        "anti_rms_delta_db": anti_rms_delta_db,
                        "source_tone_delta_db": source_tone_delta_db,
                        "anti_tone_delta_db": anti_tone_delta_db,
                        "calibrated_anti_amplitude": calibrated_anti_amplitude,
                        "anti_attempts": anti_attempts,
                        "source_visible": _round_visible(
                            rms_delta_db=source_rms_delta_db,
                            tone_delta_db=source_tone_delta_db,
                            tone_confidence_db=source_score.get("tone_confidence_mean_db"),
                            rms_gate_db=args.health_rms_visibility_gate_db,
                            tone_gate_db=args.health_visibility_gate_db,
                            confidence_gate_db=args.health_confidence_gate_db,
                        ),
                        "anti_visible": _round_visible(
                            rms_delta_db=anti_rms_delta_db,
                            tone_delta_db=anti_tone_delta_db,
                            tone_confidence_db=anti_score.get("tone_confidence_mean_db"),
                            rms_gate_db=args.health_rms_visibility_gate_db,
                            tone_gate_db=args.health_visibility_gate_db,
                            confidence_gate_db=args.health_confidence_gate_db,
                        ),
                    }
                )
                calibrated_anti_amplitudes.append(calibrated_anti_amplitude)

                if probe_index < probe_repeats - 1:
                    time.sleep(probe_round_gap_sec)
    finally:
        try:
            post_phone_command(args.server_url, build_mic_meter_command(False))
        except Exception as exc:  # noqa: BLE001 - best-effort cleanup only.
            print(f"failed to disable phone mic meter during cleanup: {exc}", flush=True)

    samples_path = run_dir / "phone_mic_samples.jsonl"
    with samples_path.open("w") as sample_file:
        for sample in all_samples:
            sample_file.write(json.dumps(sample) + "\n")

    source_rounds = [round_record for round_record in probe_rounds if round_record.get("source_tone_delta_db") is not None]
    anti_rounds = [round_record for round_record in probe_rounds if round_record.get("anti_tone_delta_db") is not None]
    source_rms_delta_db = _median_or_none([round_record.get("source_rms_delta_db") for round_record in source_rounds])
    anti_rms_delta_db = _median_or_none([round_record.get("anti_rms_delta_db") for round_record in anti_rounds])
    source_tone_delta_db = _median_or_none([round_record.get("source_tone_delta_db") for round_record in source_rounds])
    anti_tone_delta_db = _median_or_none([round_record.get("anti_tone_delta_db") for round_record in anti_rounds])
    calibrated_anti_amplitude = _median_or_none([round_record.get("calibrated_anti_amplitude") for round_record in anti_rounds])

    consensus_threshold = max(1, int(math.ceil(probe_repeats / 2.0)))
    source_visible = sum(1 for round_record in source_rounds if bool(round_record.get("source_visible"))) >= consensus_threshold
    anti_visible = sum(1 for round_record in anti_rounds if bool(round_record.get("anti_visible"))) >= consensus_threshold
    report = {
        "mode": "health_diagnostic",
        "run_dir": str(run_dir),
        "config": config,
        "initial_phone_status": initial_status,
        "segments": {
            "ambient_start": _median_segment_summary([round_record["ambient_start"] for round_record in probe_rounds]),
            "source": _median_segment_summary([round_record["source"] for round_record in probe_rounds]),
            "ambient_gap": _median_segment_summary([round_record["ambient_gap"] for round_record in probe_rounds]),
            "anti": _median_segment_summary([round_record["anti"] for round_record in probe_rounds]),
        },
        "source_delta_db": source_rms_delta_db,
        "anti_delta_db": anti_rms_delta_db,
        "source_tone_delta_db": source_tone_delta_db,
        "anti_tone_delta_db": anti_tone_delta_db,
        "calibrated_anti_amplitude": calibrated_anti_amplitude,
        "calibrated_anti_amplitudes": calibrated_anti_amplitudes,
        "visibility_gate_db": args.health_visibility_gate_db,
        "rms_visibility_gate_db": args.health_rms_visibility_gate_db,
        "confidence_visibility_gate_db": args.health_confidence_gate_db,
        "source_visible": source_visible,
        "anti_visible": anti_visible,
        "all_have_authority": bool(source_visible and anti_visible),
        "probe_repeats": probe_repeats,
        "probe_round_gap_sec": probe_round_gap_sec,
        "probe_rounds": probe_rounds,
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
    write_latest_report_pointer(Path(args.output_dir), run_dir / "report.json")
    print(json.dumps(report, indent=2), flush=True)
    return report


def run(args: argparse.Namespace) -> dict[str, Any]:
    started_at = datetime.now(timezone.utc)
    run_dir = Path(args.output_dir) / started_at.strftime("%Y%m%d-%H%M%S_phone_source_authority")
    run_dir.mkdir(parents=True, exist_ok=True)
    frequencies = parse_float_list(args.frequencies_hz)

    source_device_index, source_device_name = resolve_sounddevice_output_device_spec(
        args.source_output_device,
        role="source",
    )
    anti_device_index, anti_device_name = resolve_sounddevice_output_device_spec(
        args.anti_output_device,
        role="anti",
    )
    if source_device_index == anti_device_index:
        raise RuntimeError(
            "source and anti output devices resolve to the same physical output; "
            f"source={args.source_output_device!r}->{source_device_index}:{source_device_name}, "
            f"anti={args.anti_output_device!r}->{anti_device_index}:{anti_device_name}"
        )

    post_phone_command(
        args.server_url,
        build_mic_meter_command(
            True,
            mic_config={"audio_source": args.mic_source},
            target_tone_frequency_hz=float(frequencies[0]) if frequencies else None,
        ),
    )
    initial_status = wait_for_phone_mic_meter_ready(args.server_url, require_fresh=True)
    if initial_status.get("screen") != "phone-noise-source":
        raise RuntimeError(f"phone is not on expected app screen: {initial_status}")
    if mic_rms_dbfs(initial_status) is None:
        raise RuntimeError(f"phone mic meter is not ready: {initial_status}")

    anti_amplitudes = parse_float_list(args.anti_amplitudes)
    source_state = ToneState(80.0, 0.0, 0.0)
    anti_state = ToneState(80.0, 0.0, 0.0)
    all_samples: list[dict[str, Any]] = []
    frequency_summaries: list[dict[str, Any]] = []

    config = {
        "started_utc": started_at.isoformat(),
        "server_url": args.server_url,
        "mic_source": args.mic_source,
        "frequencies_hz": frequencies,
        "source_output_device": source_device_index,
        "source_output_device_spec": str(args.source_output_device),
        "source_output_device_name": source_device_name,
        "anti_output_device": anti_device_index,
        "anti_output_device_spec": str(args.anti_output_device),
        "anti_output_device_name": anti_device_name,
        "same_output_device": source_device_index == anti_device_index,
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
        device=source_device_index,
        channels=2,
        samplerate=args.source_sample_rate,
        dtype="float32",
        callback=SineCallback(source_state, args.source_sample_rate),
    )
    anti_stream = sd.OutputStream(
        device=anti_device_index,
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
    write_latest_report_pointer(Path(args.output_dir), run_dir / "report.json")
    seed_payload = build_latest_seed_payload(run_dir / "report.json", report)
    if seed_payload is not None:
        write_latest_seed_pointer(Path(args.output_dir), seed_payload)
    print(json.dumps(report, indent=2), flush=True)
    return report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--health-diagnostic", action="store_true")
    parser.add_argument("--frequencies-hz", default="80,140,200")
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--mic-source", default="default")
    parser.add_argument("--source-output-device", required=True)
    parser.add_argument("--anti-output-device", required=True)
    parser.add_argument("--source-amplitude", type=float, default=0.06)
    parser.add_argument("--anti-amplitude", type=float, default=0.018)
    parser.add_argument("--anti-amplitudes", default="0.03,0.06,0.09,0.12,0.18,0.24,0.30")
    parser.add_argument("--source-sample-rate", type=int, default=44100)
    parser.add_argument("--anti-sample-rate", type=int, default=48000)
    parser.add_argument("--settle-sec", type=float, default=1.0)
    parser.add_argument("--score-sec", type=float, default=2.0)
    parser.add_argument("--poll-sec", type=float, default=0.25)
    parser.add_argument("--health-frequency-hz", type=float, default=140.0)
    parser.add_argument("--health-segment-sec", type=float, default=2.0)
    parser.add_argument("--health-gap-sec", type=float, default=2.0)
    parser.add_argument("--health-probe-repeats", type=int, default=1)
    parser.add_argument("--health-round-gap-sec", type=float, default=0.5)
    parser.add_argument("--health-visibility-gate-db", type=float, default=1.0)
    parser.add_argument("--health-rms-visibility-gate-db", type=float, default=5.0)
    parser.add_argument("--health-confidence-gate-db", type=float, default=5.0)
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
