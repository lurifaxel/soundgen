from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from scipy.io import wavfile

from src.phone_noise_lab import summarize_raw_audio_window


@dataclass(frozen=True)
class SecondaryPathEstimatorSpec:
    name: str
    method: str
    band_span_hz: float | None = None
    truncate_samples: int | None = None
    taper: bool = False
    peak_phase_scale: bool = False


def normalize_phase_deg(phase_deg: float) -> float:
    return float(phase_deg % 360.0)


def signed_phase_delta_deg(reference_deg: float, actual_deg: float) -> float:
    return ((float(actual_deg) - float(reference_deg) + 180.0) % 360.0) - 180.0


def _load_probe_report(probe_report_path: Path | str) -> tuple[dict[str, Any], Path]:
    report_path = Path(probe_report_path)
    if not report_path.exists():
        raise FileNotFoundError(f"missing secondary-path report: {report_path}")
    probe_report = report_path.read_text(encoding="utf-8")
    import json

    report = json.loads(probe_report)
    if not isinstance(report, dict):
        raise ValueError(f"secondary-path report is malformed: {report_path}")
    return report, report_path.parent


def _read_ir(probe_report_path: Path | str) -> tuple[np.ndarray, dict[str, Any], dict[str, Any]]:
    report, base_dir = _load_probe_report(probe_report_path)
    secondary_path = report.get("secondary_path")
    if not isinstance(secondary_path, dict):
        raise ValueError(f"secondary-path report missing secondary_path block: {probe_report_path}")
    ir_path = str(secondary_path.get("ir_path") or secondary_path.get("ir_file") or "").strip()
    if not ir_path:
        raise ValueError(f"secondary-path report missing ir_path: {probe_report_path}")
    full_ir_path = (base_dir / ir_path).resolve()
    if not full_ir_path.exists():
        raise FileNotFoundError(f"missing secondary-path IR: {full_ir_path}")
    ir = np.asarray(np.load(full_ir_path), dtype=np.float64).reshape(-1)
    if ir.size == 0:
        raise ValueError(f"secondary-path IR is empty: {full_ir_path}")
    sample_rate = int(report.get("config", {}).get("sample_rate", secondary_path.get("sample_rate", 48000)))
    return ir, report, {"path": str(full_ir_path), "sample_rate": sample_rate, **secondary_path}


def _frequency_response(
    ir: np.ndarray,
    *,
    sample_rate: int,
    frequency_hz: float,
    band_span_hz: float | None = None,
    taper: bool = False,
    truncate_samples: int | None = None,
) -> complex:
    data = np.asarray(ir, dtype=np.float64).reshape(-1)
    if truncate_samples is not None:
        data = data[: max(1, min(int(truncate_samples), data.size))]
    if data.size == 0:
        return complex(0.0, 0.0)
    data = data - float(np.mean(data))
    if taper and data.size > 1:
        data = data * np.hanning(data.size)
    n_fft = max(4096, int(1 << (data.size - 1).bit_length()))
    fft = np.fft.rfft(data, n=n_fft)
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / float(sample_rate))
    if band_span_hz is None or band_span_hz <= 0.0:
        idx = int(np.argmin(np.abs(freqs - float(frequency_hz))))
        return complex(fft[idx])
    half_span = float(band_span_hz) / 2.0
    band_mask = (freqs >= float(frequency_hz) - half_span) & (freqs <= float(frequency_hz) + half_span)
    band_fft = fft[band_mask]
    if band_fft.size == 0:
        idx = int(np.argmin(np.abs(freqs - float(frequency_hz))))
        return complex(fft[idx])
    return complex(np.mean(band_fft))


def _complex_to_report(name: str, value: complex, reference: complex | None = None) -> dict[str, Any]:
    magnitude = abs(value)
    phase_deg = float(np.degrees(np.angle(value))) if magnitude > 1e-12 else 0.0
    result = {
        "name": name,
        "secondary_path_complex_real": float(np.real(value)),
        "secondary_path_complex_imag": float(np.imag(value)),
        "secondary_path_complex_magnitude": float(magnitude),
        "secondary_path_complex_phase_deg": float(normalize_phase_deg(phase_deg)),
    }
    if reference is not None:
        delta = value - reference
        result.update(
            {
                "reference_complex_real": float(np.real(reference)),
                "reference_complex_imag": float(np.imag(reference)),
                "reference_complex_magnitude": float(abs(reference)),
                "reference_complex_phase_deg": float(normalize_phase_deg(float(np.degrees(np.angle(reference))) if abs(reference) > 1e-12 else 0.0)),
                "residual_error_complex_real": float(np.real(delta)),
                "residual_error_complex_imag": float(np.imag(delta)),
                "residual_error_complex_magnitude": float(abs(delta)),
                "residual_error_db": float(20.0 * math.log10(max(abs(delta), 1e-12))),
                "phase_consistency_deg": float(abs(signed_phase_delta_deg(float(np.degrees(np.angle(reference))), float(np.degrees(np.angle(value)))))) if abs(reference) > 1e-12 else None,
                "magnitude_consistency_db": float(abs(20.0 * math.log10(max(magnitude, 1e-12)) - 20.0 * math.log10(max(abs(reference), 1e-12)))),
            }
        )
    return result


def collect_secondary_path_estimator_report(
    probe_report_path: Path | str,
    source_control_wav_path: Path | str,
    *,
    frequency_hz: float,
    window_sec: float = 0.2,
) -> dict[str, Any]:
    ir, probe_report, secondary_path = _read_ir(probe_report_path)
    sample_rate = int(secondary_path["sample_rate"])
    source_control_score = summarize_raw_audio_window(
        source_control_wav_path,
        frequency_hz=frequency_hz,
        duration_sec=window_sec,
    )
    source_complex = complex(
        float(source_control_score["tone_complex_real"]),
        float(source_control_score["tone_complex_imag"]),
    )
    reference = _frequency_response(ir, sample_rate=sample_rate, frequency_hz=frequency_hz)
    method_specs = [
        SecondaryPathEstimatorSpec(name="hann_taper_fft", method="fft", taper=True),
        SecondaryPathEstimatorSpec(name="truncated_256_fft", method="fft", truncate_samples=256),
        SecondaryPathEstimatorSpec(name="truncated_512_fft", method="fft", truncate_samples=512),
        SecondaryPathEstimatorSpec(name="band_mean_12hz", method="fft", band_span_hz=12.0),
        SecondaryPathEstimatorSpec(name="band_mean_24hz", method="fft", band_span_hz=24.0),
        SecondaryPathEstimatorSpec(name="peak_delay_gain", method="peak"),
    ]

    peak_index = int(secondary_path.get("peak_index", 0))
    peak_strength = float(secondary_path.get("peak_strength", 0.0) or 0.0)
    probe_amplitude = float(secondary_path.get("probe_amplitude", 0.0) or 0.0)
    peak_gain = peak_strength / max(probe_amplitude, 1e-12) if probe_amplitude > 0.0 else 0.0

    estimator_variants: list[dict[str, Any]] = []
    for spec in method_specs:
        if spec.method == "fft":
            estimate = _frequency_response(
                ir,
                sample_rate=sample_rate,
                frequency_hz=frequency_hz,
                band_span_hz=spec.band_span_hz,
                taper=spec.taper,
                truncate_samples=spec.truncate_samples,
            )
        elif spec.method == "peak":
            delay_phase_deg = -360.0 * float(frequency_hz) * (float(peak_index) / float(sample_rate))
            estimate = complex(
                peak_gain * math.cos(math.radians(delay_phase_deg)),
                peak_gain * math.sin(math.radians(delay_phase_deg)),
            )
        else:
            raise ValueError(f"unknown secondary-path estimator method: {spec.method}")

        record = _complex_to_report(spec.name, estimate, reference=reference)
        anti_complex = -source_complex / estimate if abs(estimate) > 1e-12 else 0j
        anti_amplitude = float(np.clip(abs(anti_complex), 0.0, 0.18))
        anti_phase_deg = float(normalize_phase_deg(float(np.degrees(np.angle(anti_complex)))) if abs(anti_complex) > 1e-12 else 0.0)
        anti_clamped = complex(
            anti_amplitude * math.cos(math.radians(anti_phase_deg)),
            anti_amplitude * math.sin(math.radians(anti_phase_deg)),
        )
        predicted_residual_complex = source_complex + estimate * anti_clamped
        predicted_residual_mag = abs(predicted_residual_complex)
        predicted_residual_dbfs = 20.0 * math.log10(max(predicted_residual_mag, 1e-12))
        record.update(
            {
                "source_reference_complex_real": float(np.real(source_complex)),
                "source_reference_complex_imag": float(np.imag(source_complex)),
                "source_reference_complex_magnitude": float(abs(source_complex)),
                "source_reference_complex_phase_deg": float(normalize_phase_deg(float(np.degrees(np.angle(source_complex))) if abs(source_complex) > 1e-12 else 0.0)),
                "anti_candidate": {
                    "frequency_hz": float(frequency_hz),
                    "amplitude": float(anti_amplitude),
                    "phase_deg": float(anti_phase_deg),
                },
                "predicted_residual_complex_real": float(np.real(predicted_residual_complex)),
                "predicted_residual_complex_imag": float(np.imag(predicted_residual_complex)),
                "predicted_residual_complex_magnitude": float(predicted_residual_mag),
                "predicted_residual_tone_mag_dbfs": float(predicted_residual_dbfs),
                "predicted_reduction_db": float(float(source_control_score["tone_mag_dbfs"]) - predicted_residual_dbfs),
                "confidence_db": float(secondary_path.get("confidence", 0.0) or 0.0),
                "probe_report_path": str(Path(probe_report_path)),
                "probe_ir_path": str(secondary_path.get("path") or ""),
                "probe_probe_type": secondary_path.get("probe_type"),
                "probe_peak_index": peak_index,
                "probe_peak_strength": peak_strength,
                "probe_probe_amplitude": probe_amplitude,
                "source_control_wav_path": str(source_control_wav_path),
                "source_control_tone_mag_dbfs": float(source_control_score["tone_mag_dbfs"]),
                "source_control_tone_complex_real": float(source_control_score["tone_complex_real"]),
                "source_control_tone_complex_imag": float(source_control_score["tone_complex_imag"]),
            }
        )
        estimator_variants.append(record)

    ranked = sorted(
        estimator_variants,
        key=lambda item: (
            float(item.get("residual_error_db", float("inf"))),
            float(item.get("magnitude_consistency_db", float("inf"))),
        ),
    )
    best_estimator = ranked[0] if ranked else None
    if best_estimator is None:
        raise RuntimeError("no secondary-path estimators were produced")
    return {
        "frequency_hz": float(frequency_hz),
        "window_sec": float(window_sec),
        "probe_report": str(Path(probe_report_path)),
        "probe_ir_path": str(secondary_path.get("path") or ""),
        "source_control_wav_path": str(source_control_wav_path),
        "reference_method": "full_ir_fft",
        "reference_estimate": _complex_to_report("reference", reference),
        "estimator_variants": ranked,
        "best_estimator": best_estimator,
        "direct_anti_tone_candidate": best_estimator["anti_candidate"],
        "source_control_score": source_control_score,
        "probe_summary": {
            "probe_type": secondary_path.get("probe_type"),
            "sample_rate": sample_rate,
            "probe_amplitude": probe_amplitude,
            "peak_index": peak_index,
            "peak_strength": peak_strength,
            "confidence": float(secondary_path.get("confidence", 0.0) or 0.0),
        },
    }
