#!/usr/bin/env python3
"""Replay the predictive controller offline from saved telemetry."""

from __future__ import annotations

import argparse
from copy import deepcopy
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from run_phone_quiet_spot_search import (
    Candidate,
    ContinuousPredictiveTracker,
    candidate_key,
    clamp,
    normalize_phase_deg,
    signed_phase_delta_deg,
)
from src.phone_noise_lab import summarize_raw_audio_window


DURABILITY_TARGET_MIN_CONFIDENCE_DB = 3.0
DURABILITY_TARGET_MIN_STABILITY_SCORE = 0.25


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True, help="Existing run directory containing report.json and phone_mic_samples.jsonl.")
    parser.add_argument("--phase", default="final_hold_predictive", help="Sample phase to replay.")
    parser.add_argument("--control-phase", default="final_control_predictive", help="Matching control phase for short-window scoring.")
    parser.add_argument("--window-sec", type=float, default=0.0, help="Aggregate telemetry into fixed windows before replaying. Use 0 for per-sample replay.")
    parser.add_argument(
        "--raw-window-sec",
        type=float,
        default=0.2,
        help="Duration of the centered raw-audio window used when replaying uploaded WAVs.",
    )
    parser.add_argument("--output-dir", default=None, help="Where to write replay artifacts. Defaults to <run-dir>/replay.")
    parser.add_argument("--min-confidence-db", type=float, default=5.0)
    parser.add_argument("--min-stability-score", type=float, default=0.5)
    parser.add_argument(
        "--complex-gain",
        type=float,
        default=0.75,
        help="Bounded gain used by the complex tone-error replay update.",
    )
    parser.add_argument("--stale-telemetry-repeat-limit", type=int, default=1)
    parser.add_argument("--summary-file", default=None)
    return parser.parse_args()


def build_replay_search_grid(args: argparse.Namespace) -> dict[str, list[float] | list[int]]:
    raw_window_sec = float(args.raw_window_sec)
    min_confidence_db = float(args.min_confidence_db)
    min_stability_score = float(args.min_stability_score)
    complex_gain = float(args.complex_gain)
    stale_telemetry_repeat_limit = int(args.stale_telemetry_repeat_limit)
    return {
        "raw_window_secs": [round(value, 6) for value in sorted({
            max(0.1, raw_window_sec * 0.25),
            max(0.15, raw_window_sec * 0.75),
            raw_window_sec,
            max(0.3, raw_window_sec * 1.5),
        })],
        "min_confidence_dbs": [round(value, 6) for value in sorted({
            0.0,
            min_confidence_db,
            1.0,
            DURABILITY_TARGET_MIN_CONFIDENCE_DB,
            5.0,
        })],
        "min_stability_scores": [round(value, 6) for value in sorted({
            0.0,
            min_stability_score,
            DURABILITY_TARGET_MIN_STABILITY_SCORE,
            0.5,
        })],
        "complex_gains": [round(value, 6) for value in sorted({
            max(0.05, complex_gain * 0.5),
            max(0.05, complex_gain * 0.75),
            complex_gain,
            1.0,
        })],
        "stale_telemetry_repeat_limits": sorted({
            max(1, stale_telemetry_repeat_limit - 1),
            stale_telemetry_repeat_limit,
            stale_telemetry_repeat_limit + 1,
        }),
    }


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_samples(path: Path) -> list[dict[str, Any]]:
    samples: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            sample = json.loads(line)
            if isinstance(sample, dict):
                samples.append(sample)
    return samples


def select_phase_samples(samples: list[dict[str, Any]], phase: str) -> list[dict[str, Any]]:
    return [sample for sample in samples if str(sample.get("phase")) == phase]


def chunk_phase_samples(samples: list[dict[str, Any]], window_sec: float) -> list[list[dict[str, Any]]]:
    if window_sec <= 0.0:
        return [[sample] for sample in samples]
    chunks: list[list[dict[str, Any]]] = []
    current_chunk: list[dict[str, Any]] = []
    current_index: int | None = None
    for sample in samples:
        elapsed_sec = float(sample.get("elapsed_sec", 0.0))
        window_index = int(elapsed_sec // window_sec)
        if current_index is None or window_index == current_index:
            current_index = window_index
            current_chunk.append(sample)
            continue
        chunks.append(current_chunk)
        current_chunk = [sample]
        current_index = window_index
    if current_chunk:
        chunks.append(current_chunk)
    return chunks


def mean_or_none(values: list[float]) -> float | None:
    return float(sum(values) / len(values)) if values else None


def _report_score_to_raw_audio_score(
    score_summary: dict[str, Any],
    *,
    frequency_hz: float,
) -> dict[str, Any] | None:
    tone_mag_dbfs = score_summary.get("tone_mag_mean_dbfs")
    wideband_rms_dbfs = score_summary.get("rms_mean_dbfs")
    tone_phase_deg = score_summary.get("tone_phase_mean_deg")
    if not isinstance(tone_mag_dbfs, (int, float)) or not isinstance(wideband_rms_dbfs, (int, float)) or not isinstance(tone_phase_deg, (int, float)):
        return None
    tone_magnitude = 10.0 ** (float(tone_mag_dbfs) / 20.0)
    phase_radians = math.radians(float(tone_phase_deg))
    sample_count = score_summary.get("sample_count")
    if not isinstance(sample_count, (int, float)):
        sample_count = 0
    return {
        "band_source": "report_score",
        "wav_path": str((((score_summary.get("raw_capture") or {}).get("artifacts") or {}).get("wav_path") or "")),
        "frequency_hz": float(frequency_hz),
        "sample_rate": score_summary.get("sample_rate"),
        "sample_count": int(sample_count),
        "tone_bin_hz": score_summary.get("tone_bin_hz") or float(frequency_hz),
        "tone_mag_dbfs": float(tone_mag_dbfs),
        "wideband_rms_dbfs": float(wideband_rms_dbfs),
        "tone_complex_real": float(tone_magnitude * math.cos(phase_radians)),
        "tone_complex_imag": float(tone_magnitude * math.sin(phase_radians)),
        "tone_complex_magnitude": float(tone_magnitude),
        "tone_complex_phase_deg": float(tone_phase_deg),
        "window_start_sec": score_summary.get("window_start_sec"),
        "window_duration_sec": score_summary.get("window_duration_sec") or score_summary.get("duration_sec"),
        "error": score_summary.get("error"),
    }


def _raw_audio_score_has_useful_metrics(raw_audio_score: dict[str, Any]) -> bool:
    return all(
        isinstance(raw_audio_score.get(key), (int, float))
        for key in ("tone_mag_dbfs", "wideband_rms_dbfs", "tone_complex_phase_deg")
    )


def summarize_phase_window(samples: list[dict[str, Any]], *, phase: str, window_index: int, window_sec: float) -> dict[str, Any]:
    if not samples:
        raise ValueError("window samples must be non-empty")
    first = samples[0]
    last = samples[-1]
    rms_values = [float(sample["rms_dbfs"]) for sample in samples if isinstance(sample.get("rms_dbfs"), (int, float))]
    peak_values = [float(sample["peak_dbfs"]) for sample in samples if isinstance(sample.get("peak_dbfs"), (int, float))]
    tone_mag_values = [float(sample["tone_mag_dbfs"]) for sample in samples if isinstance(sample.get("tone_mag_dbfs"), (int, float))]
    confidence_values = [float(sample["tone_confidence_db"]) for sample in samples if isinstance(sample.get("tone_confidence_db"), (int, float))]
    phase_values = [float(sample["tone_phase_deg"]) for sample in samples if isinstance(sample.get("tone_phase_deg"), (int, float))]
    stability_values = [float(sample["tone_stability_score"]) for sample in samples if isinstance(sample.get("tone_stability_score"), (int, float))]
    candidate = first.get("candidate") if isinstance(first.get("candidate"), dict) else {}
    tone_mag_mean = mean_or_none(tone_mag_values)
    tone_confidence_mean = mean_or_none(confidence_values)
    tone_phase_mean = mean_or_none(phase_values)
    tone_stability_mean = mean_or_none(stability_values)
    mean_candidate = candidate if isinstance(candidate, dict) else {}
    low_frequency_telemetry = {
        "frequency_hz": mean_candidate.get("frequency_hz"),
        "magnitude_dbfs": tone_mag_mean,
        "confidence_db": tone_confidence_mean,
        "phase_deg": tone_phase_mean,
        "stability": {"stability_score": tone_stability_mean},
    }
    raw_low_frequency_telemetry = first.get("raw_low_frequency_telemetry")
    target_tone_telemetry = first.get("target_tone_telemetry")
    if len(samples) == 1 and isinstance(raw_low_frequency_telemetry, dict):
        low_frequency_telemetry = raw_low_frequency_telemetry
    if len(samples) == 1 and isinstance(target_tone_telemetry, dict):
        low_frequency_telemetry = target_tone_telemetry
    return {
        "phase": phase,
        "window_index": window_index,
        "window_sec": float(window_sec),
        "elapsed_start_sec": float(first.get("elapsed_sec", 0.0)),
        "elapsed_end_sec": float(last.get("elapsed_sec", 0.0)),
        "sample_count": len(samples),
        "candidate": candidate,
        "rms_mean_dbfs": mean_or_none(rms_values),
        "rms_min_dbfs": min(rms_values) if rms_values else None,
        "rms_max_dbfs": max(rms_values) if rms_values else None,
        "peak_max_dbfs": max(peak_values) if peak_values else None,
        "tone_mag_mean_dbfs": tone_mag_mean,
        "tone_mag_min_dbfs": min(tone_mag_values) if tone_mag_values else None,
        "tone_mag_max_dbfs": max(tone_mag_values) if tone_mag_values else None,
        "tone_confidence_mean_db": tone_confidence_mean,
        "tone_phase_mean_deg": tone_phase_mean,
        "tone_stability_mean": tone_stability_mean,
        "low_frequency_telemetry": low_frequency_telemetry,
        "tone_telemetry": low_frequency_telemetry,
        "raw_low_frequency_telemetry": raw_low_frequency_telemetry,
        "target_tone_telemetry": target_tone_telemetry,
        "phone_updated_utc": last.get("phone_updated_utc"),
        "samples": samples,
    }


def summarize_raw_capture_window(
    raw_capture: dict[str, Any],
    *,
    phase: str,
    window_index: int,
    frequency_hz: float,
    window_sec: float = 0.2,
    raw_audio_score: dict[str, Any] | None = None,
    score_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    wav_path = str(raw_capture.get("wav_path") or "").strip()
    synthesized_from_summary = False
    if wav_path:
        wav_file = Path(wav_path)
        if wav_file.exists():
            raw_audio_score = summarize_raw_audio_window(
                wav_path,
                frequency_hz=frequency_hz,
                duration_sec=max(0.0, float(window_sec)),
            )
        elif not isinstance(raw_audio_score, dict) or not _raw_audio_score_has_useful_metrics(raw_audio_score):
            raw_audio_score = None
    if not isinstance(raw_audio_score, dict) or not _raw_audio_score_has_useful_metrics(raw_audio_score):
        raw_audio_score = _report_score_to_raw_audio_score(
            score_summary if isinstance(score_summary, dict) else raw_capture,
            frequency_hz=frequency_hz,
        )
        if raw_audio_score is None:
            raise ValueError("raw capture must include wav_path, raw_audio_score, or score_summary")
        synthesized_from_summary = True
    if synthesized_from_summary and float(window_sec) > 0.0:
        raw_audio_score = dict(raw_audio_score)
        raw_audio_score["window_duration_sec"] = float(window_sec)
    sample_count = raw_audio_score.get("sample_count")
    if not isinstance(sample_count, (int, float)):
        sample_count = 0
    candidate = {
        "frequency_hz": float(frequency_hz),
        "amplitude": None,
        "phase_deg": None,
    }
    return {
        "phase": phase,
        "window_index": window_index,
        "window_sec": None,
        "elapsed_start_sec": 0.0,
        "elapsed_end_sec": None,
        "sample_count": int(sample_count),
        "candidate": candidate,
        "rms_mean_dbfs": raw_audio_score.get("wideband_rms_dbfs"),
        "rms_min_dbfs": raw_audio_score.get("wideband_rms_dbfs"),
        "rms_max_dbfs": raw_audio_score.get("wideband_rms_dbfs"),
        "peak_max_dbfs": None,
        "tone_mag_mean_dbfs": raw_audio_score.get("tone_mag_dbfs"),
        "tone_mag_min_dbfs": raw_audio_score.get("tone_mag_dbfs"),
        "tone_mag_max_dbfs": raw_audio_score.get("tone_mag_dbfs"),
        "tone_confidence_mean_db": None,
        "tone_phase_mean_deg": raw_audio_score.get("tone_complex_phase_deg"),
        "tone_stability_mean": None,
        "low_frequency_telemetry": {
            "frequency_hz": float(frequency_hz),
            "magnitude_dbfs": raw_audio_score.get("tone_mag_dbfs"),
            "confidence_db": None,
            "phase_deg": raw_audio_score.get("tone_complex_phase_deg"),
            "stability": {"stability_score": None},
            "band_source": "raw_audio",
        },
        "tone_telemetry": {
            "frequency_hz": float(frequency_hz),
            "magnitude_dbfs": raw_audio_score.get("tone_mag_dbfs"),
            "confidence_db": None,
            "phase_deg": raw_audio_score.get("tone_complex_phase_deg"),
            "stability": {"stability_score": None},
            "band_source": "raw_audio",
        },
        "phone_updated_utc": None,
        "raw_audio_score": raw_audio_score,
        "raw_capture": raw_capture,
        "samples": [],
    }


def pair_window_scores(control_windows: list[dict[str, Any]], candidate_windows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    paired: list[dict[str, Any]] = []
    for window_index, (control, candidate) in enumerate(zip(control_windows, candidate_windows)):
        control_rms = control.get("rms_mean_dbfs")
        candidate_rms = candidate.get("rms_mean_dbfs")
        control_tone = control.get("tone_mag_mean_dbfs")
        candidate_tone = candidate.get("tone_mag_mean_dbfs")
        paired.append(
            {
                "window_index": window_index,
                "window_sec": candidate.get("window_sec"),
                "control": control,
                "candidate": candidate,
                "rms_reduction_db": control_rms - candidate_rms if isinstance(control_rms, (int, float)) and isinstance(candidate_rms, (int, float)) else None,
                "tone_reduction_db": control_tone - candidate_tone if isinstance(control_tone, (int, float)) and isinstance(candidate_tone, (int, float)) else None,
            }
        )
    return paired


def _select_report_frequency_entry(run_report: dict[str, Any], frequency_hz: float) -> dict[str, Any] | None:
    frequencies = run_report.get("frequencies")
    if not isinstance(frequencies, list):
        return None
    matching_entries = [entry for entry in frequencies if isinstance(entry, dict)]
    if not matching_entries:
        return None
    return min(matching_entries, key=lambda entry: abs(float(entry.get("frequency_hz", frequency_hz)) - float(frequency_hz)))


def _normalize_raw_capture_for_replay(raw_capture: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(raw_capture, dict):
        return None
    wav_path = ""
    artifacts = raw_capture.get("artifacts")
    if isinstance(artifacts, dict):
        wav_path = str(artifacts.get("wav_path") or "").strip()
    if not wav_path:
        wav_path = str(raw_capture.get("wav_path") or "").strip()
    if not wav_path:
        raw_audio_score = raw_capture.get("raw_audio_score")
        if isinstance(raw_audio_score, dict):
            wav_path = str(raw_audio_score.get("wav_path") or "").strip()
    if not wav_path:
        return None
    return {
        "capture_id": raw_capture.get("capture_id"),
        "label": raw_capture.get("label"),
        "wav_path": wav_path,
        "sample_rate": raw_capture.get("sample_rate"),
        "band_low_hz": raw_capture.get("band_low_hz"),
        "band_high_hz": raw_capture.get("band_high_hz"),
    }


def _raw_audio_score_to_complex(raw_audio_score: dict[str, Any] | None) -> complex | None:
    if not isinstance(raw_audio_score, dict):
        return None
    real = raw_audio_score.get("tone_complex_real")
    imag = raw_audio_score.get("tone_complex_imag")
    if not isinstance(real, (int, float)) or not isinstance(imag, (int, float)):
        return None
    return complex(float(real), float(imag))


def _candidate_to_complex(candidate: Candidate) -> complex:
    return complex(
        float(candidate.amplitude) * math.cos(math.radians(float(candidate.phase_deg))),
        float(candidate.amplitude) * math.sin(math.radians(float(candidate.phase_deg))),
    )


def _candidate_from_complex(candidate: Candidate, next_complex: complex) -> Candidate:
    return Candidate(
        frequency_hz=float(candidate.frequency_hz),
        amplitude=float(min(max(abs(next_complex), 0.0), 0.18)),
        phase_deg=normalize_phase_deg(float(np.degrees(np.angle(next_complex)))) if abs(next_complex) > 1e-12 else 0.0,
    )


def _raw_tone_confidence_db(raw_audio_score: dict[str, Any]) -> float | None:
    tone_mag = raw_audio_score.get("tone_mag_dbfs")
    wideband_rms = raw_audio_score.get("wideband_rms_dbfs")
    if not isinstance(tone_mag, (int, float)) or not isinstance(wideband_rms, (int, float)):
        return None
    return float(wideband_rms) - float(tone_mag)


def _variant_result(
    *,
    name: str,
    candidate: Candidate,
    raw_audio_score: dict[str, Any],
    next_candidate: Candidate,
    baseline_tone_mag_dbfs: float,
    raw_window_sec: float,
    notes: str,
    applied_update: bool,
    variant_direction: str,
) -> dict[str, Any]:
    current_complex = _candidate_to_complex(candidate)
    next_complex = _candidate_to_complex(next_candidate)
    delta_complex = next_complex - current_complex
    predicted_residual_complex = _raw_audio_score_to_complex(raw_audio_score)
    if predicted_residual_complex is None:
        raise ValueError("raw_audio_score must include tone_complex_real and tone_complex_imag")
    predicted_residual_complex = predicted_residual_complex + delta_complex
    predicted_residual_mag = abs(predicted_residual_complex)
    predicted_residual_mag_dbfs = 20.0 * math.log10(max(predicted_residual_mag, 1e-12))
    improvement_db = float(baseline_tone_mag_dbfs) - float(predicted_residual_mag_dbfs)
    return {
        "name": name,
        "direction": variant_direction,
        "notes": notes,
        "candidate": candidate.__dict__,
        "next_candidate": next_candidate.__dict__,
        "applied_update": bool(applied_update),
        "baseline_tone_mag_dbfs": float(baseline_tone_mag_dbfs),
        "raw_window_sec": float(raw_window_sec),
        "predicted_residual_complex_real": float(np.real(predicted_residual_complex)),
        "predicted_residual_complex_imag": float(np.imag(predicted_residual_complex)),
        "predicted_residual_complex_magnitude": float(predicted_residual_mag),
        "predicted_residual_tone_mag_dbfs": float(predicted_residual_mag_dbfs),
        "improvement_db": float(improvement_db),
        "raw_audio_score": raw_audio_score,
    }


def evaluate_control_law_variant(
    name: str,
    *,
    candidate: Candidate,
    raw_audio_score: dict[str, Any],
    raw_capture: dict[str, Any],
    baseline_tone_mag_dbfs: float,
    raw_window_sec: float,
    gain: float,
) -> dict[str, Any]:
    error_complex = _raw_audio_score_to_complex(raw_audio_score)
    if error_complex is None:
        raise ValueError("raw_audio_score must include tone_complex_real and tone_complex_imag")
    current_complex = _candidate_to_complex(candidate)
    error_mag = abs(error_complex)
    error_phase_deg = float(np.degrees(np.angle(error_complex)))
    confidence_db = _raw_tone_confidence_db(raw_audio_score)
    tone_margin_db = confidence_db if confidence_db is not None else float("-inf")

    if name == "phase-step rule":
        phase_error_deg = signed_phase_delta_deg(candidate.phase_deg, normalize_phase_deg(error_phase_deg + 180.0))
        phase_step_deg = 12.0 * float(gain) * (1.0 if phase_error_deg >= 0.0 else -1.0)
        next_candidate = Candidate(
            frequency_hz=candidate.frequency_hz,
            amplitude=candidate.amplitude,
            phase_deg=normalize_phase_deg(candidate.phase_deg + phase_step_deg),
        )
        return _variant_result(
            name=name,
            candidate=candidate,
            raw_audio_score=raw_audio_score,
            next_candidate=next_candidate,
            baseline_tone_mag_dbfs=float(raw_audio_score["tone_mag_dbfs"]),
            raw_window_sec=raw_window_sec,
            notes=f"phase error {phase_error_deg:.3f} deg",
            applied_update=True,
            variant_direction="phase_only",
        )

    if name == "amplitude-step rule":
        target_amplitude = clamp(
            float(candidate.amplitude) - float(gain) * float(error_mag) * 2.0,
            0.0,
            0.18,
        )
        next_candidate = Candidate(
            frequency_hz=candidate.frequency_hz,
            amplitude=target_amplitude,
            phase_deg=candidate.phase_deg,
        )
        return _variant_result(
            name=name,
            candidate=candidate,
            raw_audio_score=raw_audio_score,
            next_candidate=next_candidate,
            baseline_tone_mag_dbfs=float(raw_audio_score["tone_mag_dbfs"]),
            raw_window_sec=raw_window_sec,
            notes=f"amplitude error magnitude {error_mag:.6f}",
            applied_update=True,
            variant_direction="amplitude_only",
        )

    if name == "update clipping":
        clipped = complex_tone_error_update(candidate, raw_audio_score, gain=gain, max_update_magnitude=0.0025)
        next_candidate = Candidate(
            frequency_hz=float(clipped["next_candidate"]["frequency_hz"]),
            amplitude=float(clipped["next_candidate"]["amplitude"]),
            phase_deg=float(clipped["next_candidate"]["phase_deg"]),
        )
        return _variant_result(
            name=name,
            candidate=candidate,
            raw_audio_score=raw_audio_score,
            next_candidate=next_candidate,
            baseline_tone_mag_dbfs=float(raw_audio_score["tone_mag_dbfs"]),
            raw_window_sec=raw_window_sec,
            notes="tight correction clip",
            applied_update=True,
            variant_direction="complex_clipped",
        )

    if name == "confidence gating":
        if tone_margin_db < 12.0:
            next_candidate = candidate
            applied = False
            note = f"gated off at margin {tone_margin_db:.3f} dB"
        else:
            clipped = complex_tone_error_update(candidate, raw_audio_score, gain=gain)
            next_candidate = Candidate(
                frequency_hz=float(clipped["next_candidate"]["frequency_hz"]),
                amplitude=float(clipped["next_candidate"]["amplitude"]),
                phase_deg=float(clipped["next_candidate"]["phase_deg"]),
            )
            applied = True
            note = f"passed gate at margin {tone_margin_db:.3f} dB"
        return _variant_result(
            name=name,
            candidate=candidate,
            raw_audio_score=raw_audio_score,
            next_candidate=next_candidate,
            baseline_tone_mag_dbfs=float(raw_audio_score["tone_mag_dbfs"]),
            raw_window_sec=raw_window_sec,
            notes=note,
            applied_update=applied,
            variant_direction="gate_on_margin",
        )

    if name == "phase unwrap handling":
        phase_error_deg = signed_phase_delta_deg(candidate.phase_deg, normalize_phase_deg(error_phase_deg + 180.0))
        next_candidate = Candidate(
            frequency_hz=candidate.frequency_hz,
            amplitude=candidate.amplitude,
            phase_deg=normalize_phase_deg(candidate.phase_deg + float(gain) * phase_error_deg),
        )
        return _variant_result(
            name=name,
            candidate=candidate,
            raw_audio_score=raw_audio_score,
            next_candidate=next_candidate,
            baseline_tone_mag_dbfs=float(raw_audio_score["tone_mag_dbfs"]),
            raw_window_sec=raw_window_sec,
            notes=f"wrapped phase error {phase_error_deg:.3f} deg",
            applied_update=True,
            variant_direction="phase_unwrapped",
        )

    if name == "error-window length":
        wav_path = str(raw_capture.get("wav_path") or "").strip()
        if wav_path and Path(wav_path).exists():
            resized_score = summarize_raw_audio_window(
                wav_path,
                frequency_hz=float(candidate.frequency_hz),
                duration_sec=0.1,
            )
        else:
            resized_score = raw_audio_score
        if not isinstance(resized_score, dict) or not _raw_audio_score_has_useful_metrics(resized_score):
            next_candidate = candidate
            return _variant_result(
                name=name,
                candidate=candidate,
                raw_audio_score=raw_audio_score,
                next_candidate=next_candidate,
                baseline_tone_mag_dbfs=float(raw_audio_score["tone_mag_dbfs"]),
                raw_window_sec=0.1,
                notes="raw window unavailable; kept score summary",
                applied_update=False,
                variant_direction="shorter_window",
            )
        resized_update = complex_tone_error_update(candidate, resized_score, gain=gain)
        next_candidate = Candidate(
            frequency_hz=float(resized_update["next_candidate"]["frequency_hz"]),
            amplitude=float(resized_update["next_candidate"]["amplitude"]),
            phase_deg=float(resized_update["next_candidate"]["phase_deg"]),
        )
        return _variant_result(
            name=name,
            candidate=candidate,
            raw_audio_score=resized_score,
            next_candidate=next_candidate,
            baseline_tone_mag_dbfs=float(raw_audio_score["tone_mag_dbfs"]),
            raw_window_sec=0.1,
            notes="rescored at 100 ms window",
            applied_update=True,
            variant_direction="shorter_window",
        )

    if name == "stale-sample rejection":
        if int(raw_audio_score.get("sample_count", 0)) < 12000 or float(raw_audio_score.get("window_duration_sec", 0.0) or 0.0) < 0.25:
            next_candidate = candidate
            return _variant_result(
                name=name,
                candidate=candidate,
                raw_audio_score=raw_audio_score,
                next_candidate=next_candidate,
                baseline_tone_mag_dbfs=float(raw_audio_score["tone_mag_dbfs"]),
                raw_window_sec=raw_window_sec,
                notes="rejected as stale or too short",
                applied_update=False,
                variant_direction="reject_stale",
            )
        clipped = complex_tone_error_update(candidate, raw_audio_score, gain=gain)
        next_candidate = Candidate(
            frequency_hz=float(clipped["next_candidate"]["frequency_hz"]),
            amplitude=float(clipped["next_candidate"]["amplitude"]),
            phase_deg=float(clipped["next_candidate"]["phase_deg"]),
        )
        return _variant_result(
            name=name,
            candidate=candidate,
            raw_audio_score=raw_audio_score,
            next_candidate=next_candidate,
            baseline_tone_mag_dbfs=float(raw_audio_score["tone_mag_dbfs"]),
            raw_window_sec=raw_window_sec,
            notes="accepted as fresh enough",
            applied_update=True,
            variant_direction="reject_stale",
        )

    if name == "update cadence":
        clipped = complex_tone_error_update(candidate, raw_audio_score, gain=gain * 0.5)
        next_candidate = Candidate(
            frequency_hz=float(clipped["next_candidate"]["frequency_hz"]),
            amplitude=float(clipped["next_candidate"]["amplitude"]),
            phase_deg=float(clipped["next_candidate"]["phase_deg"]),
        )
        return _variant_result(
            name=name,
            candidate=candidate,
            raw_audio_score=raw_audio_score,
            next_candidate=next_candidate,
            baseline_tone_mag_dbfs=float(raw_audio_score["tone_mag_dbfs"]),
            raw_window_sec=raw_window_sec,
            notes="effective gain halved to model slower cadence",
            applied_update=True,
            variant_direction="cadence_halved",
        )

    if name == "complex-step normalization":
        if error_mag <= 1e-12:
            next_candidate = candidate
        else:
            normalized_complex = current_complex - float(gain) * 0.01 * (error_complex / error_mag)
            next_candidate = _candidate_from_complex(candidate, normalized_complex)
        return _variant_result(
            name=name,
            candidate=candidate,
            raw_audio_score=raw_audio_score,
            next_candidate=next_candidate,
            baseline_tone_mag_dbfs=float(raw_audio_score["tone_mag_dbfs"]),
            raw_window_sec=raw_window_sec,
            notes="normalized correction magnitude",
            applied_update=True,
            variant_direction="normalized_complex_step",
        )

    if name == "fallback/relock logic":
        phase_only = evaluate_control_law_variant(
            "phase-step rule",
            candidate=candidate,
            raw_audio_score=raw_audio_score,
            raw_capture=raw_capture,
            baseline_tone_mag_dbfs=baseline_tone_mag_dbfs,
            raw_window_sec=raw_window_sec,
            gain=gain,
        )
        amplitude_only = evaluate_control_law_variant(
            "amplitude-step rule",
            candidate=candidate,
            raw_audio_score=raw_audio_score,
            raw_capture=raw_capture,
            baseline_tone_mag_dbfs=baseline_tone_mag_dbfs,
            raw_window_sec=raw_window_sec,
            gain=gain,
        )
        complex_normalized = evaluate_control_law_variant(
            "complex-step normalization",
            candidate=candidate,
            raw_audio_score=raw_audio_score,
            raw_capture=raw_capture,
            baseline_tone_mag_dbfs=baseline_tone_mag_dbfs,
            raw_window_sec=raw_window_sec,
            gain=gain,
        )
        pool = [phase_only, amplitude_only, complex_normalized]
        best = min(pool, key=lambda item: float(item["predicted_residual_tone_mag_dbfs"]))
        best_candidate = Candidate(
            frequency_hz=float(best["next_candidate"]["frequency_hz"]),
            amplitude=float(best["next_candidate"]["amplitude"]),
            phase_deg=float(best["next_candidate"]["phase_deg"]),
        )
        if float(best["predicted_residual_tone_mag_dbfs"]) >= float(baseline_tone_mag_dbfs):
            best_candidate = candidate
            applied = False
            note = "relocked to baseline because no fallback improved"
        else:
            applied = True
            note = f"rellocked to {best['direction']}"
        return _variant_result(
            name=name,
            candidate=candidate,
            raw_audio_score=raw_audio_score,
            next_candidate=best_candidate,
            baseline_tone_mag_dbfs=float(raw_audio_score["tone_mag_dbfs"]),
            raw_window_sec=raw_window_sec,
            notes=note,
            applied_update=applied,
            variant_direction="fallback_relock",
        )

    raise ValueError(f"unknown control-law variant: {name}")


def collect_control_law_variants(
    run_report: dict[str, Any],
    *,
    gain: float,
    raw_window_sec: float,
) -> list[dict[str, Any]]:
    pairs = _collect_report_raw_capture_pairs(run_report, frequency_hz=180.0, window_sec=raw_window_sec)
    if not pairs:
        return []
    pair = pairs[0]
    candidate_window = pair.get("candidate_window")
    raw_audio_score = candidate_window.get("raw_audio_score") if isinstance(candidate_window, dict) else None
    if not isinstance(candidate_window, dict) or not isinstance(raw_audio_score, dict):
        return []
    candidate_payload = candidate_window.get("candidate")
    if not isinstance(candidate_payload, dict):
        final_score = run_report.get("final_score")
        candidate_payload = final_score.get("candidate") if isinstance(final_score, dict) else None
    if not isinstance(candidate_payload, dict):
        return []
    candidate = Candidate(
        frequency_hz=float(candidate_payload.get("frequency_hz", 180.0)),
        amplitude=float(candidate_payload.get("amplitude") or 0.0),
        phase_deg=float(candidate_payload.get("phase_deg") or 0.0),
    )
    baseline_tone_mag_value = raw_audio_score.get("tone_mag_dbfs")
    if not isinstance(baseline_tone_mag_value, (int, float)):
        return []
    baseline_tone_mag_dbfs = float(baseline_tone_mag_value)
    variant_names = [
        "phase-step rule",
        "amplitude-step rule",
        "update clipping",
        "confidence gating",
        "phase unwrap handling",
        "error-window length",
        "stale-sample rejection",
        "update cadence",
        "complex-step normalization",
        "fallback/relock logic",
    ]
    variants = [
        evaluate_control_law_variant(
            variant_name,
            candidate=candidate,
            raw_audio_score=raw_audio_score,
            raw_capture=pair["candidate_raw_capture"],
            baseline_tone_mag_dbfs=baseline_tone_mag_dbfs,
            raw_window_sec=raw_window_sec,
            gain=gain,
        )
        for variant_name in variant_names
    ]
    for variant in variants:
        variant["improves_baseline"] = float(variant["predicted_residual_tone_mag_dbfs"]) < float(baseline_tone_mag_dbfs)
    return variants


def _replay_tracker_summary(
    *,
    run_report: dict[str, Any],
    phase_samples: list[dict[str, Any]],
    control_samples: list[dict[str, Any]],
    initial_candidate: Candidate,
    source_frequency_hz: float,
    phase: str,
    control_phase: str,
    window_sec: float,
    raw_window_sec: float,
    min_confidence_db: float,
    min_stability_score: float,
    complex_gain: float,
    stale_telemetry_repeat_limit: int,
) -> dict[str, Any]:
    tracker = ContinuousPredictiveTracker(
        initial_candidate=initial_candidate,
        horizon_sec=float((run_report.get("config") or {}).get("final_hold_predictive_horizon_sec", 0.15)),
        amplitude_step=float((run_report.get("config") or {}).get("final_hold_predictive_amplitude_step", 0.0025)),
        min_amplitude=float((run_report.get("config") or {}).get("min_search_amplitude", 0.0)),
        max_amplitude=float((run_report.get("config") or {}).get("max_search_amplitude", 0.18)),
        source_frequency_hz=float(source_frequency_hz),
        min_confidence_db=float(min_confidence_db),
        min_stability_score=float(min_stability_score),
        use_complex_step=True,
        normalize_complex_step=True,
        complex_step_gain=float(complex_gain),
        complex_step_max_update_magnitude=min(0.01, max(0.0, float((run_report.get("config") or {}).get("final_hold_predictive_amplitude_step", 0.0025)))),
        transition_blend=0.35,
        relock_amplitude_decay=0.95,
        stale_telemetry_repeat_limit=int(stale_telemetry_repeat_limit),
    )

    replay_windows = chunk_phase_samples(phase_samples, float(window_sec)) if phase_samples else []
    control_windows = chunk_phase_samples(control_samples, float(window_sec)) if control_samples and float(window_sec) > 0.0 else []

    replay_events: list[dict[str, Any]] = []
    for window_index, window_samples in enumerate(replay_windows):
        window_summary = summarize_phase_window(window_samples, phase=phase, window_index=window_index, window_sec=float(window_sec))
        elapsed_sec = float(window_summary.get("elapsed_end_sec", 0.0))
        before_key = candidate_key(tracker.current_candidate)
        updated_candidate = tracker.update(window_summary, elapsed_sec, tracker.current_candidate)
        after_key = candidate_key(tracker.current_candidate)
        recorded_update = None
        for sample in window_samples:
            if isinstance(sample.get("updated_candidate"), dict):
                recorded_update = sample.get("updated_candidate")
                break
        replay_events.append(
            {
                "elapsed_sec": elapsed_sec,
                "window_index": window_index,
                "window_sample_count": len(window_samples),
                "before_candidate": {
                    "frequency_hz": before_key[0],
                    "amplitude": before_key[1],
                    "phase_deg": before_key[2],
                },
                "after_candidate": tracker.current_candidate.__dict__,
                "returned_candidate": updated_candidate.__dict__ if updated_candidate is not None else None,
                "recorded_update_candidate": recorded_update,
                "match": (
                    candidate_key(Candidate(**recorded_update)) == after_key
                    if isinstance(recorded_update, dict)
                    else updated_candidate is None
                ),
                "window_summary": window_summary,
            }
        )

    recorded_updates = [sample["updated_candidate"] for sample in phase_samples if isinstance(sample.get("updated_candidate"), dict)]
    replayed_updates = [event["after_candidate"] for event in replay_events if event["returned_candidate"] is not None]
    update_mismatch_count = sum(
        1
        for event in replay_events
        if event["recorded_update_candidate"] is not None and not event["match"]
    )

    windowed_pairs = pair_window_scores(
        [summarize_phase_window(chunk, phase=control_phase, window_index=index, window_sec=float(window_sec)) for index, chunk in enumerate(control_windows)]
        if control_windows and float(window_sec) > 0.0
        else [],
        [event["window_summary"] for event in replay_events] if float(window_sec) > 0.0 else [],
    )
    raw_capture_pairs = _collect_report_raw_capture_pairs(
        run_report,
        frequency_hz=source_frequency_hz,
        window_sec=float(raw_window_sec),
    )
    complex_tone_updates = _collect_complex_tone_updates(
        run_report,
        gain=float(complex_gain),
        raw_capture_pairs=raw_capture_pairs,
    )
    control_law_variants = collect_control_law_variants(
        run_report,
        gain=float(complex_gain),
        raw_window_sec=float(raw_window_sec),
    )
    control_candidate_identical = False
    windowed_failure_mode = None
    if windowed_pairs:
        identical_window_count = 0
        positive_tone_reduction = 0
        nonzero_tone_reduction = 0
        for pair in windowed_pairs:
            control = pair["control"]
            candidate = pair["candidate"]
            metrics = [
                (control.get("rms_mean_dbfs"), candidate.get("rms_mean_dbfs")),
                (control.get("tone_mag_mean_dbfs"), candidate.get("tone_mag_mean_dbfs")),
                (control.get("tone_confidence_mean_db"), candidate.get("tone_confidence_mean_db")),
                (control.get("tone_phase_mean_deg"), candidate.get("tone_phase_mean_deg")),
            ]
            if all(
                isinstance(control_value, (int, float))
                and isinstance(candidate_value, (int, float))
                and abs(float(control_value) - float(candidate_value)) < 1e-12
                for control_value, candidate_value in metrics
            ):
                identical_window_count += 1
            tone_reduction = pair.get("tone_reduction_db")
            if isinstance(tone_reduction, (int, float)):
                if abs(float(tone_reduction)) > 1e-12:
                    nonzero_tone_reduction += 1
                if float(tone_reduction) > 0.0:
                    positive_tone_reduction += 1
        control_candidate_identical = identical_window_count == len(windowed_pairs)
        if control_candidate_identical:
            windowed_failure_mode = "candidate and control telemetry are identical to full precision in every replay window"
        elif positive_tone_reduction == 0:
            windowed_failure_mode = "no replay window improves tone reduction over control"
        elif nonzero_tone_reduction == 0:
            windowed_failure_mode = "windowed tone metrics are flat across the replay"

    raw_capture_identical = False
    raw_capture_failure_mode = None
    if raw_capture_pairs:
        pair = raw_capture_pairs[0]
        paired = pair.get("paired")
        if isinstance(paired, dict):
            raw_capture_identical = bool(pair.get("control_candidate_identical"))
            if raw_capture_identical:
                raw_capture_failure_mode = "raw control and candidate captures are identical to full precision"
            elif isinstance(paired.get("tone_reduction_db"), (int, float)):
                raw_capture_failure_mode = "raw control and candidate captures produce a tone reduction delta"

    best_variant = min(control_law_variants, key=lambda variant: float(variant["predicted_residual_tone_mag_dbfs"])) if control_law_variants else None
    return {
        "phase": phase,
        "control_phase": control_phase,
        "window_sec": float(window_sec),
        "raw_window_sec": float(raw_window_sec),
        "min_confidence_db": float(min_confidence_db),
        "min_stability_score": float(min_stability_score),
        "complex_gain": float(complex_gain),
        "sample_count": len(phase_samples),
        "control_sample_count": len(control_samples),
        "window_count": len(replay_windows),
        "control_window_count": len(control_windows),
        "initial_candidate": initial_candidate.__dict__,
        "recorded_update_count": len(recorded_updates),
        "replayed_update_count": len(replayed_updates),
        "update_mismatch_count": update_mismatch_count,
        "windowed_pairs": windowed_pairs,
        "control_candidate_identical": control_candidate_identical,
        "windowed_failure_mode": windowed_failure_mode,
        "raw_capture_pairs": raw_capture_pairs,
        "raw_capture_rms_reduction_db": (
            float(raw_capture_pairs[0]["paired"]["rms_reduction_db"])
            if raw_capture_pairs
            and isinstance(raw_capture_pairs[0].get("paired"), dict)
            and isinstance(raw_capture_pairs[0]["paired"].get("rms_reduction_db"), (int, float))
            else None
        ),
        "raw_capture_tone_reduction_db": (
            float(raw_capture_pairs[0]["paired"]["tone_reduction_db"])
            if raw_capture_pairs
            and isinstance(raw_capture_pairs[0].get("paired"), dict)
            and isinstance(raw_capture_pairs[0]["paired"].get("tone_reduction_db"), (int, float))
            else None
        ),
        "raw_capture_identical": raw_capture_identical,
        "raw_capture_failure_mode": raw_capture_failure_mode,
        "complex_tone_updates": complex_tone_updates,
        "control_law_variants": control_law_variants,
        "best_control_law_variant": best_variant,
        "final_candidate": tracker.current_candidate.__dict__,
        "tracker_summary": tracker.summary(),
        "events": replay_events,
    }


def collect_replay_perturbation_matrix(
    *,
    run_report: dict[str, Any],
    phase_samples: list[dict[str, Any]],
    control_samples: list[dict[str, Any]],
    initial_candidate: Candidate,
    source_frequency_hz: float,
    phase: str,
    control_phase: str,
    window_sec: float,
    raw_window_secs: list[float],
    min_confidence_dbs: list[float],
    min_stability_scores: list[float],
    complex_gains: list[float],
    stale_telemetry_repeat_limits: list[int],
) -> list[dict[str, Any]]:
    matrix: list[dict[str, Any]] = []
    for stale_telemetry_repeat_limit in stale_telemetry_repeat_limits:
        for raw_window_sec in raw_window_secs:
            for min_confidence_db in min_confidence_dbs:
                for min_stability_score in min_stability_scores:
                    for complex_gain in complex_gains:
                        summary = _replay_tracker_summary(
                            run_report=run_report,
                            phase_samples=phase_samples,
                            control_samples=control_samples,
                            initial_candidate=initial_candidate,
                            source_frequency_hz=source_frequency_hz,
                            phase=phase,
                            control_phase=control_phase,
                            window_sec=window_sec,
                            raw_window_sec=raw_window_sec,
                            min_confidence_db=min_confidence_db,
                            min_stability_score=min_stability_score,
                            complex_gain=complex_gain,
                            stale_telemetry_repeat_limit=stale_telemetry_repeat_limit,
                        )
                        best_variant = summary.get("best_control_law_variant")
                        matrix.append(
                            {
                                "settings": {
                                    "raw_window_sec": float(raw_window_sec),
                                    "min_confidence_db": float(min_confidence_db),
                                    "min_stability_score": float(min_stability_score),
                                    "complex_gain": float(complex_gain),
                                    "stale_telemetry_repeat_limit": int(stale_telemetry_repeat_limit),
                                },
                                "replayed_update_count": summary["replayed_update_count"],
                                "update_mismatch_count": summary["update_mismatch_count"],
                                "control_candidate_identical": summary["control_candidate_identical"],
                                "raw_capture_rms_reduction_db": summary["raw_capture_rms_reduction_db"],
                                "raw_capture_tone_reduction_db": summary["raw_capture_tone_reduction_db"],
                                "raw_capture_identical": summary["raw_capture_identical"],
                                "raw_capture_failure_mode": summary["raw_capture_failure_mode"],
                                "windowed_failure_mode": summary["windowed_failure_mode"],
                                "best_control_law_variant": best_variant,
                                "tracker_summary": summary["tracker_summary"],
                            }
                        )
    return matrix


def score_replay_matrix_cell(cell: dict[str, Any]) -> float:
    settings = cell.get("settings") if isinstance(cell.get("settings"), dict) else {}
    best_variant = cell.get("best_control_law_variant") if isinstance(cell.get("best_control_law_variant"), dict) else {}
    tracker_summary = cell.get("tracker_summary") if isinstance(cell.get("tracker_summary"), dict) else {}
    raw_capture_rms_reduction_db = cell.get("raw_capture_rms_reduction_db")
    raw_capture_tone_reduction_db = cell.get("raw_capture_tone_reduction_db")
    improvement = best_variant.get("improvement_db")
    if not isinstance(improvement, (int, float)):
        improvement = float("-inf")
    improvement = min(float(improvement), 12.0)
    absolute_rms_reduction = float(raw_capture_rms_reduction_db) if isinstance(raw_capture_rms_reduction_db, (int, float)) else 0.0
    absolute_tone_reduction = float(raw_capture_tone_reduction_db) if isinstance(raw_capture_tone_reduction_db, (int, float)) else 0.0
    raw_window_sec = float(settings.get("raw_window_sec") or 0.0)
    min_confidence_db = float(settings.get("min_confidence_db") or 0.0)
    min_stability_score = float(settings.get("min_stability_score") or 0.0)
    complex_gain = float(settings.get("complex_gain") or 0.0)
    update_mismatch_count = float(cell.get("update_mismatch_count") or 0.0)
    replayed_update_count = float(cell.get("replayed_update_count") or 0.0)
    tracker_fallbacks = float(tracker_summary.get("fallback_count") or 0.0)
    stale_count = float(tracker_summary.get("stale_sample_count") or 0.0)
    freeze_penalty = 1.0 if tracker_summary.get("freeze_reason") else 0.0
    raw_capture_penalty = 1.0 if cell.get("raw_capture_identical") else 0.0
    windowed_penalty = 1.0 if cell.get("windowed_failure_mode") else 0.0
    threshold_distance_penalty = (
        0.5 * abs(min_confidence_db - DURABILITY_TARGET_MIN_CONFIDENCE_DB)
        + 0.35 * abs(min_stability_score - DURABILITY_TARGET_MIN_STABILITY_SCORE)
    )
    anti_overfit_penalty = (
        0.5 * max(0.0, 0.2 - raw_window_sec) / 0.1
        + 0.5 * max(0.0, complex_gain - 0.75) / 0.25
    )
    return float(improvement) + (
        0.18 * absolute_rms_reduction
        + 0.06 * absolute_tone_reduction
    ) - (
        0.25 * update_mismatch_count
        + 0.10 * tracker_fallbacks
        + 0.10 * stale_count
        + 0.50 * freeze_penalty
        + 0.25 * raw_capture_penalty
        + 0.25 * windowed_penalty
        + 0.05 * raw_window_sec
        + anti_overfit_penalty
        + threshold_distance_penalty
        + 0.02 * complex_gain
        - 0.01 * replayed_update_count
    )


def _synthetic_durability_cell(cell: dict[str, Any], mode: str) -> dict[str, Any]:
    synthetic_cell = deepcopy(cell)
    tracker_summary = synthetic_cell.get("tracker_summary")
    if not isinstance(tracker_summary, dict):
        tracker_summary = {}
    else:
        tracker_summary = dict(tracker_summary)
    if mode == "baseline":
        pass
    elif mode == "stale_telemetry":
        tracker_summary["fallback_count"] = int(tracker_summary.get("fallback_count") or 0) + 2
        tracker_summary["stale_sample_count"] = int(tracker_summary.get("stale_sample_count") or 0) + 2
        tracker_summary["freeze_reason"] = "stale_telemetry"
    elif mode == "missing_telemetry":
        tracker_summary["fallback_count"] = int(tracker_summary.get("fallback_count") or 0) + 2
        tracker_summary["freeze_reason"] = "missing_telemetry"
        synthetic_cell["raw_capture_identical"] = True
    elif mode == "low_confidence":
        tracker_summary["fallback_count"] = int(tracker_summary.get("fallback_count") or 0) + 1
        tracker_summary["freeze_reason"] = "low_confidence"
    else:
        raise ValueError(f"unknown synthetic durability mode: {mode}")
    synthetic_cell["tracker_summary"] = tracker_summary
    return synthetic_cell


def score_replay_durability_cell(cell: dict[str, Any]) -> dict[str, Any]:
    mode_scores: dict[str, float] = {}
    for mode in ("baseline", "stale_telemetry", "missing_telemetry", "low_confidence"):
        mode_scores[mode] = score_replay_matrix_cell(_synthetic_durability_cell(cell, mode))
    durability_score = min(mode_scores.values()) if mode_scores else float("-inf")
    return {
        **cell,
        "durability_mode_scores": mode_scores,
        "durability_score": float(durability_score),
    }


def collect_replay_durability_matrix(matrix: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ranked = sorted((score_replay_durability_cell(cell) for cell in matrix), key=lambda cell: float(cell["durability_score"]), reverse=True)
    return ranked


def complex_tone_error_update(
    candidate: Candidate,
    raw_audio_score: dict[str, Any],
    *,
    gain: float = 0.25,
    min_amplitude: float = 0.0,
    max_amplitude: float = 0.18,
    max_update_magnitude: float = 0.01,
) -> dict[str, Any]:
    error_complex = _raw_audio_score_to_complex(raw_audio_score)
    if error_complex is None:
        raise ValueError("raw_audio_score must include tone_complex_real and tone_complex_imag")

    current_complex = complex(
        float(candidate.amplitude) * math.cos(math.radians(float(candidate.phase_deg))),
        float(candidate.amplitude) * math.sin(math.radians(float(candidate.phase_deg))),
    )
    correction_complex = -float(gain) * error_complex
    correction_magnitude = abs(correction_complex)
    if correction_magnitude > float(max_update_magnitude) and correction_magnitude > 1e-12:
        correction_complex *= float(max_update_magnitude) / correction_magnitude
    next_complex = current_complex + correction_complex
    next_amplitude = min(max(abs(next_complex), float(min_amplitude)), float(max_amplitude))
    next_phase_deg = normalize_phase_deg(float(np.degrees(np.angle(next_complex))))
    predicted_residual_complex = error_complex + correction_complex
    predicted_residual_mag = abs(predicted_residual_complex)
    predicted_residual_mag_dbfs = 20.0 * math.log10(max(predicted_residual_mag, 1e-12))
    alignment = float(np.real(np.conj(error_complex) * correction_complex))
    return {
        "candidate": candidate.__dict__,
        "gain": float(gain),
        "error_complex_real": float(np.real(error_complex)),
        "error_complex_imag": float(np.imag(error_complex)),
        "error_complex_magnitude": float(abs(error_complex)),
        "error_complex_phase_deg": float(np.degrees(np.angle(error_complex))),
        "current_complex_real": float(np.real(current_complex)),
        "current_complex_imag": float(np.imag(current_complex)),
        "current_complex_magnitude": float(abs(current_complex)),
        "current_complex_phase_deg": float(np.degrees(np.angle(current_complex))),
        "correction_complex_real": float(np.real(correction_complex)),
        "correction_complex_imag": float(np.imag(correction_complex)),
        "correction_complex_magnitude": float(abs(correction_complex)),
        "correction_complex_phase_deg": float(np.degrees(np.angle(correction_complex))) if abs(correction_complex) > 1e-12 else 0.0,
        "alignment": alignment,
        "next_candidate": {
            "frequency_hz": float(candidate.frequency_hz),
            "amplitude": float(next_amplitude),
            "phase_deg": float(next_phase_deg),
        },
        "predicted_residual_complex_real": float(np.real(predicted_residual_complex)),
        "predicted_residual_complex_imag": float(np.imag(predicted_residual_complex)),
        "predicted_residual_complex_magnitude": float(predicted_residual_mag),
        "predicted_residual_tone_mag_dbfs": float(predicted_residual_mag_dbfs),
    }


def _collect_report_raw_capture_pairs(
    run_report: dict[str, Any],
    *,
    frequency_hz: float,
    window_sec: float = 0.2,
) -> list[dict[str, Any]]:
    frequency_entry = _select_report_frequency_entry(run_report, frequency_hz)
    if frequency_entry is not None:
        baseline_trials = [trial for trial in frequency_entry.get("baseline_trials", []) if isinstance(trial, dict)]
        authority_trials = [trial for trial in frequency_entry.get("authority_trials", []) if isinstance(trial, dict)]
        best_retests = [trial for trial in frequency_entry.get("best_retests", []) if isinstance(trial, dict)]

        control_raw_capture = None
        if baseline_trials:
            control_raw_capture = baseline_trials[0].get("raw_capture")
        candidate_raw_capture = None
        best_authority_trial = frequency_entry.get("best_authority_trial")
        if isinstance(best_authority_trial, dict) and isinstance(best_authority_trial.get("raw_capture"), dict):
            candidate_raw_capture = best_authority_trial.get("raw_capture")
        elif authority_trials:
            candidate_raw_capture = authority_trials[-1].get("raw_capture")
        elif best_retests:
            candidate_raw_capture = best_retests[0].get("raw_capture")

        if isinstance(control_raw_capture, dict) and isinstance(candidate_raw_capture, dict):
            try:
                control_window = summarize_raw_capture_window(
                    control_raw_capture,
                    phase="raw_control",
                    window_index=0,
                    frequency_hz=frequency_hz,
                    window_sec=window_sec,
                )
                candidate_window = summarize_raw_capture_window(
                    candidate_raw_capture,
                    phase="raw_candidate",
                    window_index=0,
                    frequency_hz=frequency_hz,
                    window_sec=window_sec,
                )
            except FileNotFoundError:
                return []
            paired = pair_window_scores([control_window], [candidate_window])
            return [
                {
                    "frequency_hz": float(frequency_hz),
                    "control_raw_capture": control_raw_capture,
                    "candidate_raw_capture": candidate_raw_capture,
                    "control_window": control_window,
                    "candidate_window": candidate_window,
                    "paired": paired[0] if paired else None,
                    "raw_capture_identical": bool(
                        paired
                        and isinstance(paired[0].get("rms_reduction_db"), (int, float))
                        and abs(float(paired[0]["rms_reduction_db"])) < 1e-12
                        and isinstance(paired[0].get("tone_reduction_db"), (int, float))
                        and abs(float(paired[0]["tone_reduction_db"])) < 1e-12
                    ),
                    "control_candidate_identical": bool(
                        paired
                        and isinstance(paired[0].get("rms_reduction_db"), (int, float))
                        and abs(float(paired[0]["rms_reduction_db"])) < 1e-12
                        and isinstance(paired[0].get("tone_reduction_db"), (int, float))
                        and abs(float(paired[0]["tone_reduction_db"])) < 1e-12
                    ),
                }
            ]

    final_score = run_report.get("final_score")
    if isinstance(final_score, dict):
        control_score = final_score.get("local_control_score")
        if isinstance(control_score, dict):
            try:
                control_window = summarize_raw_capture_window(
                    control_score,
                    phase="raw_control",
                    window_index=0,
                    frequency_hz=frequency_hz,
                    window_sec=window_sec,
                    score_summary=control_score,
                )
                candidate_window = summarize_raw_capture_window(
                    final_score,
                    phase="raw_candidate",
                    window_index=0,
                    frequency_hz=frequency_hz,
                    window_sec=window_sec,
                    score_summary=final_score,
                )
            except FileNotFoundError:
                return []
            except ValueError:
                return []
            paired = pair_window_scores([control_window], [candidate_window])
            return [
                {
                    "frequency_hz": float(frequency_hz),
                    "control_raw_capture": control_score,
                    "candidate_raw_capture": final_score,
                    "control_window": control_window,
                    "candidate_window": candidate_window,
                    "paired": paired[0] if paired else None,
                    "raw_capture_identical": bool(
                        paired
                        and isinstance(paired[0].get("rms_reduction_db"), (int, float))
                        and abs(float(paired[0]["rms_reduction_db"])) < 1e-12
                        and isinstance(paired[0].get("tone_reduction_db"), (int, float))
                        and abs(float(paired[0]["tone_reduction_db"])) < 1e-12
                    ),
                    "control_candidate_identical": bool(
                        paired
                        and isinstance(paired[0].get("rms_reduction_db"), (int, float))
                        and abs(float(paired[0]["rms_reduction_db"])) < 1e-12
                        and isinstance(paired[0].get("tone_reduction_db"), (int, float))
                        and abs(float(paired[0]["tone_reduction_db"])) < 1e-12
                    ),
                }
            ]
    return []


def _collect_complex_tone_updates(
    run_report: dict[str, Any],
    *,
    gain: float,
    raw_capture_pairs: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    if raw_capture_pairs:
        pair = raw_capture_pairs[0]
        candidate_window = pair.get("candidate_window")
        if isinstance(candidate_window, dict):
            candidate_score = candidate_window.get("raw_audio_score")
            if isinstance(candidate_score, dict):
                candidate_payload = candidate_window.get("candidate")
                if not isinstance(candidate_payload, dict):
                    final_score = run_report.get("final_score")
                    if isinstance(final_score, dict) and isinstance(final_score.get("candidate"), dict):
                        candidate_payload = final_score.get("candidate")
                candidate = None
                if isinstance(candidate_payload, dict):
                    candidate = Candidate(
                        frequency_hz=float(candidate_payload.get("frequency_hz", 0.0)),
                        amplitude=float(candidate_payload.get("amplitude") or 0.0),
                        phase_deg=float(candidate_payload.get("phase_deg") or 0.0),
                    )
                if candidate is not None:
                    try:
                        return [complex_tone_error_update(candidate, candidate_score, gain=gain)]
                    except ValueError:
                        return []
    final_score = run_report.get("final_score")
    if not isinstance(final_score, dict):
        return []
    candidate_payload = final_score.get("candidate")
    raw_audio_score = final_score.get("raw_audio_score")
    if not isinstance(candidate_payload, dict) or not isinstance(raw_audio_score, dict):
        return []
    candidate = Candidate(
        frequency_hz=float(candidate_payload.get("frequency_hz", 0.0)),
        amplitude=float(candidate_payload.get("amplitude", 0.0)),
        phase_deg=float(candidate_payload.get("phase_deg", 0.0)),
    )
    try:
        return [complex_tone_error_update(candidate, raw_audio_score, gain=gain)]
    except ValueError:
        return []


def main() -> int:
    args = parse_args()
    run_dir = Path(args.run_dir)
    output_dir = Path(args.output_dir) if args.output_dir else run_dir / "replay"
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = run_dir / "report.json"
    samples_path = run_dir / "phone_mic_samples.jsonl"
    if not report_path.exists():
        raise FileNotFoundError(f"missing run report: {report_path}")

    run_report = load_json(report_path)
    samples = load_samples(samples_path) if samples_path.exists() else []
    phase_samples = select_phase_samples(samples, args.phase) if samples else []
    control_samples = select_phase_samples(samples, args.control_phase) if args.control_phase and samples else []

    first_candidate_payload = phase_samples[0].get("candidate") if phase_samples else None
    config = run_report.get("config") if isinstance(run_report.get("config"), dict) else {}
    source_frequency_hz = float(config.get("source_frequency_hz", config.get("source_fixture_frequency_hz", 140.0)))
    source_amplitude = float(config.get("source_amplitude", 0.0))
    source_phase_deg = 0.0
    if not isinstance(first_candidate_payload, dict):
        first_candidate_payload = {
            "frequency_hz": source_frequency_hz,
            "amplitude": source_amplitude,
            "phase_deg": source_phase_deg,
        }
    initial_candidate = Candidate(
        frequency_hz=float(first_candidate_payload.get("frequency_hz", source_frequency_hz)),
        amplitude=float(first_candidate_payload.get("amplitude", 0.0)),
        phase_deg=float(first_candidate_payload.get("phase_deg", 0.0)),
    )

    replay_summary = _replay_tracker_summary(
        run_report=run_report,
        phase_samples=phase_samples,
        control_samples=control_samples,
        initial_candidate=initial_candidate,
        source_frequency_hz=source_frequency_hz,
        phase=args.phase,
        control_phase=args.control_phase,
        window_sec=float(args.window_sec),
        raw_window_sec=float(args.raw_window_sec),
        min_confidence_db=float(args.min_confidence_db),
        min_stability_score=float(args.min_stability_score),
        complex_gain=float(args.complex_gain),
        stale_telemetry_repeat_limit=int(args.stale_telemetry_repeat_limit),
    )

    replay_report = {
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "run_dir": str(run_dir),
        "phase": args.phase,
        "control_phase": args.control_phase,
        "window_sec": float(args.window_sec),
        "sample_count": replay_summary["sample_count"],
        "control_sample_count": replay_summary["control_sample_count"],
        "window_count": replay_summary["window_count"],
        "control_window_count": replay_summary["control_window_count"],
        "initial_candidate": replay_summary["initial_candidate"],
        "recorded_update_count": replay_summary["recorded_update_count"],
        "replayed_update_count": replay_summary["replayed_update_count"],
        "update_mismatch_count": replay_summary["update_mismatch_count"],
        "windowed_pairs": replay_summary["windowed_pairs"],
        "control_candidate_identical": replay_summary["control_candidate_identical"],
        "windowed_failure_mode": replay_summary["windowed_failure_mode"],
        "raw_capture_pairs": replay_summary["raw_capture_pairs"],
        "raw_capture_identical": replay_summary["raw_capture_identical"],
        "raw_capture_failure_mode": replay_summary["raw_capture_failure_mode"],
        "complex_tone_updates": replay_summary["complex_tone_updates"],
        "control_law_variants": replay_summary["control_law_variants"],
        "best_control_law_variant": replay_summary["best_control_law_variant"],
        "final_candidate": replay_summary["final_candidate"],
        "tracker_summary": replay_summary["tracker_summary"],
        "events": replay_summary["events"],
        "perturbation_matrix": collect_replay_perturbation_matrix(
            run_report=run_report,
            phase_samples=phase_samples,
            control_samples=control_samples,
            initial_candidate=initial_candidate,
            source_frequency_hz=source_frequency_hz,
            phase=args.phase,
            control_phase=args.control_phase,
            window_sec=float(args.window_sec),
            **build_replay_search_grid(args),
        ),
        "ranked_perturbation_matrix": [],
        "artifacts": {
            "run_report": str(report_path),
            "samples": str(samples_path),
            "replay_report": str(output_dir / "replay_report.json"),
        },
    }
    ranked_matrix = sorted(
        replay_report["perturbation_matrix"],
        key=lambda cell: score_replay_matrix_cell(cell),
        reverse=True,
    )
    replay_report["ranked_perturbation_matrix"] = [
        {
            **cell,
            "durability_score": score_replay_matrix_cell(cell),
        }
        for cell in ranked_matrix
    ]
    replay_report["selected_matrix_cell"] = replay_report["ranked_perturbation_matrix"][0] if replay_report["ranked_perturbation_matrix"] else None
    replay_report["durability_matrix"] = collect_replay_durability_matrix(replay_report["ranked_perturbation_matrix"])
    replay_report["selected_durability_matrix_cell"] = (
        replay_report["durability_matrix"][0] if replay_report["durability_matrix"] else None
    )
    (output_dir / "replay_report.json").write_text(json.dumps(replay_report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(replay_report, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
