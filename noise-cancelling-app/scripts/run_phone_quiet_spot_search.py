#!/usr/bin/env python3
"""Slow phone-feedback quiet-spot search using JBL source and Mac anti-noise."""

from __future__ import annotations

import argparse
import itertools
import json
import math
import subprocess
import threading
import time
import urllib.request
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import numpy as np
import sounddevice as sd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.phone_noise_lab import (
    build_mic_meter_command,
    fetch_phone_heartbeat,
    make_command_id,
    phone_mic_meter_is_ready,
    post_phone_command,
    resolve_sounddevice_output_device_spec,
    summarize_raw_audio_window,
    wait_for_phone_mic_meter_ready,
)
from src.noise_canceller import derive_path_aware_tone_seed, load_secondary_path_ir


@dataclass(frozen=True)
class Candidate:
    frequency_hz: float
    amplitude: float
    phase_deg: float


@dataclass(frozen=True)
class SourceVarianceConfig:
    mode: str = "none"
    frequency_drift_hz: float = 0.0
    frequency_drift_rate_hz: float = 0.1
    amplitude_mod_depth: float = 0.0
    amplitude_mod_rate_hz: float = 0.1
    phase_drift_deg: float = 0.0
    phase_drift_rate_hz: float = 0.1


@dataclass(frozen=True)
class ComplexStepConfig:
    gain: float = 0.75
    max_update_magnitude: float = 0.01
    relock_amplitude_decay: float = 0.95
    confidence_backoff_margin_db: float = 0.02
    tone_above_best_margin_db: float = 0.5


class ToneState:
    def __init__(self, frequency_hz: float = 80.0, amplitude: float = 0.0, phase_deg: float = 0.0) -> None:
        self.frequency_hz = frequency_hz
        self.amplitude = amplitude
        self.phase_deg = phase_deg
        self._lock = threading.Lock()

    def set(self, frequency_hz: float, amplitude: float, phase_deg: float) -> None:
        with self._lock:
            self.frequency_hz = float(frequency_hz)
            self.amplitude = float(amplitude)
            self.phase_deg = float(phase_deg)

    def snapshot(self) -> Candidate:
        with self._lock:
            return Candidate(self.frequency_hz, self.amplitude, self.phase_deg)


class ContinuousPredictiveTracker:
    def __init__(
        self,
        *,
        initial_candidate: Candidate,
        horizon_sec: float,
        amplitude_step: float,
        min_amplitude: float,
        max_amplitude: float,
        source_frequency_hz: float,
        min_confidence_db: float = 0.0,
        min_stability_score: float = 0.0,
        use_complex_step: bool = False,
        normalize_complex_step: bool = True,
        complex_step_gain: float = 0.25,
        complex_step_max_update_magnitude: float = 0.01,
        transition_blend: float = 0.35,
        relock_amplitude_decay: float = 0.95,
        confidence_backoff_margin_db: float = 0.02,
        tone_above_best_margin_db: float = 0.5,
        stale_telemetry_repeat_limit: int = 1,
    ) -> None:
        self.current_candidate = initial_candidate
        self.horizon_sec = float(horizon_sec)
        self.amplitude_step = float(amplitude_step)
        self.min_amplitude = float(min_amplitude)
        self.max_amplitude = float(max_amplitude)
        self.source_frequency_hz = float(source_frequency_hz)
        self.min_confidence_db = float(min_confidence_db)
        self.min_stability_score = float(min_stability_score)
        self.use_complex_step = bool(use_complex_step)
        self.normalize_complex_step = bool(normalize_complex_step)
        self.complex_step_gain = float(complex_step_gain)
        self.complex_step_max_update_magnitude = float(complex_step_max_update_magnitude)
        self.transition_blend = clamp(float(transition_blend), 0.0, 1.0)
        self.relock_amplitude_decay = float(relock_amplitude_decay)
        self.confidence_backoff_margin_db = float(confidence_backoff_margin_db)
        self.tone_above_best_margin_db = float(tone_above_best_margin_db)
        self.stale_telemetry_repeat_limit = max(1, int(stale_telemetry_repeat_limit))
        self.phase_bias_deg: float | None = None
        self.phase_rate_deg_per_sec: float | None = None
        self.last_phase_deg: float | None = None
        self.last_elapsed_sec: float | None = None
        self.last_tone_mag_dbfs: float | None = None
        self.best_tone_mag_dbfs: float | None = None
        self.best_candidate: Candidate = initial_candidate
        self.freeze_until_elapsed_sec: float = 0.0
        self.freeze_reason: str | None = None
        self.update_count = 0
        self.fallback_count = 0
        self.last_update_reason = "initial"
        self.last_telemetry_key: tuple[Any, Any] | None = None
        self.stale_sample_count = 0

    def _complex_step_update(
        self,
        *,
        tone_phase_deg: float,
        tone_mag_dbfs: float,
        current_candidate: Candidate,
    ) -> Candidate:
        tone_magnitude = 10.0 ** (float(tone_mag_dbfs) / 20.0)
        error_complex = complex(
            tone_magnitude * math.cos(math.radians(float(tone_phase_deg))),
            tone_magnitude * math.sin(math.radians(float(tone_phase_deg))),
        )
        current_complex = complex(
            float(current_candidate.amplitude) * math.cos(math.radians(float(current_candidate.phase_deg))),
            float(current_candidate.amplitude) * math.sin(math.radians(float(current_candidate.phase_deg))),
        )
        if self.normalize_complex_step and abs(error_complex) > 1e-12:
            correction_complex = -float(self.complex_step_gain) * 0.01 * (error_complex / abs(error_complex))
        else:
            correction_complex = -float(self.complex_step_gain) * error_complex
        correction_magnitude = abs(correction_complex)
        if correction_magnitude > float(self.complex_step_max_update_magnitude) and correction_magnitude > 1e-12:
            correction_complex *= float(self.complex_step_max_update_magnitude) / correction_magnitude
        next_complex = current_complex + correction_complex
        next_amplitude = clamp(abs(next_complex), self.min_amplitude, self.max_amplitude)
        next_phase_deg = normalize_phase_deg(float(np.degrees(np.angle(next_complex)))) if abs(next_complex) > 1e-12 else current_candidate.phase_deg
        self.last_update_reason = "complex_step"
        return Candidate(
            frequency_hz=self.source_frequency_hz,
            amplitude=float(next_amplitude),
            phase_deg=float(next_phase_deg),
        )

    def _blend_candidate_transition(self, current_candidate: Candidate, target_candidate: Candidate) -> Candidate:
        blend = float(self.transition_blend)
        if blend <= 0.0 or blend >= 1.0:
            return target_candidate
        blended_amplitude = clamp(
            float(current_candidate.amplitude) + (float(target_candidate.amplitude) - float(current_candidate.amplitude)) * blend,
            self.min_amplitude,
            self.max_amplitude,
        )
        blended_phase = normalize_phase_deg(
            float(current_candidate.phase_deg)
            + signed_phase_delta_deg(float(current_candidate.phase_deg), float(target_candidate.phase_deg)) * blend
        )
        return Candidate(
            frequency_hz=self.source_frequency_hz,
            amplitude=float(blended_amplitude),
            phase_deg=float(blended_phase),
        )

    def _target_frequency_telemetry(self, sample: dict[str, Any]) -> dict[str, Any] | None:
        target_telemetry = sample.get("target_tone_telemetry")
        if isinstance(target_telemetry, dict):
            return target_telemetry
        for telemetry_key in ("raw_low_frequency_telemetry", "low_frequency_telemetry"):
            telemetry = sample.get(telemetry_key)
            if not isinstance(telemetry, dict):
                continue
            band_levels = telemetry.get("band_levels")
            if not isinstance(band_levels, list):
                continue
            candidates = [band for band in band_levels if isinstance(band, dict)]
            if not candidates:
                continue
            closest = min(
                candidates,
                key=lambda band: abs(
                    float(numeric_or_none(band.get("frequency_hz")) or self.source_frequency_hz)
                    - self.source_frequency_hz
                ),
            )
            band_frequency = numeric_or_none(closest.get("frequency_hz"))
            band_phase = numeric_or_none(closest.get("phase_deg"))
            band_magnitude = numeric_or_none(closest.get("magnitude_dbfs"))
            if band_frequency is None or band_phase is None or band_magnitude is None:
                continue
            step_hz = numeric_or_none(telemetry.get("step_hz")) or 5.0
            if abs(float(band_frequency) - self.source_frequency_hz) <= max(1.0, float(step_hz)):
                return {
                    "frequency_hz": float(band_frequency),
                    "phase_deg": float(band_phase),
                    "magnitude_dbfs": float(band_magnitude),
                    "updated_at_ms": telemetry.get("updated_at_ms"),
                    "source": "target_band",
                }
        telemetry = sample.get("low_frequency_telemetry")
        return telemetry if isinstance(telemetry, dict) else None

    def _telemetry_freshness_key(self, sample: dict[str, Any], telemetry: dict[str, Any]) -> tuple[Any, Any] | None:
        phone_updated_utc = sample.get("phone_updated_utc")
        telemetry_updated_at_ms = telemetry.get("updated_at_ms")
        if phone_updated_utc is None and telemetry_updated_at_ms is None:
            return None
        return phone_updated_utc, telemetry_updated_at_ms

    def update(self, sample: dict[str, Any], elapsed_sec: float, current_candidate: Candidate) -> Candidate | None:
        telemetry = self._target_frequency_telemetry(sample)
        if elapsed_sec < self.freeze_until_elapsed_sec:
            self.last_update_reason = f"frozen:{self.freeze_reason or 'backoff'}"
            return None
        if not isinstance(telemetry, dict):
            self.fallback_count += 1
            self.freeze_until_elapsed_sec = max(self.freeze_until_elapsed_sec, elapsed_sec + self.horizon_sec * 0.5)
            self.freeze_reason = "missing_telemetry"
            self.last_update_reason = "missing_telemetry"
            return None
        telemetry_key = self._telemetry_freshness_key(sample, telemetry)
        if telemetry_key is not None and telemetry_key == self.last_telemetry_key:
            self.fallback_count += 1
            self.stale_sample_count += 1
            if self.stale_sample_count >= self.stale_telemetry_repeat_limit:
                self.freeze_until_elapsed_sec = max(self.freeze_until_elapsed_sec, elapsed_sec + self.horizon_sec * 0.5)
                self.freeze_reason = "stale_telemetry"
                self.last_update_reason = "stale_telemetry"
                return None
            self.last_update_reason = "stale_telemetry_retry"
        else:
            self.stale_sample_count = 0

        tone_phase = numeric_or_none(telemetry.get("phase_deg"))
        tone_mag = numeric_or_none(telemetry.get("magnitude_dbfs"))
        if tone_mag is None:
            tone_mag = numeric_or_none(sample.get("tone_mag_dbfs"))
        confidence = numeric_or_none(telemetry.get("confidence_db"))
        if confidence is None and telemetry.get("source") != "target_band":
            confidence = numeric_or_none(sample.get("tone_confidence_db"))
        stability = numeric_or_none(sample.get("tone_stability_score"))

        if tone_phase is None:
            self.fallback_count += 1
            self.freeze_until_elapsed_sec = max(self.freeze_until_elapsed_sec, elapsed_sec + self.horizon_sec * 0.5)
            self.freeze_reason = "missing_phase"
            self.last_update_reason = "missing_phase"
            return None

        if confidence is not None and confidence < self.min_confidence_db:
            self.fallback_count += 1
            self.freeze_until_elapsed_sec = max(self.freeze_until_elapsed_sec, elapsed_sec + self.horizon_sec)
            self.freeze_reason = "low_confidence"
            self.last_update_reason = "low_confidence"
            return None
        if stability is not None and stability < self.min_stability_score:
            self.fallback_count += 1
            self.freeze_until_elapsed_sec = max(self.freeze_until_elapsed_sec, elapsed_sec + self.horizon_sec)
            self.freeze_reason = "low_stability"
            self.last_update_reason = "low_stability"
            return None

        next_candidate = current_candidate
        used_complex_step = False
        if self.use_complex_step and tone_phase is not None and tone_mag is not None:
            next_candidate = self._complex_step_update(
                tone_phase_deg=float(tone_phase),
                tone_mag_dbfs=float(tone_mag),
                current_candidate=current_candidate,
            )
            used_complex_step = True
        else:
            if self.phase_bias_deg is None:
                self.phase_bias_deg = signed_phase_delta_deg(tone_phase + 180.0, current_candidate.phase_deg)

            phase_rate_deg_per_sec = 0.0
            if self.last_phase_deg is not None and self.last_elapsed_sec is not None:
                elapsed_delta = elapsed_sec - self.last_elapsed_sec
                if elapsed_delta > 1e-9:
                    phase_rate_deg_per_sec = signed_phase_delta_deg(self.last_phase_deg, tone_phase) / elapsed_delta
                    if self.phase_rate_deg_per_sec is None:
                        self.phase_rate_deg_per_sec = phase_rate_deg_per_sec
                    else:
                        self.phase_rate_deg_per_sec = 0.75 * float(self.phase_rate_deg_per_sec) + 0.25 * phase_rate_deg_per_sec
                else:
                    phase_rate_deg_per_sec = float(self.phase_rate_deg_per_sec or 0.0)
            elif self.phase_rate_deg_per_sec is not None:
                phase_rate_deg_per_sec = float(self.phase_rate_deg_per_sec)

            predicted_source_phase_deg = normalize_phase_deg(
                tone_phase + phase_rate_deg_per_sec * self.horizon_sec
            )
            next_phase_deg = normalize_phase_deg(
                predicted_source_phase_deg + 180.0 + float(self.phase_bias_deg)
            )
            next_candidate = Candidate(
                frequency_hz=self.source_frequency_hz,
                amplitude=current_candidate.amplitude,
                phase_deg=next_phase_deg,
            )
            self.last_update_reason = "phase_only"

        if confidence is not None and confidence < self.min_confidence_db + self.confidence_backoff_margin_db:
            self.freeze_until_elapsed_sec = max(self.freeze_until_elapsed_sec, elapsed_sec + self.horizon_sec * 0.5)
            self.freeze_reason = "low_confidence_backoff"

        if self.best_tone_mag_dbfs is None or (tone_mag is not None and tone_mag < self.best_tone_mag_dbfs - 1e-9):
            self.best_tone_mag_dbfs = tone_mag
            self.best_candidate = current_candidate
        elif tone_mag is not None and self.best_tone_mag_dbfs is not None and tone_mag > self.best_tone_mag_dbfs + self.tone_above_best_margin_db:
            self.freeze_until_elapsed_sec = max(self.freeze_until_elapsed_sec, elapsed_sec + self.horizon_sec)
            self.freeze_reason = "tone_above_best"
            next_candidate = Candidate(
                frequency_hz=self.best_candidate.frequency_hz,
                amplitude=clamp(
                    self.best_candidate.amplitude * self.relock_amplitude_decay,
                    self.min_amplitude,
                    self.max_amplitude,
                ),
                phase_deg=normalize_phase_deg(current_candidate.phase_deg),
            )
            self.last_update_reason = "tone_above_best_relock"
        elif used_complex_step:
            self.last_update_reason = "complex_step"
        elif tone_mag is not None and self.last_tone_mag_dbfs is not None:
            tone_delta_db = tone_mag - self.last_tone_mag_dbfs
            if tone_delta_db > 0.15:
                self.freeze_until_elapsed_sec = max(self.freeze_until_elapsed_sec, elapsed_sec + self.horizon_sec * 0.35)
                self.freeze_reason = "tone_worsened"
                self.last_update_reason = "tone_grew"
            elif tone_delta_db < -0.15:
                self.last_update_reason = "tone_fell_hold"
            else:
                self.last_update_reason = "steady_hold"

        if (
            self.transition_blend < 1.0
            and candidate_key(next_candidate) != candidate_key(current_candidate)
            and self.last_update_reason == "steady_hold"
        ):
            next_candidate = self._blend_candidate_transition(current_candidate, next_candidate)

        self.current_candidate = next_candidate
        self.last_phase_deg = tone_phase
        self.last_elapsed_sec = elapsed_sec
        self.last_tone_mag_dbfs = tone_mag
        self.last_telemetry_key = telemetry_key
        self.update_count += 1
        if candidate_key(next_candidate) == candidate_key(current_candidate):
            return None
        return next_candidate

    def summary(self) -> dict[str, Any]:
        return {
            "current_candidate": self.current_candidate.__dict__,
            "horizon_sec": self.horizon_sec,
            "amplitude_step": self.amplitude_step,
            "use_complex_step": self.use_complex_step,
            "normalize_complex_step": self.normalize_complex_step,
            "complex_step_gain": self.complex_step_gain,
            "complex_step_max_update_magnitude": self.complex_step_max_update_magnitude,
            "update_count": self.update_count,
            "fallback_count": self.fallback_count,
            "last_update_reason": self.last_update_reason,
            "phase_bias_deg": self.phase_bias_deg,
            "last_phase_deg": self.last_phase_deg,
            "last_elapsed_sec": self.last_elapsed_sec,
            "last_tone_mag_dbfs": self.last_tone_mag_dbfs,
            "best_tone_mag_dbfs": self.best_tone_mag_dbfs,
            "best_candidate": self.best_candidate.__dict__,
            "freeze_until_elapsed_sec": self.freeze_until_elapsed_sec,
            "freeze_reason": self.freeze_reason,
            "phase_rate_deg_per_sec": self.phase_rate_deg_per_sec,
            "last_telemetry_key": list(self.last_telemetry_key) if self.last_telemetry_key is not None else None,
            "stale_sample_count": self.stale_sample_count,
            "stale_telemetry_repeat_limit": self.stale_telemetry_repeat_limit,
        }


def build_continuous_predictive_tracker(
    *,
    initial_candidate: Candidate,
    horizon_sec: float,
    amplitude_step: float,
    min_amplitude: float,
    max_amplitude: float,
    source_frequency_hz: float,
    min_confidence_db: float,
    min_stability_score: float,
    complex_step_config: ComplexStepConfig,
    stale_telemetry_repeat_limit: int = 1,
) -> ContinuousPredictiveTracker:
    live_max_update_magnitude = min(
        float(complex_step_config.max_update_magnitude),
        max(0.0, float(amplitude_step)),
    )
    relock_amplitude_decay = float(getattr(complex_step_config, "relock_amplitude_decay", 0.95))
    return ContinuousPredictiveTracker(
        initial_candidate=initial_candidate,
        horizon_sec=horizon_sec,
        amplitude_step=amplitude_step,
        min_amplitude=min_amplitude,
        max_amplitude=max_amplitude,
        source_frequency_hz=source_frequency_hz,
        min_confidence_db=min_confidence_db,
        min_stability_score=min_stability_score,
        use_complex_step=True,
        normalize_complex_step=True,
        complex_step_gain=complex_step_config.gain,
        complex_step_max_update_magnitude=live_max_update_magnitude,
        transition_blend=0.35,
        relock_amplitude_decay=relock_amplitude_decay,
        stale_telemetry_repeat_limit=stale_telemetry_repeat_limit,
    )


class SineCallback:
    def __init__(
        self,
        state: ToneState,
        sample_rate: int,
        *,
        source_variance: SourceVarianceConfig | None = None,
    ) -> None:
        self.state = state
        self.sample_rate = sample_rate
        self.sample_index = 0
        self.drift_sum_hz = 0.0
        self.source_variance = source_variance or SourceVarianceConfig()

    def __call__(self, outdata: np.ndarray, frames: int, _time: Any, status: sd.CallbackFlags) -> None:
        if status:
            print(f"audio callback status: {status}", flush=True)
        candidate = self.state.snapshot()
        indices = np.arange(self.sample_index, self.sample_index + frames, dtype=np.float64)
        self.sample_index += frames
        elapsed_sec = indices / float(self.sample_rate)
        frequency_hz = np.full(frames, candidate.frequency_hz, dtype=np.float64)
        amplitude = np.full(frames, candidate.amplitude, dtype=np.float64)
        phase_rad = math.radians(candidate.phase_deg)
        if self.source_variance.mode in {"freq_drift", "both"} and self.source_variance.frequency_drift_hz != 0.0:
            frequency_hz = frequency_hz + self.source_variance.frequency_drift_hz * np.sin(
                2.0 * math.pi * self.source_variance.frequency_drift_rate_hz * elapsed_sec
            )
        if self.source_variance.mode in {"amp_mod", "both"} and self.source_variance.amplitude_mod_depth != 0.0:
            amplitude = amplitude * (
                1.0
                + self.source_variance.amplitude_mod_depth
                * np.sin(2.0 * math.pi * self.source_variance.amplitude_mod_rate_hz * elapsed_sec)
            )
            amplitude = np.clip(amplitude, 0.0, None)
        if self.source_variance.mode in {"phase_drift", "both"} and self.source_variance.phase_drift_deg != 0.0:
            phase_offset = np.deg2rad(
                self.source_variance.phase_drift_deg
                * np.sin(2.0 * math.pi * self.source_variance.phase_drift_rate_hz * elapsed_sec)
            )
        else:
            phase_offset = 0.0
        # The carrier follows the stream's absolute sample index so it stays continuous
        # across audio blocks; only the frequency drift needs integrating between calls.
        drift_hz = frequency_hz - candidate.frequency_hz
        drift_cycles_hz = self.drift_sum_hz + np.cumsum(np.concatenate(([0.0], drift_hz[:-1])))
        self.drift_sum_hz += float(np.sum(drift_hz))
        phase = (
            phase_rad
            + (2.0 * math.pi / float(self.sample_rate)) * (candidate.frequency_hz * indices + drift_cycles_hz)
            + phase_offset
        )
        signal = amplitude * np.sin(phase)
        outdata[:] = np.column_stack([signal, signal]).astype(np.float32)


def parse_float_list(value: str) -> list[float]:
    return [float(part.strip()) for part in value.split(",") if part.strip()]


def low_frequency_estimate_from_status(status: dict[str, Any]) -> dict[str, Any] | None:
    mic_meter = status.get("mic_meter")
    if not isinstance(mic_meter, dict):
        return None
    estimate = mic_meter.get("low_frequency_estimate")
    return estimate if isinstance(estimate, dict) else None


def resolve_search_frequencies(args: argparse.Namespace, status: dict[str, Any] | None = None) -> list[float]:
    raw = str(args.search_frequencies_hz).strip().lower()
    if raw != "auto":
        return parse_float_list(args.search_frequencies_hz)
    if status is None:
        raise RuntimeError("--search-frequencies-hz auto requires phone mic status after source warmup")
    estimate = low_frequency_estimate_from_status(status)
    if not estimate:
        raise RuntimeError("phone heartbeat did not include low_frequency_estimate for auto frequency search")
    frequency = numeric_or_none(estimate.get("frequency_hz"))
    confidence = numeric_or_none(estimate.get("confidence_db"))
    if frequency is None:
        raise RuntimeError(f"phone low_frequency_estimate missing frequency_hz: {estimate}")
    if confidence is not None and confidence < args.auto_frequency_min_confidence_db:
        raise RuntimeError(
            f"phone low_frequency_estimate confidence {confidence:.2f} dB is below "
            f"{args.auto_frequency_min_confidence_db:.2f} dB: {estimate}"
        )
    if args.auto_frequency_step_hz <= 0:
        raise RuntimeError("--auto-frequency-step-hz must be positive")
    low = clamp(frequency - args.auto_frequency_half_width_hz, args.min_search_frequency_hz, args.max_search_frequency_hz)
    high = clamp(frequency + args.auto_frequency_half_width_hz, args.min_search_frequency_hz, args.max_search_frequency_hz)
    count = int(math.floor((high - low) / args.auto_frequency_step_hz)) + 1
    frequencies = [low + index * args.auto_frequency_step_hz for index in range(count)]
    if not any(abs(candidate - frequency) < 1e-6 for candidate in frequencies):
        frequencies.append(frequency)
    return sorted({round(candidate, 6) for candidate in frequencies})


def normalize_phase_deg(phase_deg: float) -> float:
    return float(phase_deg % 360.0)


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def unique_candidates(candidates: list[Candidate]) -> list[Candidate]:
    seen: set[tuple[float, float, float]] = set()
    unique: list[Candidate] = []
    for candidate in candidates:
        key = (
            round(candidate.frequency_hz, 6),
            round(candidate.amplitude, 6),
            round(normalize_phase_deg(candidate.phase_deg), 6),
        )
        if key in seen:
            continue
        seen.add(key)
        unique.append(
            Candidate(
                frequency_hz=key[0],
                amplitude=key[1],
                phase_deg=key[2],
            )
        )
    return unique


def fetch_heartbeat(server_url: str, timeout_sec: float = 1.0) -> dict[str, Any]:
    return fetch_phone_heartbeat(server_url, timeout_sec=timeout_sec)


def fetch_json(url: str, timeout_sec: float = 3.0) -> dict[str, Any]:
    with urllib.request.urlopen(url, timeout=timeout_sec) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return payload if isinstance(payload, dict) else {}


def mic_rms_dbfs(status: dict[str, Any]) -> float | None:
    mic_meter = status.get("mic_meter")
    if not isinstance(mic_meter, dict) or not mic_meter.get("ok"):
        return None
    value = mic_meter.get("rms_dbfs")
    return float(value) if isinstance(value, (int, float)) else None


def low_frequency_telemetry(status: dict[str, Any]) -> dict[str, Any] | None:
    mic_meter = status.get("mic_meter")
    if not isinstance(mic_meter, dict) or not mic_meter.get("ok"):
        return None
    telemetry = mic_meter.get("low_frequency_telemetry")
    return telemetry if isinstance(telemetry, dict) else None


def target_tone_telemetry(status: dict[str, Any]) -> dict[str, Any] | None:
    mic_meter = status.get("mic_meter")
    if not isinstance(mic_meter, dict) or not mic_meter.get("ok"):
        return None
    telemetry = mic_meter.get("target_tone_telemetry")
    return telemetry if isinstance(telemetry, dict) else None


def tone_telemetry(status: dict[str, Any]) -> dict[str, Any] | None:
    telemetry = target_tone_telemetry(status)
    if telemetry is not None:
        return telemetry
    return low_frequency_telemetry(status)


def mean_dbfs(values: list[float]) -> float | None:
    return float(np.mean(values)) if values else None


def circular_mean_deg(values: list[float]) -> float | None:
    if not values:
        return None
    radians = np.deg2rad(np.asarray(values, dtype=np.float64))
    real = float(np.mean(np.cos(radians)))
    imag = float(np.mean(np.sin(radians)))
    if abs(real) < 1e-12 and abs(imag) < 1e-12:
        return None
    return normalize_phase_deg(float(np.degrees(np.arctan2(imag, real))))


def numeric_or_none(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) else None


def sanitize_capture_label(value: str) -> str:
    safe = "".join(ch if ch.isalnum() or ch in {"-", "_"} else "_" for ch in str(value).strip())
    safe = safe.strip("_")
    return safe[:48] or "raw_capture"


def build_final_hold_raw_capture_config(
    *,
    phase_label: str,
    candidate: Candidate,
    settle_sec: float,
    score_sec: float,
    poll_sec: float,
    capture_sec: float = 0.5,
) -> dict[str, Any]:
    capture_id = make_command_id("raw")
    target_duration_sec = max(float(capture_sec), 0.5)
    return {
        "enabled": True,
        "capture_id": capture_id,
        "label": sanitize_capture_label(f"{phase_label}_{int(round(candidate.frequency_hz))}hz"),
        "sample_rate": 48000,
        "target_duration_sec": target_duration_sec,
    }


def final_hold_raw_capture_wait_timeout_sec(*, settle_sec: float, hold_sec: float) -> float:
    return max(90.0, float(settle_sec) + float(hold_sec) + 20.0)


def raw_capture_artifact_paths(phone_server_run_dir: Path, raw_capture: dict[str, Any]) -> dict[str, str]:
    capture_id = str(raw_capture.get("capture_id") or "").strip()
    label = sanitize_capture_label(str(raw_capture.get("label") or "raw_capture"))
    if not capture_id:
        return {}
    capture_dir = phone_server_run_dir / "phone_raw_audio"
    return {
        "wav_path": str(capture_dir / f"{capture_id}_{label}.wav"),
        "json_path": str(capture_dir / f"{capture_id}_{label}.json"),
    }


def raw_capture_artifacts_from_status(
    phone_server_run_dir: Path,
    raw_capture: dict[str, Any],
    raw_status: dict[str, Any] | None,
) -> dict[str, str]:
    status_wav_path = str((raw_status or {}).get("wav_path") or "").strip()
    status_json_path = str((raw_status or {}).get("metadata_path") or "").strip()
    if status_wav_path and status_json_path:
        return {
            "wav_path": status_wav_path,
            "json_path": status_json_path,
        }
    derived = raw_capture_artifact_paths(phone_server_run_dir, raw_capture)
    return {
        "wav_path": status_wav_path or derived.get("wav_path", ""),
        "json_path": status_json_path or derived.get("json_path", ""),
    }


def wait_for_raw_capture_artifacts(
    server_url: str,
    phone_server_run_dir: Path,
    raw_capture: dict[str, Any],
    *,
    timeout_sec: float = 30.0,
    poll_sec: float = 0.25,
) -> dict[str, Any]:
    artifacts = raw_capture_artifact_paths(phone_server_run_dir, raw_capture)
    wav_path_value = artifacts.get("wav_path")
    json_path_value = artifacts.get("json_path")
    wav_path = Path(str(wav_path_value)) if wav_path_value else None
    json_path = Path(str(json_path_value)) if json_path_value else None
    capture_id = str(raw_capture.get("capture_id") or "").strip()
    deadline = time.monotonic() + max(0.0, float(timeout_sec))
    last_raw_capture: dict[str, Any] | None = None
    while time.monotonic() < deadline:
        status = fetch_heartbeat(server_url)
        mic_meter = status.get("mic_meter")
        raw_status = mic_meter.get("raw_audio_capture") if isinstance(mic_meter, dict) else None
        if isinstance(raw_status, dict) and raw_status.get("capture_id") == capture_id:
            last_raw_capture = raw_status
            artifacts = raw_capture_artifacts_from_status(phone_server_run_dir, raw_capture, raw_status)
            wav_path_value = artifacts.get("wav_path")
            json_path_value = artifacts.get("json_path")
            wav_path = Path(str(wav_path_value)) if wav_path_value else None
            json_path = Path(str(json_path_value)) if json_path_value else None
            artifacts_present = bool(wav_path and wav_path.exists() and json_path and json_path.exists())
            missing_artifacts = [
                name
                for name, path in (("wav_path", wav_path), ("json_path", json_path))
                if path is None or not path.exists()
            ]
            if raw_status.get("error"):
                return {
                    "status": raw_status,
                    "artifacts": artifacts,
                    "artifact_source": "heartbeat" if raw_status.get("wav_path") and raw_status.get("metadata_path") else "derived",
                    "artifacts_present": artifacts_present,
                    "missing_artifacts": missing_artifacts,
                    "timed_out": False,
                }
            if artifacts_present:
                return {
                    "status": raw_status,
                    "artifacts": artifacts,
                    "artifact_source": "heartbeat" if raw_status.get("wav_path") and raw_status.get("metadata_path") else "derived",
                    "artifacts_present": True,
                    "missing_artifacts": [],
                    "timed_out": False,
                }
        time.sleep(poll_sec)
    artifacts_present = bool(wav_path and wav_path.exists() and json_path and json_path.exists())
    missing_artifacts = [
        name
        for name, path in (("wav_path", wav_path), ("json_path", json_path))
        if path is None or not path.exists()
    ]
    return {
        "status": last_raw_capture,
        "artifacts": artifacts,
        "artifact_source": "heartbeat"
        if isinstance(last_raw_capture, dict) and last_raw_capture.get("wav_path") and last_raw_capture.get("metadata_path")
        else "derived",
        "artifacts_present": artifacts_present,
        "missing_artifacts": missing_artifacts,
        "timed_out": True,
    }


def phone_server_run_dir_from_state(server_url: str, fallback_run_dir: Path) -> Path:
    server_state = fetch_json(f"{server_url}/api/state")
    run_dir_path = server_state.get("run_dir_path") if isinstance(server_state, dict) else None
    if isinstance(run_dir_path, str) and run_dir_path.strip():
        return Path(run_dir_path)
    return Path(fallback_run_dir)


def raw_audio_score_from_capture(
    raw_capture: dict[str, Any] | None,
    *,
    frequency_hz: float,
    window_duration_sec: float = 0.2,
) -> dict[str, Any] | None:
    if not isinstance(raw_capture, dict):
        return None
    wav_path = str(raw_capture.get("wav_path") or "").strip()
    if not wav_path:
        return None
    try:
        score = summarize_raw_audio_window(
            wav_path,
            frequency_hz=frequency_hz,
            duration_sec=max(0.0, float(window_duration_sec)),
        )
    except Exception as exc:  # noqa: BLE001 - report raw-audio scoring failures without aborting the run.
        return {
            "band_source": "raw_audio",
            "wav_path": wav_path,
            "frequency_hz": float(frequency_hz),
            "sample_rate": None,
            "sample_count": None,
            "tone_bin_hz": None,
            "tone_mag_dbfs": None,
            "wideband_rms_dbfs": None,
            "tone_complex_real": None,
            "tone_complex_imag": None,
            "tone_complex_magnitude": None,
            "tone_complex_phase_deg": None,
            "window_start_sec": None,
            "window_duration_sec": None,
            "error": str(exc),
        }
    score["band_low_hz"] = raw_capture.get("band_low_hz")
    score["band_high_hz"] = raw_capture.get("band_high_hz")
    return score


def collect_phase_score(
    *,
    server_url: str,
    phase: str,
    candidate: Candidate,
    duration_sec: float,
    settle_sec: float,
    poll_sec: float,
    all_samples: list[dict[str, Any]],
    raw_capture_enabled: bool,
    phone_server_run_dir: Path | None,
    raw_capture_frequency_hz: float | None = None,
    raw_capture_label: str | None = None,
) -> dict[str, Any]:
    raw_capture: dict[str, Any] | None = None
    time.sleep(settle_sec)
    if raw_capture_enabled:
        if phone_server_run_dir is None:
            raise RuntimeError("raw capture scoring requires the phone server run directory")
        raw_capture = build_final_hold_raw_capture_config(
            phase_label=raw_capture_label or phase,
            candidate=candidate,
            settle_sec=float(settle_sec),
            score_sec=float(duration_sec),
            poll_sec=float(poll_sec),
        )
        post_phone_command(server_url, build_mic_meter_command(True, raw_capture=raw_capture))
    score = collect_score(
        server_url=server_url,
        duration_sec=float(duration_sec),
        poll_sec=float(poll_sec),
        phase=phase,
        candidate=candidate,
    )
    all_samples.extend(score.pop("samples"))
    if raw_capture is not None:
        raw_capture_wait = wait_for_raw_capture_artifacts(
            server_url,
            phone_server_run_dir,
            raw_capture,
            timeout_sec=max(90.0, float(duration_sec) + float(settle_sec) + 20.0),
        )
        score["raw_capture"] = {
            **raw_capture,
            **raw_capture_wait,
        }
        raw_capture_score = raw_audio_score_from_capture(
            {"wav_path": score["raw_capture"]["artifacts"].get("wav_path")},
            frequency_hz=float(raw_capture_frequency_hz if raw_capture_frequency_hz is not None else candidate.frequency_hz),
        )
        if raw_capture_score is not None:
            score["raw_audio_score"] = raw_capture_score
    return score


def collect_final_hold_control_score(
    *,
    args: argparse.Namespace,
    best_candidate: Candidate,
    anti_state: ToneState,
    phone_server_run_dir: Path | None,
    all_samples: list[dict[str, Any]],
) -> dict[str, Any] | None:
    final_control_sec = float(getattr(args, "final_control_sec", 0.0) or 0.0)
    if final_control_sec <= 0.0:
        return None
    anti_state.set(best_candidate.frequency_hz, 0.0, best_candidate.phase_deg)
    print("collecting separate final source-only control", flush=True)
    return collect_phase_score(
        server_url=args.server_url,
        phase="final_control",
        candidate=anti_state.snapshot(),
        duration_sec=final_control_sec,
        settle_sec=float(args.settle_sec),
        poll_sec=args.poll_sec,
        all_samples=all_samples,
        raw_capture_enabled=bool(args.final_hold_raw_capture),
        phone_server_run_dir=phone_server_run_dir,
        raw_capture_frequency_hz=best_candidate.frequency_hz,
        raw_capture_label="final_control",
    )


def score_tone_mag_dbfs(score: dict[str, Any]) -> float | None:
    raw_audio_score = score.get("raw_audio_score")
    if isinstance(raw_audio_score, dict):
        raw_tone = numeric_or_none(raw_audio_score.get("tone_mag_dbfs"))
        if raw_tone is not None:
            return raw_tone
    return numeric_or_none(score.get("tone_mag_mean_dbfs"))


def score_rms_dbfs(score: dict[str, Any]) -> float | None:
    raw_audio_score = score.get("raw_audio_score")
    if isinstance(raw_audio_score, dict):
        raw_rms = numeric_or_none(raw_audio_score.get("wideband_rms_dbfs"))
        if raw_rms is not None:
            return raw_rms
    return numeric_or_none(score.get("rms_mean_dbfs"))


def load_secondary_path_report(path: str | None) -> dict[str, Any]:
    if not path:
        return {}
    report_path = Path(path)
    if not report_path.exists():
        return {}
    try:
        with report_path.open("r", encoding="utf-8") as handle:
            report = json.load(handle)
    except Exception:
        return {}
    if isinstance(report, dict):
        secondary_path = report.get("secondary_path")
        if isinstance(secondary_path, dict):
            return secondary_path
        return report
    return {}


def load_authority_report(path: str | None) -> dict[str, Any]:
    if not path:
        return {}
    report_path = Path(path)
    if not report_path.exists():
        return {}
    try:
        with report_path.open("r", encoding="utf-8") as handle:
            report = json.load(handle)
    except Exception:
        return {}
    return report if isinstance(report, dict) else {}


def latest_run_dir(base_dir: Path) -> Path:
    candidates = [path for path in base_dir.iterdir() if path.is_dir()]
    if not candidates:
        raise FileNotFoundError(f"no run subdirectory found under {base_dir}")
    candidates.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    return candidates[0]


def load_report_pointer(base_dir: Path, pointer_name: str) -> Path | None:
    pointer_path = base_dir / pointer_name
    if not pointer_path.exists():
        return None
    try:
        pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
    except Exception:
        return None
    report_path = pointer.get("report_path")
    if not isinstance(report_path, str) or not report_path:
        return None
    candidate = Path(report_path)
    return candidate if candidate.exists() else None


def report_matches_source_device(report: dict[str, Any], source_output_device: str) -> bool:
    config = report.get("config")
    if not isinstance(config, dict):
        return False
    source_device_fields = (
        config.get("source_output_device_spec"),
        config.get("source_output_device_name"),
    )
    source_device = source_output_device.casefold()
    for field in source_device_fields:
        if isinstance(field, str) and source_device in field.casefold():
            return True
    return False


def select_cached_source_visibility_amplitude(
    *,
    source_output_device: str,
    cache_roots: list[Path],
) -> tuple[float | None, Path | None, dict[str, Any] | None]:
    seen_reports: set[Path] = set()
    candidate_reports: list[Path] = []
    for base_dir in cache_roots:
        cached_report_path = load_report_pointer(base_dir, "latest_report.json")
        if cached_report_path is not None and cached_report_path not in seen_reports:
            candidate_reports.append(cached_report_path)
            seen_reports.add(cached_report_path)
        if not base_dir.exists():
            continue
        for report_path in base_dir.rglob("report.json"):
            if report_path in seen_reports:
                continue
            if "source_visibility" not in report_path.as_posix():
                continue
            try:
                report = json.loads(report_path.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(report, dict) or not report_matches_source_device(report, source_output_device):
                continue
            candidate_reports.append(report_path)
            seen_reports.add(report_path)

    if not candidate_reports:
        return None, None, None

    candidate_reports.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    report_path = candidate_reports[0]
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except Exception:
        return None, report_path, None
    if not isinstance(report, dict):
        return None, report_path, None

    visible_amplitudes = report.get("visible_amplitudes")
    chosen_amplitude = None
    if isinstance(visible_amplitudes, list) and visible_amplitudes:
        numeric_visible = [numeric_or_none(amplitude) for amplitude in visible_amplitudes]
        numeric_visible = [amplitude for amplitude in numeric_visible if amplitude is not None]
        if numeric_visible:
            chosen_amplitude = float(min(numeric_visible))
    if chosen_amplitude is None:
        results = report.get("results") if isinstance(report.get("results"), list) else []
        visible_results = []
        for result_entry in results:
            if not isinstance(result_entry, dict):
                continue
            if result_entry.get("visible") and isinstance(result_entry.get("candidate"), dict):
                amplitude = numeric_or_none(result_entry["candidate"].get("amplitude"))
                if amplitude is not None:
                    visible_results.append(float(amplitude))
        if visible_results:
            chosen_amplitude = float(min(visible_results))

    calibration = {
        "calibration_source_amplitudes": report.get("config", {}).get("source_amplitudes") if isinstance(report.get("config"), dict) else None,
        "calibration_run_dir": str(report_path.parent),
        "calibration_report": str(report_path),
        "calibration_command": None,
        "selected_source_amplitude": chosen_amplitude,
        "seed_source": "cached_source_visibility",
    }
    if chosen_amplitude is None:
        calibration["seed_source"] = "cached_source_visibility_missing_selection"
    return chosen_amplitude, report_path, calibration


def run_source_visibility_self_calibration(
    *,
    args: argparse.Namespace,
    run_dir: Path,
) -> tuple[float | None, dict[str, Any] | None]:
    calibration_root = run_dir / "source_visibility_calibration"
    calibration_root.mkdir(parents=True, exist_ok=True)
    run_root = run_dir.parent.parent
    selected_amplitude, calibration_report_path, calibration = select_cached_source_visibility_amplitude(
        source_output_device=str(args.source_output_device),
        cache_roots=[
            calibration_root,
            run_root / "phone_source_visibility",
            run_root / "phone_quiet_spot_search",
        ],
    )
    if calibration is None or selected_amplitude is None:
        calibration = {
            "calibration_source_amplitudes": [],
            "calibration_run_dir": None,
            "calibration_report": None,
            "calibration_command": None,
            "selected_source_amplitude": None,
            "seed_source": "missing_source_visibility_cache",
        }
        print("[source-calibration] no cached visibility report found; using default source amplitude", flush=True)
        return None, calibration
    print(
        f"[source-calibration] using cached amplitude {selected_amplitude:g} from {calibration_report_path}",
        flush=True,
    )
    return selected_amplitude, calibration


def collect_score(
    *,
    server_url: str,
    duration_sec: float,
    poll_sec: float,
    phase: str,
    candidate: Candidate,
    anti_state: ToneState | None = None,
    candidate_updater: Callable[[dict[str, Any], float, Candidate], Candidate | None] | None = None,
) -> dict[str, Any]:
    started = time.monotonic()
    samples: list[dict[str, Any]] = []
    rms_values: list[float] = []
    peak_values: list[float] = []
    tone_mag_values: list[float] = []
    tone_confidence_values: list[float] = []
    tone_stability_values: list[float] = []
    tone_phase_values: list[float] = []
    tone_frequency_values: list[float] = []
    mic_meter_updated_at_ms_values: list[float] = []
    tone_telemetry_updated_at_ms_values: list[float] = []
    clipping_count = 0
    current_candidate = candidate
    while time.monotonic() - started < duration_sec:
        elapsed = time.monotonic() - started
        try:
            status = fetch_heartbeat(server_url)
            rms = mic_rms_dbfs(status)
            mic_meter = status.get("mic_meter")
            telemetry = tone_telemetry(status)
            low_frequency = low_frequency_telemetry(status)
            target_tone = target_tone_telemetry(status)
            mic_meter_updated_at_ms = numeric_or_none(mic_meter.get("updated_at_ms")) if isinstance(mic_meter, dict) else None
            tone_telemetry_updated_at_ms = numeric_or_none(telemetry.get("updated_at_ms")) if isinstance(telemetry, dict) else None
            peak = numeric_or_none(mic_meter.get("peak_dbfs")) if isinstance(mic_meter, dict) else None
            tone_mag = numeric_or_none(telemetry.get("magnitude_dbfs")) if isinstance(telemetry, dict) else None
            tone_confidence = numeric_or_none(telemetry.get("confidence_db")) if isinstance(telemetry, dict) else None
            tone_phase = numeric_or_none(telemetry.get("phase_deg")) if isinstance(telemetry, dict) else None
            tone_frequency_hz = numeric_or_none(telemetry.get("frequency_hz")) if isinstance(telemetry, dict) else None
            tone_stability = numeric_or_none(telemetry.get("stability", {}).get("stability_score")) if isinstance(telemetry, dict) and isinstance(telemetry.get("stability"), dict) else None
            clipping = bool(telemetry.get("clipping", {}).get("detected")) if isinstance(telemetry, dict) else False
            sample = {
                "phase": phase,
                "elapsed_sec": elapsed,
                "candidate": current_candidate.__dict__,
                "rms_dbfs": rms,
                "peak_dbfs": peak,
                "mic_meter": mic_meter,
                "tone_telemetry": telemetry,
                "tone_telemetry_kind": "target_tone" if target_tone is not None else "low_frequency" if low_frequency is not None else None,
                "low_frequency_telemetry": telemetry,
                "raw_low_frequency_telemetry": low_frequency,
                "target_tone_telemetry": target_tone,
                "mic_meter_updated_at_ms": mic_meter_updated_at_ms,
                "tone_telemetry_updated_at_ms": tone_telemetry_updated_at_ms,
                "tone_telemetry_frequency_hz": tone_frequency_hz,
                "tone_mag_dbfs": tone_mag,
                "tone_confidence_db": tone_confidence,
                "tone_phase_deg": tone_phase,
                "tone_stability_score": tone_stability,
                "tone_clipping": clipping,
                "phone_updated_utc": status.get("updated_utc"),
            }
            if rms is not None:
                rms_values.append(rms)
            if peak is not None:
                peak_values.append(peak)
            if tone_mag is not None:
                tone_mag_values.append(tone_mag)
            if tone_confidence is not None:
                tone_confidence_values.append(tone_confidence)
            if tone_phase is not None:
                tone_phase_values.append(tone_phase)
            if tone_frequency_hz is not None:
                tone_frequency_values.append(tone_frequency_hz)
            if tone_stability is not None:
                tone_stability_values.append(tone_stability)
            if mic_meter_updated_at_ms is not None:
                mic_meter_updated_at_ms_values.append(mic_meter_updated_at_ms)
            if tone_telemetry_updated_at_ms is not None:
                tone_telemetry_updated_at_ms_values.append(tone_telemetry_updated_at_ms)
            if clipping:
                clipping_count += 1
            if anti_state is not None and candidate_updater is not None:
                updated_candidate = candidate_updater(sample, elapsed, current_candidate)
                if updated_candidate is not None and candidate_key(updated_candidate) != candidate_key(current_candidate):
                    current_candidate = updated_candidate
                    anti_state.set(
                        current_candidate.frequency_hz,
                        current_candidate.amplitude,
                        current_candidate.phase_deg,
                    )
                    sample["updated_candidate"] = current_candidate.__dict__
        except Exception as exc:  # noqa: BLE001 - tolerate short heartbeat misses.
            sample = {
                "phase": phase,
                "elapsed_sec": elapsed,
                "candidate": current_candidate.__dict__,
                "error": str(exc),
            }
        samples.append(sample)
        time.sleep(poll_sec)
    return {
        "phase": phase,
        "candidate": current_candidate.__dict__,
        "sample_count": len(samples),
        "duration_sec": duration_sec,
        "rms_mean_dbfs": mean_dbfs(rms_values),
        "rms_min_dbfs": float(np.min(rms_values)) if rms_values else None,
        "rms_max_dbfs": float(np.max(rms_values)) if rms_values else None,
        "peak_max_dbfs": float(np.max(peak_values)) if peak_values else None,
        "tone_mag_mean_dbfs": mean_dbfs(tone_mag_values),
        "tone_mag_min_dbfs": float(np.min(tone_mag_values)) if tone_mag_values else None,
        "tone_mag_max_dbfs": float(np.max(tone_mag_values)) if tone_mag_values else None,
        "tone_confidence_mean_db": mean_dbfs(tone_confidence_values),
        "tone_phase_mean_deg": circular_mean_deg(tone_phase_values),
        "tone_stability_mean": mean_dbfs(tone_stability_values),
        "tone_telemetry_frequency_hz": tone_frequency_values[-1] if tone_frequency_values else None,
        "mic_meter_updated_at_ms": mic_meter_updated_at_ms_values[-1] if mic_meter_updated_at_ms_values else None,
        "mic_meter_updated_at_ms_unique_count": len({float(value) for value in mic_meter_updated_at_ms_values}),
        "mic_meter_updated_at_ms_span": (float(max(mic_meter_updated_at_ms_values)) - float(min(mic_meter_updated_at_ms_values))) if len(mic_meter_updated_at_ms_values) >= 2 else None,
        "tone_telemetry_updated_at_ms": tone_telemetry_updated_at_ms_values[-1] if tone_telemetry_updated_at_ms_values else None,
        "tone_telemetry_updated_at_ms_unique_count": len({float(value) for value in tone_telemetry_updated_at_ms_values}),
        "tone_telemetry_updated_at_ms_span": (float(max(tone_telemetry_updated_at_ms_values)) - float(min(tone_telemetry_updated_at_ms_values))) if len(tone_telemetry_updated_at_ms_values) >= 2 else None,
        "tone_clipping_fraction": (clipping_count / len(samples)) if samples else None,
        "samples": samples,
    }


def build_candidates(args: argparse.Namespace, status: dict[str, Any] | None = None) -> list[Candidate]:
    frequencies = resolve_search_frequencies(args, status)
    amplitudes = parse_float_list(args.search_amplitudes)
    phases = parse_float_list(args.search_phases_deg)
    return unique_candidates([
        Candidate(frequency_hz=frequency, amplitude=amplitude, phase_deg=phase)
        for frequency, amplitude, phase in itertools.product(frequencies, amplitudes, phases)
    ])


def build_calibration_seed_candidate(
    args: argparse.Namespace,
    *,
    search_frequencies: list[float],
) -> tuple[Candidate | None, dict[str, Any] | None]:
    if not args.secondary_path_ir:
        return None, None
    _, secondary_path_meta = load_secondary_path_ir(args.secondary_path_ir)
    secondary_path_meta = dict(secondary_path_meta)
    secondary_path_meta.update(load_secondary_path_report(args.secondary_path_report))

    if search_frequencies:
        seed_frequency = min(search_frequencies, key=lambda candidate: abs(candidate - args.source_frequency_hz))
    else:
        seed_frequency = float(args.source_frequency_hz)

    seed = derive_path_aware_tone_seed(
        secondary_path_meta,
        sample_rate=args.anti_sample_rate,
        frequency_hz=seed_frequency,
        default_anti_phase_deg=180.0,
        default_anti_amplitude=args.max_search_amplitude,
    )
    candidate = Candidate(
        frequency_hz=float(seed_frequency),
        amplitude=float(seed["anti_amplitude"]),
        phase_deg=float(seed["anti_phase_deg"]),
    )
    calibration = {
        "secondary_path_ir": args.secondary_path_ir,
        "secondary_path_report": args.secondary_path_report,
        "seed_candidate": candidate.__dict__,
        "seed_metadata": seed,
        "source_frequency_hz": float(args.source_frequency_hz),
        "anti_sample_rate": int(args.anti_sample_rate),
    }
    return candidate, calibration


def build_authority_seed_candidate(
    args: argparse.Namespace,
) -> tuple[Candidate | None, dict[str, Any] | None]:
    authority_report = load_authority_report(getattr(args, "authority_report", None))
    return build_authority_seed_candidate_from_report(
        args,
        authority_report,
        authority_report_path=getattr(args, "authority_report", None),
        seed_source="authority_report",
    )


def build_authority_seed_candidate_from_report(
    args: argparse.Namespace,
    authority_report: dict[str, Any],
    *,
    authority_report_path: str | None = None,
    seed_source: str = "authority_report",
) -> tuple[Candidate | None, dict[str, Any] | None]:
    frequencies = authority_report.get("frequencies")
    if not isinstance(frequencies, list) or not frequencies:
        return None, None

    target_frequency = float(args.source_frequency_hz)
    summary_candidates = [entry for entry in frequencies if isinstance(entry, dict)]
    if not summary_candidates:
        return None, None
    summary = min(
        summary_candidates,
        key=lambda entry: abs(float(entry.get("frequency_hz", target_frequency)) - target_frequency),
    )

    source_tone_mag = numeric_or_none(summary.get("source_tone_mag_dbfs"))
    source_tone_phase = numeric_or_none(summary.get("source_tone_phase_deg"))
    best_anti_tone_mag = numeric_or_none(summary.get("best_anti_tone_mag_dbfs"))
    best_anti_tone_phase = numeric_or_none(summary.get("best_anti_tone_phase_deg"))
    best_anti_amplitude = numeric_or_none(summary.get("best_anti_amplitude"))
    if (
        source_tone_mag is None
        or source_tone_phase is None
        or best_anti_tone_mag is None
        or best_anti_tone_phase is None
        or best_anti_amplitude is None
    ):
        return None, None

    config = authority_report.get("config") if isinstance(authority_report.get("config"), dict) else {}
    authority_source_amplitude = numeric_or_none(config.get("source_amplitude")) or 1.0
    target_source_amplitude = float(args.source_amplitude)
    amplitude_scale_db = 20.0 * math.log10(max(target_source_amplitude, 1e-12) / max(authority_source_amplitude, 1e-12))
    target_source_tone_mag = source_tone_mag + amplitude_scale_db
    anti_gain_db = target_source_tone_mag - best_anti_tone_mag
    seed_amplitude = float(
        np.clip(
            best_anti_amplitude * 10.0 ** (anti_gain_db / 20.0),
            float(args.min_search_amplitude),
            float(args.max_search_amplitude),
        )
    )
    seed_phase = normalize_phase_deg(source_tone_phase + 180.0 - best_anti_tone_phase)
    candidate = Candidate(
        frequency_hz=target_frequency,
        amplitude=seed_amplitude,
        phase_deg=seed_phase,
    )
    calibration = {
        "seed_candidate": candidate.__dict__,
        "seed_source": seed_source,
        "authority_report": authority_report_path,
        "authority_frequency_hz": float(summary.get("frequency_hz", target_frequency)),
        "source_tone_mag_dbfs": source_tone_mag,
        "source_tone_phase_deg": source_tone_phase,
        "best_anti_tone_mag_dbfs": best_anti_tone_mag,
        "best_anti_tone_phase_deg": best_anti_tone_phase,
        "best_anti_amplitude": best_anti_amplitude,
        "authority_source_amplitude": authority_source_amplitude,
        "target_source_amplitude": target_source_amplitude,
        "target_source_tone_mag_dbfs": target_source_tone_mag,
        "anti_gain_db": anti_gain_db,
        "estimated_relative_delay_ms": float(
            (((source_tone_phase - best_anti_tone_phase + 180.0) % 360.0) - 180.0)
            / 360.0
            / max(target_frequency, 1e-12)
            * 1000.0
        ),
    }
    return candidate, calibration


def run_authority_self_calibration(
    *,
    args: argparse.Namespace,
    run_dir: Path,
) -> tuple[Candidate | None, dict[str, Any] | None]:
    calibration_root = run_dir / "authority_calibration"
    calibration_root.mkdir(parents=True, exist_ok=True)
    calibration_script = ROOT / "scripts" / "run_phone_source_authority.py"
    calibration_cmd = [
        sys.executable,
        str(calibration_script),
        "--server-url",
        args.server_url,
        "--source-output-device",
        str(args.source_output_device),
        "--anti-output-device",
        str(args.anti_output_device),
        "--frequencies-hz",
        f"{float(args.source_frequency_hz):g}",
        "--source-amplitude",
        str(args.source_amplitude),
        "--anti-amplitudes",
        "0.03,0.06,0.09,0.12,0.18",
        "--output-dir",
        str(calibration_root),
    ]
    print("running self-calibration authority diagnostic", flush=True)
    result = subprocess.run(calibration_cmd, capture_output=True, text=True)
    if result.returncode != 0:
        if result.stdout:
            print(f"[self-calibration] stdout:\n{result.stdout}", flush=True)
        if result.stderr:
            print(f"[self-calibration] stderr:\n{result.stderr}", flush=True)
        raise subprocess.CalledProcessError(result.returncode, calibration_cmd, output=result.stdout, stderr=result.stderr)

    calibration_run_dir = latest_run_dir(calibration_root)
    calibration_report_path = calibration_run_dir / "report.json"
    if not calibration_report_path.exists():
        raise FileNotFoundError(f"missing calibration report.json in {calibration_run_dir}")
    calibration_report = load_authority_report(str(calibration_report_path))
    if not calibration_report.get("all_have_authority", False):
        raise SystemExit(
            "self-calibration failed authority gate: "
            f"{json.dumps(calibration_report, indent=2)}"
        )
    candidate, calibration = build_authority_seed_candidate_from_report(
        args,
        calibration_report,
        authority_report_path=str(calibration_report_path),
        seed_source="self_calibration",
    )
    if candidate is None or calibration is None:
        raise SystemExit(
            "self-calibration did not produce a usable seed candidate: "
            f"{json.dumps(calibration_report, indent=2)}"
        )
    calibration["calibration_run_dir"] = str(calibration_run_dir)
    calibration["calibration_report"] = str(calibration_report_path)
    calibration["calibration_command"] = calibration_cmd
    return candidate, calibration


def build_explicit_seed_candidate(args: argparse.Namespace) -> tuple[Candidate | None, dict[str, Any] | None]:
    seed_frequency = numeric_or_none(getattr(args, "seed_frequency_hz", None))
    seed_amplitude = numeric_or_none(getattr(args, "seed_amplitude", None))
    seed_phase_deg = numeric_or_none(getattr(args, "seed_phase_deg", None))
    if seed_frequency is None or seed_amplitude is None or seed_phase_deg is None:
        return None, None
    candidate = Candidate(
        frequency_hz=float(seed_frequency),
        amplitude=float(seed_amplitude),
        phase_deg=float(seed_phase_deg),
    )
    calibration = {
        "seed_candidate": candidate.__dict__,
        "seed_source": "explicit",
    }
    return candidate, calibration


def build_refinement_candidates(
    center: Candidate,
    *,
    frequency_step_hz: float,
    amplitude_step: float,
    phase_step_deg: float,
    min_frequency_hz: float,
    max_frequency_hz: float,
    min_amplitude: float,
    max_amplitude: float,
) -> list[Candidate]:
    candidates: list[Candidate] = []
    for frequency_delta, amplitude_delta, phase_delta in itertools.product((-1.0, 0.0, 1.0), repeat=3):
        frequency = clamp(
            center.frequency_hz + frequency_delta * frequency_step_hz,
            min_frequency_hz,
            max_frequency_hz,
        )
        amplitude = clamp(
            center.amplitude + amplitude_delta * amplitude_step,
            min_amplitude,
            max_amplitude,
        )
        phase = normalize_phase_deg(center.phase_deg + phase_delta * phase_step_deg)
        candidates.append(Candidate(frequency_hz=frequency, amplitude=amplitude, phase_deg=phase))
    return unique_candidates(candidates)


def candidate_from_score(score: dict[str, Any]) -> Candidate:
    return Candidate(**score["candidate"])


def should_replace_best(score: dict[str, Any], best_score: dict[str, Any] | None) -> bool:
    tone_reduction = numeric_or_none(score.get("tone_reduction_db"))
    best_tone_reduction = numeric_or_none(best_score.get("tone_reduction_db")) if best_score is not None else None
    if tone_reduction is not None and best_tone_reduction is not None:
        if tone_reduction > best_tone_reduction + 1e-9:
            return True
        if tone_reduction < best_tone_reduction - 1e-9:
            return False
    elif tone_reduction is not None:
        return best_score is None
    reduction = numeric_or_none(score.get("reduction_db"))
    if reduction is None:
        return False
    best_reduction = numeric_or_none(best_score.get("reduction_db")) if best_score is not None else None
    if best_score is None or best_reduction is None:
        return True
    if reduction > best_reduction + 1e-9:
        return True
    if reduction < best_reduction - 1e-9:
        return False
    priority = numeric_or_none(score.get("priority_score"))
    best_priority = numeric_or_none(best_score.get("priority_score"))
    if priority is not None and best_priority is not None:
        if priority > best_priority + 1e-9:
            return True
        if priority < best_priority - 1e-9:
            return False
    elif priority is not None:
        return True
    candidate = score.get("candidate") if isinstance(score.get("candidate"), dict) else None
    best_candidate = best_score.get("candidate") if isinstance(best_score, dict) and isinstance(best_score.get("candidate"), dict) else None
    candidate_amplitude = numeric_or_none(candidate.get("amplitude")) if isinstance(candidate, dict) else None
    best_candidate_amplitude = numeric_or_none(best_candidate.get("amplitude")) if isinstance(best_candidate, dict) else None
    if candidate_amplitude is not None and best_candidate_amplitude is not None:
        if candidate_amplitude < best_candidate_amplitude - 1e-9:
            return True
        if candidate_amplitude > best_candidate_amplitude + 1e-9:
            return False
    return False


def candidate_key(candidate: Candidate) -> tuple[float, float, float]:
    return (
        round(candidate.frequency_hz, 6),
        round(candidate.amplitude, 6),
        round(normalize_phase_deg(candidate.phase_deg), 6),
    )


def signed_phase_delta_deg(current_phase_deg: float, target_phase_deg: float) -> float:
    return ((float(target_phase_deg) - float(current_phase_deg) + 180.0) % 360.0) - 180.0


def objective_score(score: dict[str, Any]) -> float | None:
    for key in ("priority_score", "tone_reduction_db", "reduction_db"):
        value = numeric_or_none(score.get(key))
        if value is not None:
            return value
    return None


def top_unique_scores(scores: list[dict[str, Any]], count: int) -> list[dict[str, Any]]:
    ranked = sorted(
        [score for score in scores if score.get("tone_reduction_db") is not None or score.get("reduction_db") is not None],
        key=lambda score: (
            float(score["tone_reduction_db"]) if score.get("tone_reduction_db") is not None else float(score.get("reduction_db", float("-inf"))),
            float(score["reduction_db"]) if score.get("reduction_db") is not None else float("-inf"),
            float(score["priority_score"]) if score.get("priority_score") is not None else float("-inf"),
            -float(score["candidate"]["amplitude"]) if isinstance(score.get("candidate"), dict) and isinstance(score["candidate"].get("amplitude"), (int, float)) else float("-inf"),
        ),
        reverse=True,
    )
    selected: list[dict[str, Any]] = []
    seen: set[tuple[float, float, float]] = set()
    for score in ranked:
        key = candidate_key(candidate_from_score(score))
        if key in seen:
            continue
        seen.add(key)
        selected.append(score)
        if len(selected) >= count:
            break
    return selected


def summarize_confirmation(candidate: Candidate, scores: list[dict[str, Any]]) -> dict[str, Any]:
    reductions = [
        float(score["reduction_db"])
        for score in scores
        if isinstance(score.get("reduction_db"), (int, float))
    ]
    tone_reductions = [
        float(score["tone_reduction_db"])
        for score in scores
        if isinstance(score.get("tone_reduction_db"), (int, float))
    ]
    priorities = [
        float(score["priority_score"])
        for score in scores
        if isinstance(score.get("priority_score"), (int, float))
    ]
    rms_values = [
        float(score["rms_mean_dbfs"])
        for score in scores
        if isinstance(score.get("rms_mean_dbfs"), (int, float))
    ]
    return {
        "candidate": candidate.__dict__,
        "repeat_count": len(scores),
        "valid_reduction_count": len(reductions),
        "reduction_mean_db": float(np.mean(reductions)) if reductions else None,
        "reduction_min_db": float(np.min(reductions)) if reductions else None,
        "reduction_max_db": float(np.max(reductions)) if reductions else None,
        "tone_reduction_mean_db": float(np.mean(tone_reductions)) if tone_reductions else None,
        "tone_reduction_min_db": float(np.min(tone_reductions)) if tone_reductions else None,
        "tone_reduction_max_db": float(np.max(tone_reductions)) if tone_reductions else None,
        "priority_mean": float(np.mean(priorities)) if priorities else None,
        "score_mean": float(np.mean(reductions)) if reductions else None,
        "rms_mean_dbfs": float(np.mean(rms_values)) if rms_values else None,
        "scores": scores,
    }


def evaluate_success_gate(
    final_score: dict[str, Any] | None,
    *,
    target_reduction_db: float,
    required_duration_sec: float,
    max_instant_worsening_db: float,
    max_peak_dbfs: float,
) -> dict[str, Any]:
    if final_score is None:
        return {
            "ok": False,
            "reason": "missing final score",
            "failed_checks": ["final_score"],
        }
    control = final_score.get("local_control_score")
    tone_reduction = numeric_or_none(final_score.get("tone_reduction_db"))
    reduction = tone_reduction if tone_reduction is not None else numeric_or_none(final_score.get("reduction_db"))
    duration = numeric_or_none(final_score.get("duration_sec"))
    candidate_rms_max = numeric_or_none(final_score.get("rms_max_dbfs"))
    candidate_peak_max = numeric_or_none(final_score.get("peak_max_dbfs"))
    control_rms_max = numeric_or_none(control.get("rms_max_dbfs")) if isinstance(control, dict) else None
    control_sample_count = numeric_or_none(control.get("sample_count")) if isinstance(control, dict) else None
    control_missing = control_sample_count == 0

    reduction_ok = reduction is not None and reduction >= target_reduction_db
    duration_ok = duration is not None and duration >= required_duration_sec
    instant_worsening_ok = (
        candidate_rms_max is not None
        and control_rms_max is not None
        and candidate_rms_max <= control_rms_max + max_instant_worsening_db
    )
    peak_ok = candidate_peak_max is None or candidate_peak_max <= max_peak_dbfs
    ok = bool(reduction_ok and duration_ok and instant_worsening_ok and peak_ok and not control_missing)

    failed_checks = [
        name
        for name, passed in (
            ("reduction", reduction_ok),
            ("duration", duration_ok),
            ("instant_worsening", instant_worsening_ok),
            ("peak", peak_ok),
        )
        if not passed
    ]
    if control_missing:
        failed_checks.insert(0, "control_capture")

    reason: str | None = None
    if control_missing:
        reason = "missing final control capture"
    elif not ok:
        reason = "success gate failed"
    return {
        "ok": ok,
        "failed_checks": failed_checks,
        "reason": reason,
        "target_reduction_db": target_reduction_db,
        "required_duration_sec": required_duration_sec,
        "max_instant_worsening_db": max_instant_worsening_db,
        "max_peak_dbfs": max_peak_dbfs,
        "reduction_db": reduction,
        "tone_reduction_db": tone_reduction,
        "duration_sec": duration,
        "candidate_rms_max_dbfs": candidate_rms_max,
        "control_rms_max_dbfs": control_rms_max,
        "candidate_peak_max_dbfs": candidate_peak_max,
    }


def combine_hold_segments(segments: list[dict[str, Any]]) -> dict[str, Any]:
    if not segments:
        return {}
    total_duration = sum(float(segment["duration_sec"]) for segment in segments)
    if total_duration <= 0:
        total_duration = float(len(segments))
    def weighted_mean(path: tuple[str, ...]) -> float | None:
        total = 0.0
        weight = 0.0
        for segment in segments:
            value: Any = segment
            for key in path:
                if not isinstance(value, dict):
                    value = None
                    break
                value = value.get(key)
            numeric_value = numeric_or_none(value)
            if numeric_value is None:
                continue
            duration = float(segment["duration_sec"])
            total += numeric_value * duration
            weight += duration
        return total / weight if weight > 0 else None

    def numeric_values(path: tuple[str, ...]) -> list[float]:
        values: list[float] = []
        for segment in segments:
            value: Any = segment
            for key in path:
                if not isinstance(value, dict):
                    value = None
                    break
                value = value.get(key)
            numeric_value = numeric_or_none(value)
            if numeric_value is not None:
                values.append(numeric_value)
        return values

    candidate_rms_mean = weighted_mean(("candidate", "rms_mean_dbfs"))
    control_rms_mean = weighted_mean(("control", "rms_mean_dbfs"))
    candidate_tone_mean = weighted_mean(("candidate", "tone_mag_mean_dbfs"))
    control_tone_mean = weighted_mean(("control", "tone_mag_mean_dbfs"))
    candidate_rms_max_values = numeric_values(("candidate", "rms_max_dbfs"))
    control_rms_max_values = numeric_values(("control", "rms_max_dbfs"))
    candidate_rms_min_values = numeric_values(("candidate", "rms_min_dbfs"))
    control_rms_min_values = numeric_values(("control", "rms_min_dbfs"))
    candidate_peak_max_values = numeric_values(("candidate", "peak_max_dbfs"))
    control_peak_max_values = numeric_values(("control", "peak_max_dbfs"))
    candidate_tone_min_values = numeric_values(("candidate", "tone_mag_min_dbfs"))
    control_tone_min_values = numeric_values(("control", "tone_mag_min_dbfs"))
    control_tone_max_values = numeric_values(("control", "tone_mag_max_dbfs"))
    candidate_tone_max_values = numeric_values(("candidate", "tone_mag_max_dbfs"))
    candidate_rms_max = max(candidate_rms_max_values) if candidate_rms_max_values else None
    control_rms_max = max(control_rms_max_values) if control_rms_max_values else None
    candidate_rms_min = min(candidate_rms_min_values) if candidate_rms_min_values else None
    control_rms_min = min(control_rms_min_values) if control_rms_min_values else None
    candidate_peak_max = max(candidate_peak_max_values) if candidate_peak_max_values else None
    control_peak_max = max(control_peak_max_values) if control_peak_max_values else None
    candidate_tone_min = min(candidate_tone_min_values) if candidate_tone_min_values else None
    control_tone_min = min(control_tone_min_values) if control_tone_min_values else None
    control_tone_max = max(control_tone_max_values) if control_tone_max_values else None
    candidate_tone_max = max(candidate_tone_max_values) if candidate_tone_max_values else None
    def segment_payload(segment: dict[str, Any], key: str) -> dict[str, Any]:
        value = segment.get(key)
        return value if isinstance(value, dict) else {}

    last_candidate = segment_payload(segments[-1], "candidate")
    last_control = segment_payload(segments[-1], "control") or last_candidate
    return {
        "phase": "final_hold",
        "candidate": last_candidate.get("candidate"),
        "sample_count": sum(int(segment_payload(segment, "candidate").get("sample_count", 0) or 0) for segment in segments),
        "duration_sec": total_duration,
        "rms_mean_dbfs": candidate_rms_mean,
        "rms_min_dbfs": candidate_rms_min,
        "rms_max_dbfs": candidate_rms_max,
        "peak_max_dbfs": candidate_peak_max,
        "tone_mag_mean_dbfs": candidate_tone_mean,
        "tone_mag_min_dbfs": candidate_tone_min,
        "tone_mag_max_dbfs": candidate_tone_max,
        "tone_confidence_mean_db": float(np.mean([
            float(segment_payload(segment, "candidate").get("tone_confidence_mean_db"))
            for segment in segments
            if segment_payload(segment, "candidate").get("tone_confidence_mean_db") is not None
        ])) if any(segment_payload(segment, "candidate").get("tone_confidence_mean_db") is not None for segment in segments) else None,
        "tone_stability_mean": float(np.mean([
            float(segment_payload(segment, "candidate").get("tone_stability_mean"))
            for segment in segments
            if segment_payload(segment, "candidate").get("tone_stability_mean") is not None
        ])) if any(segment_payload(segment, "candidate").get("tone_stability_mean") is not None for segment in segments) else None,
        "tone_clipping_fraction": float(np.mean([
            float(segment_payload(segment, "candidate").get("tone_clipping_fraction"))
            for segment in segments
            if segment_payload(segment, "candidate").get("tone_clipping_fraction") is not None
        ])) if any(segment_payload(segment, "candidate").get("tone_clipping_fraction") is not None for segment in segments) else None,
        "local_control_score": {
            "phase": "final_control",
            "candidate": last_control.get("candidate"),
            "sample_count": sum(int(segment_payload(segment, "control").get("sample_count", 0) or 0) for segment in segments),
            "duration_sec": total_duration,
            "rms_mean_dbfs": control_rms_mean,
            "rms_min_dbfs": control_rms_min,
            "rms_max_dbfs": control_rms_max,
            "peak_max_dbfs": control_peak_max,
            "tone_mag_mean_dbfs": control_tone_mean,
            "tone_mag_min_dbfs": control_tone_min,
            "tone_mag_max_dbfs": control_tone_max,
            "tone_confidence_mean_db": float(np.mean([
                float(segment_payload(segment, "control").get("tone_confidence_mean_db"))
                for segment in segments
                if segment_payload(segment, "control").get("tone_confidence_mean_db") is not None
            ])) if any(segment_payload(segment, "control").get("tone_confidence_mean_db") is not None for segment in segments) else None,
            "tone_stability_mean": float(np.mean([
                float(segment_payload(segment, "control").get("tone_stability_mean"))
                for segment in segments
                if segment_payload(segment, "control").get("tone_stability_mean") is not None
            ])) if any(segment_payload(segment, "control").get("tone_stability_mean") is not None for segment in segments) else None,
            "tone_clipping_fraction": float(np.mean([
                float(segment_payload(segment, "control").get("tone_clipping_fraction"))
                for segment in segments
                if segment_payload(segment, "control").get("tone_clipping_fraction") is not None
            ])) if any(segment_payload(segment, "control").get("tone_clipping_fraction") is not None for segment in segments) else None,
        },
        "reduction_db": control_rms_mean - candidate_rms_mean if control_rms_mean is not None and candidate_rms_mean is not None else None,
        "tone_reduction_db": control_tone_mean - candidate_tone_mean if control_tone_mean is not None and candidate_tone_mean is not None else None,
        "segment_count": len(segments),
        "segment_summary": segments,
    }


def attach_separate_final_control_score(
    final_score: dict[str, Any],
    control_score: dict[str, Any] | None,
) -> dict[str, Any]:
    if not isinstance(final_score, dict) or not isinstance(control_score, dict):
        return final_score
    updated = dict(final_score)
    updated["local_control_score"] = control_score
    control_rms_mean = score_rms_dbfs(control_score)
    candidate_rms_mean = score_rms_dbfs(updated)
    control_tone_mean = score_tone_mag_dbfs(control_score)
    candidate_tone_mean = score_tone_mag_dbfs(updated)
    if isinstance(control_rms_mean, (int, float)) and isinstance(candidate_rms_mean, (int, float)):
        updated["reduction_db"] = float(control_rms_mean) - float(candidate_rms_mean)
    if isinstance(control_tone_mean, (int, float)) and isinstance(candidate_tone_mean, (int, float)):
        updated["tone_reduction_db"] = float(control_tone_mean) - float(candidate_tone_mean)
    if isinstance(updated.get("tone_reduction_db"), (int, float)) and isinstance(updated.get("reduction_db"), (int, float)):
        updated["priority_score"] = updated["tone_reduction_db"]
    return updated


def score_candidate(
    *,
    candidate: Candidate,
    anti_state: ToneState,
    server_url: str,
    settle_sec: float,
    score_sec: float,
    poll_sec: float,
    baseline_rms: float | None,
    baseline_tone_mag: float | None,
    interleave_control: bool,
    all_samples: list[dict[str, Any]],
    phase_prefix: str,
    raw_capture_enabled: bool = False,
    phone_server_run_dir: Path | None = None,
) -> dict[str, Any]:
    local_control_score = None
    if interleave_control:
        anti_state.set(candidate.frequency_hz, 0.0, candidate.phase_deg)
        print(f"{phase_prefix} local source-only control", flush=True)
        local_control_score = collect_phase_score(
            server_url=server_url,
            phase=f"{phase_prefix}_control",
            candidate=anti_state.snapshot(),
            duration_sec=score_sec,
            settle_sec=settle_sec,
            poll_sec=poll_sec,
            all_samples=all_samples,
            raw_capture_enabled=raw_capture_enabled,
            phone_server_run_dir=phone_server_run_dir,
            raw_capture_frequency_hz=candidate.frequency_hz,
            raw_capture_label=f"{phase_prefix}_control",
        )

    anti_state.set(candidate.frequency_hz, candidate.amplitude, candidate.phase_deg)
    print(f"{phase_prefix} {candidate}", flush=True)
    score = collect_phase_score(
        server_url=server_url,
        phase=phase_prefix,
        candidate=candidate,
        duration_sec=score_sec,
        settle_sec=settle_sec,
        poll_sec=poll_sec,
        all_samples=all_samples,
        raw_capture_enabled=raw_capture_enabled,
        phone_server_run_dir=phone_server_run_dir,
        raw_capture_frequency_hz=candidate.frequency_hz,
        raw_capture_label=phase_prefix,
    )
    control_rms = score_rms_dbfs(local_control_score) if local_control_score is not None else baseline_rms
    score["local_control_score"] = local_control_score
    candidate_rms = score_rms_dbfs(score)
    if isinstance(control_rms, (int, float)) and isinstance(candidate_rms, (int, float)):
        score["reduction_db"] = control_rms - candidate_rms
    else:
        score["reduction_db"] = None
    control_tone_mag = score_tone_mag_dbfs(local_control_score) if local_control_score is not None else baseline_tone_mag
    candidate_tone_mag = score_tone_mag_dbfs(score)
    if isinstance(control_tone_mag, (int, float)) and isinstance(candidate_tone_mag, (int, float)):
        score["tone_reduction_db"] = control_tone_mag - candidate_tone_mag
    else:
        score["tone_reduction_db"] = None
    telemetry = {
        "tone_mag_mean_dbfs": score.get("tone_mag_mean_dbfs"),
        "tone_confidence_mean_db": score.get("tone_confidence_mean_db"),
        "tone_phase_mean_deg": score.get("tone_phase_mean_deg"),
        "tone_stability_mean": score.get("tone_stability_mean"),
        "tone_clipping_fraction": score.get("tone_clipping_fraction"),
    }
    score["phone_telemetry"] = telemetry
    priority_score = score["tone_reduction_db"] if score["tone_reduction_db"] is not None else score["reduction_db"]
    has_raw_audio_score = isinstance(score.get("raw_audio_score"), dict)
    if isinstance(priority_score, (int, float)) and not has_raw_audio_score:
        stability = numeric_or_none(score.get("tone_stability_mean"))
        confidence = numeric_or_none(score.get("tone_confidence_mean_db"))
        clipping_fraction = numeric_or_none(score.get("tone_clipping_fraction"))
        if stability is not None:
            priority_score -= max(0.0, 0.5 - stability) * 2.0
        if confidence is not None:
            priority_score += min(confidence, 4.0) * 0.1
        if clipping_fraction is not None:
            priority_score -= clipping_fraction * 4.0
    score["priority_score"] = priority_score
    print(f"  rms={score['rms_mean_dbfs']} reduction={score['reduction_db']} dB", flush=True)
    print(
        f"  tone_mag={score['tone_mag_mean_dbfs']} tone_reduction={score['tone_reduction_db']} "
        f"priority={score['priority_score']}",
        flush=True,
    )
    return score


def run_spsa_search(
    *,
    center: Candidate,
    spsa_rounds: int,
    amplitude_step: float,
    phase_step_deg: float,
    move_fraction: float,
    amplitude_decay: float,
    phase_decay: float,
    min_frequency_hz: float,
    max_frequency_hz: float,
    min_amplitude: float,
    max_amplitude: float,
    anti_state: ToneState,
    server_url: str,
    settle_sec: float,
    score_sec: float,
    poll_sec: float,
    baseline_rms: float | None,
    baseline_tone_mag: float | None,
    interleave_control: bool,
    all_samples: list[dict[str, Any]],
    phase_prefix: str,
    rng: np.random.Generator,
    raw_capture_enabled: bool = False,
    phone_server_run_dir: Path | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any] | None, Candidate]:
    round_summaries: list[dict[str, Any]] = []
    best_score: dict[str, Any] | None = None
    current = center
    current_amp_step = float(amplitude_step)
    current_phase_step = float(phase_step_deg)

    for round_index in range(1, spsa_rounds + 1):
        amp_sign = 1.0 if rng.integers(0, 2) == 0 else -1.0
        phase_sign = 1.0 if rng.integers(0, 2) == 0 else -1.0
        plus_candidate = Candidate(
            frequency_hz=clamp(current.frequency_hz, min_frequency_hz, max_frequency_hz),
            amplitude=clamp(current.amplitude + current_amp_step * amp_sign, min_amplitude, max_amplitude),
            phase_deg=normalize_phase_deg(current.phase_deg + current_phase_step * phase_sign),
        )
        minus_candidate = Candidate(
            frequency_hz=clamp(current.frequency_hz, min_frequency_hz, max_frequency_hz),
            amplitude=clamp(current.amplitude - current_amp_step * amp_sign, min_amplitude, max_amplitude),
            phase_deg=normalize_phase_deg(current.phase_deg - current_phase_step * phase_sign),
        )
        print(
            f"spsa round {round_index}/{spsa_rounds} centered on {current} "
            f"with perturbations amp={current_amp_step:.4f}, phase={current_phase_step:.1f} deg",
            flush=True,
        )
        plus_score = score_candidate(
            candidate=plus_candidate,
            anti_state=anti_state,
            server_url=server_url,
            settle_sec=settle_sec,
            score_sec=score_sec,
            poll_sec=poll_sec,
            baseline_rms=baseline_rms,
            baseline_tone_mag=baseline_tone_mag,
            interleave_control=interleave_control,
            all_samples=all_samples,
            phase_prefix=f"{phase_prefix}_{round_index:02d}_plus",
            raw_capture_enabled=raw_capture_enabled,
            phone_server_run_dir=phone_server_run_dir,
        )
        minus_score = score_candidate(
            candidate=minus_candidate,
            anti_state=anti_state,
            server_url=server_url,
            settle_sec=settle_sec,
            score_sec=score_sec,
            poll_sec=poll_sec,
            baseline_rms=baseline_rms,
            baseline_tone_mag=baseline_tone_mag,
            interleave_control=interleave_control,
            all_samples=all_samples,
            phase_prefix=f"{phase_prefix}_{round_index:02d}_minus",
            raw_capture_enabled=raw_capture_enabled,
            phone_server_run_dir=phone_server_run_dir,
        )
        amp_gradient = None
        phase_gradient = None
        plus_objective = objective_score(plus_score)
        minus_objective = objective_score(minus_score)
        if plus_objective is not None and minus_objective is not None:
            amp_delta = plus_candidate.amplitude - minus_candidate.amplitude
            phase_delta = signed_phase_delta_deg(minus_candidate.phase_deg, plus_candidate.phase_deg)
            if abs(amp_delta) > 1e-9:
                amp_gradient = (plus_objective - minus_objective) / amp_delta
            if abs(phase_delta) > 1e-9:
                phase_gradient = (plus_objective - minus_objective) / phase_delta
        for score in (plus_score, minus_score):
            if should_replace_best(score, best_score):
                best_score = score
        chosen_amp = current.amplitude
        chosen_phase = current.phase_deg
        if amp_gradient is not None:
            chosen_amp = clamp(
                current.amplitude + (current_amp_step * move_fraction if amp_gradient >= 0.0 else -current_amp_step * move_fraction),
                min_amplitude,
                max_amplitude,
            )
        if phase_gradient is not None:
            chosen_phase = normalize_phase_deg(
                current.phase_deg + (current_phase_step * move_fraction if phase_gradient >= 0.0 else -current_phase_step * move_fraction)
            )
        current = Candidate(
            frequency_hz=clamp(current.frequency_hz, min_frequency_hz, max_frequency_hz),
            amplitude=chosen_amp,
            phase_deg=chosen_phase,
        )
        round_summaries.append(
            {
                "round": round_index,
                "center": center.__dict__ if round_index == 1 else round_summaries[-1]["next_center"],
                "plus_candidate": plus_candidate.__dict__,
                "plus_score": plus_score,
                "minus_candidate": minus_candidate.__dict__,
                "minus_score": minus_score,
                "amp_gradient": amp_gradient,
                "phase_gradient": phase_gradient,
                "next_center": current.__dict__,
                "current_amp_step": current_amp_step,
                "current_phase_step_deg": current_phase_step,
            }
        )
        current_amp_step *= amplitude_decay
        current_phase_step *= phase_decay

    final_center_score = score_candidate(
        candidate=current,
        anti_state=anti_state,
        server_url=server_url,
        settle_sec=settle_sec,
        score_sec=score_sec,
        poll_sec=poll_sec,
        baseline_rms=baseline_rms,
        baseline_tone_mag=baseline_tone_mag,
        interleave_control=interleave_control,
        all_samples=all_samples,
        phase_prefix=f"{phase_prefix}_final_center",
        raw_capture_enabled=raw_capture_enabled,
        phone_server_run_dir=phone_server_run_dir,
    )
    if should_replace_best(final_center_score, best_score):
        best_score = final_center_score
    round_summaries.append(
        {
            "round": spsa_rounds + 1,
            "center": current.__dict__,
            "final_center_score": final_center_score,
            "note": "final center evaluation after SPSA iterations",
        }
    )
    return round_summaries, best_score, current


def run(args: argparse.Namespace) -> dict[str, Any]:
    complex_step_config = ComplexStepConfig(gain=float(args.final_hold_predictive_complex_gain))
    started_at = datetime.now(timezone.utc)
    run_dir = Path(args.output_dir) / f"{started_at.strftime('%Y%m%d-%H%M%S')}_phone_quiet_spot_search"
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

    post_phone_command(args.server_url, build_mic_meter_command(True))
    initial_status = wait_for_phone_mic_meter_ready(args.server_url, require_fresh=True)
    if initial_status.get("screen") != "phone-noise-source":
        raise RuntimeError(f"phone is not on expected app screen: {initial_status}")
    if not phone_mic_meter_is_ready(initial_status):
        raise RuntimeError(f"phone mic meter is not ready: {initial_status}")
    phone_server_run_dir = phone_server_run_dir_from_state(args.server_url, run_dir)

    selected_source_amplitude = float(args.source_amplitude)
    source_visibility_calibration: dict[str, Any] | None = None
    if not args.skip_source_calibration:
        selected_source_amplitude, source_visibility_calibration = run_source_visibility_self_calibration(
            args=args,
            run_dir=run_dir,
        )
        if selected_source_amplitude is None:
            raise SystemExit(
                "self-calibration did not find a visible source amplitude; "
                f"adjust the source level or placement and rerun: {json.dumps(source_visibility_calibration, indent=2)}"
            )
        args.source_amplitude = float(selected_source_amplitude)

    source_state = ToneState(args.source_frequency_hz, args.source_amplitude, 0.0)
    anti_state = ToneState(args.initial_anti_frequency_hz, 0.0, 0.0)
    source_variance = SourceVarianceConfig(
        mode=args.source_variance_mode,
        frequency_drift_hz=args.source_frequency_drift_hz,
        frequency_drift_rate_hz=args.source_frequency_drift_rate_hz,
        amplitude_mod_depth=args.source_amplitude_mod_depth,
        amplitude_mod_rate_hz=args.source_amplitude_mod_rate_hz,
        phase_drift_deg=args.source_phase_drift_deg,
        phase_drift_rate_hz=args.source_phase_drift_rate_hz,
    )

    config = {
        "started_utc": started_at.isoformat(),
        "server_url": args.server_url,
        "source_output_device": source_device_index,
        "source_output_device_spec": str(args.source_output_device),
        "source_output_device_name": source_device_name,
        "anti_output_device": anti_device_index,
        "anti_output_device_spec": str(args.anti_output_device),
        "anti_output_device_name": anti_device_name,
        "same_output_device": source_device_index == anti_device_index,
        "source_fixture_frequency_hz": args.source_frequency_hz,
        "source_amplitude": args.source_amplitude,
        "requested_source_amplitude": selected_source_amplitude,
        "calibration_source_amplitudes": parse_float_list(args.calibration_source_amplitudes),
        "skip_source_calibration": bool(args.skip_source_calibration),
        "source_variance_mode": args.source_variance_mode,
        "source_frequency_drift_hz": args.source_frequency_drift_hz,
        "source_frequency_drift_rate_hz": args.source_frequency_drift_rate_hz,
        "source_amplitude_mod_depth": args.source_amplitude_mod_depth,
        "source_amplitude_mod_rate_hz": args.source_amplitude_mod_rate_hz,
        "source_phase_drift_deg": args.source_phase_drift_deg,
        "source_phase_drift_rate_hz": args.source_phase_drift_rate_hz,
        "source_sample_rate": args.source_sample_rate,
        "anti_sample_rate": args.anti_sample_rate,
        "search_frequencies_hz": args.search_frequencies_hz,
        "search_amplitudes": parse_float_list(args.search_amplitudes),
        "search_phases_deg": parse_float_list(args.search_phases_deg),
        "auto_frequency_half_width_hz": args.auto_frequency_half_width_hz,
        "auto_frequency_step_hz": args.auto_frequency_step_hz,
        "auto_frequency_min_confidence_db": args.auto_frequency_min_confidence_db,
        "initial_anti_frequency_hz": args.initial_anti_frequency_hz,
        "search_mode": args.search_mode,
        "spsa_rounds": args.spsa_rounds,
        "spsa_amplitude_step": args.spsa_amplitude_step,
        "spsa_phase_step_deg": args.spsa_phase_step_deg,
        "spsa_move_fraction": args.spsa_move_fraction,
        "spsa_amplitude_decay": args.spsa_amplitude_decay,
        "spsa_phase_decay": args.spsa_phase_decay,
        "spsa_seed": args.spsa_seed,
        "adaptive_rounds": args.adaptive_rounds,
        "adaptive_frequency_step_hz": args.adaptive_frequency_step_hz,
        "adaptive_amplitude_step": args.adaptive_amplitude_step,
        "adaptive_phase_step_deg": args.adaptive_phase_step_deg,
        "adaptive_step_decay": args.adaptive_step_decay,
        "min_search_frequency_hz": args.min_search_frequency_hz,
        "max_search_frequency_hz": args.max_search_frequency_hz,
        "min_search_amplitude": args.min_search_amplitude,
        "max_search_amplitude": args.max_search_amplitude,
        "settle_sec": args.settle_sec,
        "source_warmup_sec": args.source_warmup_sec,
        "score_sec": args.score_sec,
        "baseline_sec": args.baseline_sec,
        "final_hold_sec": args.final_hold_sec,
        "final_hold_segment_sec": args.final_hold_segment_sec,
        "final_hold_relock_rounds": args.final_hold_relock_rounds,
        "final_control_sec": args.final_control_sec,
        "confirmation_candidates": args.confirmation_candidates,
        "confirmation_repeats": args.confirmation_repeats,
        "confirmation_score_sec": args.confirmation_score_sec,
        "final_hold_relock_score_sec": args.final_hold_relock_score_sec,
        "final_hold_predictive_track": bool(args.final_hold_predictive_track),
        "final_hold_predictive_horizon_sec": args.final_hold_predictive_horizon_sec,
        "final_hold_predictive_amplitude_step": args.final_hold_predictive_amplitude_step,
        "final_hold_predictive_min_confidence_db": args.final_hold_predictive_min_confidence_db,
        "final_hold_predictive_use_complex_step": bool(args.final_hold_predictive_track),
        "final_hold_predictive_normalize_complex_step": bool(args.final_hold_predictive_track),
        "final_hold_predictive_complex_step_gain": complex_step_config.gain,
        "final_hold_predictive_complex_step_max_update_magnitude": complex_step_config.max_update_magnitude,
        "score_raw_capture": bool(args.score_raw_capture),
        "target_reduction_db": args.target_reduction_db,
        "required_success_sec": args.required_success_sec,
        "max_instant_worsening_db": args.max_instant_worsening_db,
        "max_peak_dbfs": args.max_peak_dbfs,
        "final_hold_lock_sec": args.final_hold_lock_sec,
        "final_hold_lock_amplitude_step": args.final_hold_lock_amplitude_step,
        "final_hold_lock_phase_step_deg": args.final_hold_lock_phase_step_deg,
        "final_hold_freeze_phase": args.final_hold_freeze_phase,
        "poll_sec": args.poll_sec,
        "interleave_control": args.interleave_control,
        "secondary_path_ir": args.secondary_path_ir,
        "secondary_path_report": args.secondary_path_report,
        "skip_authority_seed": bool(args.skip_authority_seed),
        "source_visibility_calibration": source_visibility_calibration,
        "algorithm_note": "Optimizer scores candidate anti-tones from phone RMS plus low-frequency telemetry; it does not read the source fixture frequency.",
    }
    (run_dir / "config.json").write_text(json.dumps(config, indent=2) + "\n")

    authority_seed_candidate: Candidate | None = None
    authority_seed: dict[str, Any] | None = None
    if not args.skip_authority_seed:
        if args.authority_report:
            authority_seed_candidate, authority_seed = build_authority_seed_candidate(args)
        else:
            authority_seed_candidate, authority_seed = run_authority_self_calibration(
                args=args,
                run_dir=run_dir,
            )
    if authority_seed_candidate is not None and authority_seed is not None:
        config["authority_seed"] = authority_seed
        (run_dir / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    elif args.skip_authority_seed:
        config["authority_seed"] = {
            "seed_source": "skipped",
            "skip_authority_seed": True,
        }
        (run_dir / "config.json").write_text(json.dumps(config, indent=2) + "\n")

    all_samples: list[dict[str, Any]] = []
    candidate_scores: list[dict[str, Any]] = []
    best_score: dict[str, Any] | None = None
    baseline_score: dict[str, Any] | None = None
    final_score: dict[str, Any] | None = None
    success_gate: dict[str, Any] | None = None
    adaptive_round_summaries: list[dict[str, Any]] = []
    confirmation_summaries: list[dict[str, Any]] = []
    confirmed_best_summary: dict[str, Any] | None = None

    source_stream = sd.OutputStream(
        device=source_device_index,
        channels=2,
        samplerate=args.source_sample_rate,
        dtype="float32",
        callback=SineCallback(source_state, args.source_sample_rate, source_variance=source_variance),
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
            anti_state.set(args.initial_anti_frequency_hz, 0.0, 0.0)
            print(f"warming source for {args.source_warmup_sec:.1f}s", flush=True)
            time.sleep(args.source_warmup_sec)
            warmed_status = fetch_heartbeat(args.server_url)
            frequency_estimate = low_frequency_estimate_from_status(warmed_status)
            candidates = build_candidates(args, warmed_status)
            if authority_seed_candidate is not None:
                candidates = unique_candidates([authority_seed_candidate] + candidates)
            explicit_seed_candidate, explicit_seed = build_explicit_seed_candidate(args)
            if explicit_seed_candidate is not None:
                candidates = unique_candidates([explicit_seed_candidate] + candidates)
                config["explicit_seed"] = explicit_seed
            calibration_candidate, calibration = build_calibration_seed_candidate(
                args,
                search_frequencies=sorted({candidate.frequency_hz for candidate in candidates}),
            )
            if calibration_candidate is not None:
                candidates = unique_candidates([calibration_candidate] + candidates)
                config["secondary_path_calibration"] = calibration
            config["resolved_search_frequencies_hz"] = sorted({candidate.frequency_hz for candidate in candidates})
            config["phone_low_frequency_estimate_after_warmup"] = frequency_estimate
            (run_dir / "config.json").write_text(json.dumps(config, indent=2) + "\n")
            if calibration_candidate is not None:
                anti_state.set(calibration_candidate.frequency_hz, 0.0, calibration_candidate.phase_deg)
            else:
                anti_state.set(candidates[0].frequency_hz if candidates else args.initial_anti_frequency_hz, 0.0, 0.0)
            print("collecting source-only baseline", flush=True)
            baseline_candidate = anti_state.snapshot()
            baseline_score = collect_phase_score(
                server_url=args.server_url,
                phase="baseline",
                candidate=baseline_candidate,
                duration_sec=args.baseline_sec,
                settle_sec=args.settle_sec,
                poll_sec=args.poll_sec,
                all_samples=all_samples,
                raw_capture_enabled=bool(args.score_raw_capture),
                phone_server_run_dir=phone_server_run_dir,
                raw_capture_frequency_hz=args.source_frequency_hz,
                raw_capture_label="baseline",
            )
            baseline_rms = score_rms_dbfs(baseline_score)
            print(f"baseline rms={baseline_rms}", flush=True)

            if args.search_mode == "spsa":
                current_candidate = calibration_candidate or (candidates[0] if candidates else None)
                if current_candidate is None:
                    raise RuntimeError("SPSA search requires at least one seed candidate")
                print(f"starting SPSA from {current_candidate}", flush=True)
                rng = np.random.default_rng(args.spsa_seed)
                spsa_round_summaries, best_score, current_candidate = run_spsa_search(
                    center=current_candidate,
                    spsa_rounds=args.spsa_rounds,
                    amplitude_step=args.spsa_amplitude_step,
                    phase_step_deg=args.spsa_phase_step_deg,
                    move_fraction=args.spsa_move_fraction,
                    amplitude_decay=args.spsa_amplitude_decay,
                    phase_decay=args.spsa_phase_decay,
                    min_frequency_hz=args.min_search_frequency_hz,
                    max_frequency_hz=args.max_search_frequency_hz,
                    min_amplitude=args.min_search_amplitude,
                    max_amplitude=args.max_search_amplitude,
                    anti_state=anti_state,
                    server_url=args.server_url,
                    settle_sec=args.settle_sec,
                    score_sec=args.score_sec,
                    poll_sec=args.poll_sec,
                    baseline_rms=baseline_rms,
                    baseline_tone_mag=score_tone_mag_dbfs(baseline_score),
                    interleave_control=args.interleave_control,
                    all_samples=all_samples,
                    phase_prefix="spsa",
                    rng=rng,
                    raw_capture_enabled=bool(args.score_raw_capture),
                    phone_server_run_dir=phone_server_run_dir,
                )
                adaptive_round_summaries.extend(spsa_round_summaries)
                if best_score is not None:
                    candidate_scores.append(best_score)
            else:
                for index, candidate in enumerate(candidates, start=1):
                    score = score_candidate(
                        candidate=candidate,
                        anti_state=anti_state,
                        server_url=args.server_url,
                        settle_sec=args.settle_sec,
                        score_sec=args.score_sec,
                        poll_sec=args.poll_sec,
                        baseline_rms=baseline_rms,
                        baseline_tone_mag=score_tone_mag_dbfs(baseline_score),
                        interleave_control=args.interleave_control,
                        all_samples=all_samples,
                        phase_prefix=f"grid_{index:03d}",
                        raw_capture_enabled=bool(args.score_raw_capture),
                        phone_server_run_dir=phone_server_run_dir,
                    )
                    candidate_scores.append(score)
                    if should_replace_best(score, best_score):
                        best_score = score

                frequency_step = float(args.adaptive_frequency_step_hz)
                amplitude_step = float(args.adaptive_amplitude_step)
                phase_step = float(args.adaptive_phase_step_deg)
                if args.search_mode == "adaptive" and best_score is not None:
                    for round_index in range(1, args.adaptive_rounds + 1):
                        center = candidate_from_score(best_score)
                        round_candidates = build_refinement_candidates(
                            center,
                            frequency_step_hz=frequency_step,
                            amplitude_step=amplitude_step,
                            phase_step_deg=phase_step,
                            min_frequency_hz=args.min_search_frequency_hz,
                            max_frequency_hz=args.max_search_frequency_hz,
                            min_amplitude=args.min_search_amplitude,
                            max_amplitude=args.max_search_amplitude,
                        )
                        round_scores: list[dict[str, Any]] = []
                        print(
                            f"adaptive round {round_index}/{args.adaptive_rounds} centered on {center} "
                            f"with {len(round_candidates)} candidates",
                            flush=True,
                        )
                        for index, candidate in enumerate(round_candidates, start=1):
                            score = score_candidate(
                                candidate=candidate,
                                anti_state=anti_state,
                                server_url=args.server_url,
                                settle_sec=args.settle_sec,
                                score_sec=args.score_sec,
                                poll_sec=args.poll_sec,
                        baseline_rms=baseline_rms,
                        baseline_tone_mag=score_tone_mag_dbfs(baseline_score),
                                interleave_control=args.interleave_control,
                                all_samples=all_samples,
                                phase_prefix=f"adaptive_{round_index:02d}_{index:03d}",
                                raw_capture_enabled=bool(args.score_raw_capture),
                                phone_server_run_dir=phone_server_run_dir,
                            )
                            candidate_scores.append(score)
                            round_scores.append(score)
                            if should_replace_best(score, best_score):
                                best_score = score
                        adaptive_round_summaries.append(
                            {
                                "round": round_index,
                                "center": center.__dict__,
                                "frequency_step_hz": frequency_step,
                                "amplitude_step": amplitude_step,
                                "phase_step_deg": phase_step,
                                "candidate_count": len(round_candidates),
                                "best_after_round": best_score,
                            }
                        )
                        frequency_step *= args.adaptive_step_decay
                        amplitude_step *= args.adaptive_step_decay
                        phase_step *= args.adaptive_step_decay

            if best_score is not None and args.confirmation_candidates > 0 and args.confirmation_repeats > 0:
                confirmation_candidates = top_unique_scores(candidate_scores, args.confirmation_candidates)
                print(
                    f"confirming top {len(confirmation_candidates)} candidates "
                    f"with {args.confirmation_repeats} repeats",
                    flush=True,
                )
                for candidate_index, seed_score in enumerate(confirmation_candidates, start=1):
                    candidate = candidate_from_score(seed_score)
                    repeated_scores: list[dict[str, Any]] = []
                    for repeat_index in range(1, args.confirmation_repeats + 1):
                        score = score_candidate(
                            candidate=candidate,
                            anti_state=anti_state,
                            server_url=args.server_url,
                            settle_sec=args.settle_sec,
                            score_sec=args.final_hold_relock_score_sec,
                            poll_sec=args.poll_sec,
                            baseline_rms=baseline_rms,
                            baseline_tone_mag=baseline_score["tone_mag_mean_dbfs"],
                            interleave_control=args.interleave_control,
                            all_samples=all_samples,
                            phase_prefix=f"confirm_{candidate_index:02d}_{repeat_index:02d}",
                            raw_capture_enabled=bool(args.score_raw_capture),
                            phone_server_run_dir=phone_server_run_dir,
                        )
                        repeated_scores.append(score)
                    summary = summarize_confirmation(candidate, repeated_scores)
                    confirmation_summaries.append(summary)
                    print(
                        "  confirmed "
                        f"{candidate} mean={summary['reduction_mean_db']} "
                        f"min={summary['reduction_min_db']} dB",
                        flush=True,
                    )
                    if (
                        summary.get("tone_reduction_mean_db") is not None
                        and (
                            confirmed_best_summary is None
                            or float(summary["tone_reduction_mean_db"]) > float(confirmed_best_summary["tone_reduction_mean_db"])
                        )
                    ):
                        confirmed_best_summary = summary

            if confirmed_best_summary is not None:
                best_candidate = Candidate(**confirmed_best_summary["candidate"])
            elif best_score is not None:
                best_candidate = Candidate(**best_score["candidate"])
            else:
                best_candidate = None

            if confirmed_best_summary is not None and best_score is not None:
                best_reduction = numeric_or_none(best_score.get("tone_reduction_db"))
                confirmed_reduction = numeric_or_none(confirmed_best_summary.get("tone_reduction_mean_db"))
                if (
                    best_reduction is not None
                    and confirmed_reduction is not None
                    and best_reduction > confirmed_reduction + 1.0
                ):
                    best_candidate = Candidate(**best_score["candidate"])

            predictive_seed_candidate = None
            if args.final_hold_predictive_track:
                if best_candidate is not None:
                    predictive_seed_candidate = best_candidate
                    print(f"predictive hold using confirmed best candidate {predictive_seed_candidate}", flush=True)
                elif authority_seed_candidate is not None:
                    predictive_seed_candidate = authority_seed_candidate
                    print(f"predictive hold falling back to authority seed {predictive_seed_candidate}", flush=True)

            if predictive_seed_candidate is not None:
                best_candidate = predictive_seed_candidate

            if best_candidate is not None:
                anti_floor = max(0.0, float(args.final_hold_anti_floor))
                if anti_floor > 0.0 and float(best_candidate.amplitude) < anti_floor:
                    best_candidate = Candidate(
                        frequency_hz=best_candidate.frequency_hz,
                        amplitude=anti_floor,
                        phase_deg=best_candidate.phase_deg,
                    )
                hold_min_amplitude = max(float(args.min_search_amplitude), anti_floor)
                hold_segments: list[dict[str, Any]] = []
                current_hold_candidate = best_candidate
                best_hold_candidate = best_candidate
                if confirmed_best_summary is not None:
                    best_hold_tone_reduction = numeric_or_none(confirmed_best_summary.get("tone_reduction_mean_db"))
                else:
                    best_hold_tone_reduction = numeric_or_none(best_score.get("tone_reduction_db")) if best_score is not None else None
                current_hold_tone_reduction = best_hold_tone_reduction
                control_score = collect_final_hold_control_score(
                    args=args,
                    best_candidate=best_candidate,
                    anti_state=anti_state,
                    phone_server_run_dir=phone_server_run_dir,
                    all_samples=all_samples,
                )
                if args.final_hold_predictive_track:
                    print("collecting continuous predictive source-only control", flush=True)
                    anti_state.set(best_candidate.frequency_hz, 0.0, best_candidate.phase_deg)
                    if control_score is None:
                        control_raw_capture = None
                        if args.final_hold_raw_capture:
                            control_raw_capture = build_final_hold_raw_capture_config(
                                phase_label="final_control_predictive",
                                candidate=anti_state.snapshot(),
                                settle_sec=float(args.settle_sec),
                                score_sec=float(args.final_hold_sec),
                                poll_sec=float(args.poll_sec),
                            )
                            post_phone_command(args.server_url, build_mic_meter_command(True, raw_capture=control_raw_capture))
                        time.sleep(args.settle_sec)
                        control_score = collect_score(
                            server_url=args.server_url,
                            duration_sec=float(args.final_hold_sec),
                            poll_sec=args.poll_sec,
                            phase="final_control_predictive",
                            candidate=anti_state.snapshot(),
                        )
                        all_samples.extend(control_score.pop("samples"))
                        if control_raw_capture is not None:
                            control_capture = wait_for_raw_capture_artifacts(
                                args.server_url,
                                phone_server_run_dir,
                                control_raw_capture,
                                timeout_sec=final_hold_raw_capture_wait_timeout_sec(
                                    settle_sec=float(args.settle_sec),
                                    hold_sec=float(args.final_hold_sec),
                                ),
                            )
                            control_score["raw_capture"] = {
                                **control_raw_capture,
                                **control_capture,
                            }
                            control_raw_audio_score = raw_audio_score_from_capture(
                                {"wav_path": control_score["raw_capture"]["artifacts"].get("wav_path")},
                                frequency_hz=best_candidate.frequency_hz,
                            )
                            if control_raw_audio_score is not None:
                                control_score["raw_audio_score"] = control_raw_audio_score
                    predictive_tracker = build_continuous_predictive_tracker(
                        initial_candidate=best_candidate,
                        horizon_sec=args.final_hold_predictive_horizon_sec,
                        amplitude_step=args.final_hold_predictive_amplitude_step,
                        min_amplitude=hold_min_amplitude,
                        max_amplitude=args.max_search_amplitude,
                        source_frequency_hz=best_candidate.frequency_hz,
                        min_confidence_db=float(args.final_hold_predictive_min_confidence_db),
                        min_stability_score=float(args.final_hold_predictive_min_stability_score),
                        complex_step_config=complex_step_config,
                        stale_telemetry_repeat_limit=int(args.final_hold_stale_telemetry_repeat_limit),
                    )
                    anti_state.set(best_candidate.frequency_hz, best_candidate.amplitude, best_candidate.phase_deg)
                    print(f"holding continuous predictive candidate {best_candidate}", flush=True)
                    candidate_raw_capture = None
                    if args.final_hold_raw_capture:
                        candidate_raw_capture = build_final_hold_raw_capture_config(
                            phase_label="final_hold_predictive",
                            candidate=best_candidate,
                            settle_sec=float(args.settle_sec),
                            score_sec=float(args.final_hold_sec),
                            poll_sec=float(args.poll_sec),
                        )
                        post_phone_command(args.server_url, build_mic_meter_command(True, raw_capture=candidate_raw_capture))
                    time.sleep(args.settle_sec)
                    final_score = collect_score(
                        server_url=args.server_url,
                        duration_sec=float(args.final_hold_sec),
                        poll_sec=args.poll_sec,
                        phase="final_hold_predictive",
                        candidate=best_candidate,
                        anti_state=anti_state,
                        candidate_updater=predictive_tracker.update,
                    )
                    all_samples.extend(final_score.pop("samples"))
                    if candidate_raw_capture is not None:
                        candidate_capture = wait_for_raw_capture_artifacts(
                            args.server_url,
                            phone_server_run_dir,
                            candidate_raw_capture,
                            timeout_sec=final_hold_raw_capture_wait_timeout_sec(
                                settle_sec=float(args.settle_sec),
                                hold_sec=float(args.final_hold_sec),
                            ),
                        )
                        final_score["raw_capture"] = {
                            **candidate_raw_capture,
                            **candidate_capture,
                        }
                        candidate_raw_audio_score = raw_audio_score_from_capture(
                            {"wav_path": final_score["raw_capture"]["artifacts"].get("wav_path")},
                            frequency_hz=best_candidate.frequency_hz,
                        )
                        if candidate_raw_audio_score is not None:
                            final_score["raw_audio_score"] = candidate_raw_audio_score
                    final_score["local_control_score"] = control_score
                    final_score["predictive_tracker_summary"] = predictive_tracker.summary()
                    control_rms_mean = score_rms_dbfs(control_score)
                    control_tone_mean = score_tone_mag_dbfs(control_score)
                    candidate_rms_mean = score_rms_dbfs(final_score)
                    candidate_tone_mean = score_tone_mag_dbfs(final_score)
                    if isinstance(control_rms_mean, (int, float)) and isinstance(candidate_rms_mean, (int, float)):
                        final_score["reduction_db"] = control_rms_mean - float(candidate_rms_mean)
                    if isinstance(control_tone_mean, (int, float)) and isinstance(candidate_tone_mean, (int, float)):
                        final_score["tone_reduction_db"] = control_tone_mean - float(candidate_tone_mean)
                    if isinstance(final_score.get("tone_reduction_db"), (int, float)) and isinstance(final_score.get("reduction_db"), (int, float)):
                        final_score["priority_score"] = final_score["tone_reduction_db"]
                    print(
                        "continuous predictive hold finished "
                        f"tone_reduction={final_score.get('tone_reduction_db')} dB "
                        f"rms_reduction={final_score.get('reduction_db')} dB "
                        f"updates={predictive_tracker.update_count} fallbacks={predictive_tracker.fallback_count}",
                        flush=True,
                    )
                else:
                    remaining_hold_sec = float(args.final_hold_sec)
                    hold_segment_sec = max(0.0, float(args.final_hold_segment_sec))
                    hold_interleave_control = bool(args.interleave_control) and float(args.final_control_sec) <= 0.0
                    hold_phase_bias_deg: float | None = None
                    hold_last_control_phase_deg: float | None = None
                    hold_last_control_segment_sec: float | None = None

                    def collect_hold_segment(segment_index: int, candidate: Candidate, duration_sec: float) -> dict[str, Any]:
                        nonlocal hold_phase_bias_deg
                        control_score = None
                        if hold_interleave_control:
                            anti_state.set(candidate.frequency_hz, 0.0, candidate.phase_deg)
                            print(f"collecting final source-only control for {candidate} [segment {segment_index}]", flush=True)
                            control_raw_capture = None
                            if args.final_hold_raw_capture:
                                control_raw_capture = build_final_hold_raw_capture_config(
                                    phase_label=f"final_control_{segment_index:02d}",
                                    candidate=anti_state.snapshot(),
                                    settle_sec=float(args.settle_sec),
                                    score_sec=float(duration_sec),
                                    poll_sec=float(args.poll_sec),
                                )
                                post_phone_command(args.server_url, build_mic_meter_command(True, raw_capture=control_raw_capture))
                            time.sleep(args.settle_sec)
                            control_score = collect_score(
                                server_url=args.server_url,
                                duration_sec=duration_sec,
                                poll_sec=args.poll_sec,
                                phase=f"final_control_{segment_index:02d}",
                                candidate=anti_state.snapshot(),
                            )
                            all_samples.extend(control_score.pop("samples"))
                            if control_raw_capture is not None:
                                control_capture = wait_for_raw_capture_artifacts(
                                    args.server_url,
                                    phone_server_run_dir,
                                    control_raw_capture,
                                    timeout_sec=final_hold_raw_capture_wait_timeout_sec(
                                        settle_sec=float(args.settle_sec),
                                        hold_sec=float(duration_sec),
                                    ),
                                )
                                control_score["raw_capture"] = {
                                    **control_raw_capture,
                                    **control_capture,
                                }
                                control_raw_audio_score = raw_audio_score_from_capture(
                                    {"wav_path": control_score["raw_capture"]["artifacts"].get("wav_path")},
                                    frequency_hz=candidate.frequency_hz,
                                )
                                if control_raw_audio_score is not None:
                                    control_score["raw_audio_score"] = control_raw_audio_score

                        control_phase_deg = numeric_or_none(control_score.get("tone_phase_mean_deg")) if control_score is not None else None
                        if control_phase_deg is not None and not args.final_hold_freeze_phase and not args.final_hold_predictive_track:
                            measured_phase_bias_deg = signed_phase_delta_deg(
                                control_phase_deg + 180.0,
                                candidate.phase_deg,
                            )
                            if hold_phase_bias_deg is None:
                                hold_phase_bias_deg = measured_phase_bias_deg
                            else:
                                hold_phase_bias_deg = circular_mean_deg([hold_phase_bias_deg, measured_phase_bias_deg])
                            phase_bias_deg = hold_phase_bias_deg
                            candidate = Candidate(
                                frequency_hz=candidate.frequency_hz,
                                amplitude=candidate.amplitude,
                                phase_deg=normalize_phase_deg(control_phase_deg + 180.0 + float(phase_bias_deg)),
                            )
                            print(
                                f"phase-locking segment {segment_index} to source phase {control_phase_deg:.1f}° "
                                f"with bias {float(phase_bias_deg):.1f}° -> {candidate.phase_deg:.1f}°",
                                flush=True,
                            )
                        elif control_phase_deg is not None and args.final_hold_freeze_phase:
                            print(
                                f"phase freeze active for segment {segment_index}; keeping {candidate.phase_deg:.1f}° "
                                f"while source phase measured {control_phase_deg:.1f}°",
                                flush=True,
                            )

                        anti_state.set(candidate.frequency_hz, candidate.amplitude, candidate.phase_deg)
                        print(f"holding best candidate {candidate} [segment {segment_index}]", flush=True)
                        candidate_raw_capture = None
                        if args.final_hold_raw_capture:
                            candidate_raw_capture = build_final_hold_raw_capture_config(
                                phase_label=f"final_hold_{segment_index:02d}",
                                candidate=candidate,
                                settle_sec=float(args.settle_sec),
                                score_sec=float(duration_sec),
                                poll_sec=float(args.poll_sec),
                            )
                            post_phone_command(args.server_url, build_mic_meter_command(True, raw_capture=candidate_raw_capture))
                        time.sleep(args.settle_sec)
                        candidate_score = collect_score(
                            server_url=args.server_url,
                            duration_sec=duration_sec,
                            poll_sec=args.poll_sec,
                            phase=f"final_hold_{segment_index:02d}",
                            candidate=candidate,
                        )
                        all_samples.extend(candidate_score.pop("samples"))
                        if candidate_raw_capture is not None:
                            candidate_capture = wait_for_raw_capture_artifacts(
                                args.server_url,
                                phone_server_run_dir,
                                candidate_raw_capture,
                                timeout_sec=final_hold_raw_capture_wait_timeout_sec(
                                    settle_sec=float(args.settle_sec),
                                    hold_sec=float(duration_sec),
                                ),
                            )
                            candidate_score["raw_capture"] = {
                                **candidate_raw_capture,
                                **candidate_capture,
                            }
                            candidate_raw_audio_score = raw_audio_score_from_capture(
                                {"wav_path": candidate_score["raw_capture"]["artifacts"].get("wav_path")},
                                frequency_hz=candidate.frequency_hz,
                            )
                            if candidate_raw_audio_score is not None:
                                candidate_score["raw_audio_score"] = candidate_raw_audio_score
                        return {
                            "segment_index": segment_index,
                            "duration_sec": duration_sec,
                            "candidate": candidate_score,
                            "control": control_score,
                        }

                    segment_index = 1
                    while remaining_hold_sec > 0.0:
                        segment_sec = remaining_hold_sec if hold_segment_sec <= 0.0 else min(hold_segment_sec, remaining_hold_sec)
                        hold_segment = collect_hold_segment(segment_index, current_hold_candidate, segment_sec)
                        hold_segments.append(hold_segment)
                        segment_control_phase = numeric_or_none(hold_segment["control"].get("tone_phase_mean_deg")) if hold_segment.get("control") is not None else None
                        segment_candidate = hold_segment["candidate"].get("candidate")
                        segment_control = hold_segment["control"].get("candidate") if hold_segment.get("control") is not None else None
                        segment_tone_reduction = None
                        if isinstance(segment_candidate, dict) and isinstance(segment_control, dict):
                            candidate_tone = score_tone_mag_dbfs(hold_segment["candidate"])
                            control_tone = score_tone_mag_dbfs(hold_segment["control"])
                            if candidate_tone is not None and control_tone is not None:
                                segment_tone_reduction = control_tone - candidate_tone
                        if segment_tone_reduction is not None:
                            current_hold_tone_reduction = segment_tone_reduction
                        if (
                            segment_tone_reduction is not None
                            and (
                                best_hold_tone_reduction is None
                                or segment_tone_reduction > best_hold_tone_reduction + 1e-9
                            )
                            and isinstance(segment_candidate, dict)
                        ):
                            best_hold_tone_reduction = segment_tone_reduction
                            best_hold_candidate = Candidate(**segment_candidate)
                            current_hold_candidate = best_hold_candidate
                        if args.final_hold_predictive_track and segment_control_phase is not None:
                            measured_phase_bias_deg = signed_phase_delta_deg(
                                segment_control_phase + 180.0,
                                current_hold_candidate.phase_deg,
                            )
                            if hold_phase_bias_deg is None:
                                hold_phase_bias_deg = measured_phase_bias_deg
                            else:
                                hold_phase_bias_deg = circular_mean_deg([hold_phase_bias_deg, measured_phase_bias_deg]) or measured_phase_bias_deg
                            phase_rate_deg_per_sec = 0.0
                            if (
                                hold_last_control_phase_deg is not None
                                and hold_last_control_segment_sec is not None
                                and hold_last_control_segment_sec > 1e-9
                            ):
                                phase_rate_deg_per_sec = signed_phase_delta_deg(
                                    hold_last_control_phase_deg,
                                    segment_control_phase,
                                ) / hold_last_control_segment_sec
                            predicted_source_phase_deg = normalize_phase_deg(
                                segment_control_phase + phase_rate_deg_per_sec * float(args.final_hold_predictive_horizon_sec)
                            )
                            next_phase_deg = normalize_phase_deg(predicted_source_phase_deg + 180.0 + float(hold_phase_bias_deg))
                            next_amplitude = current_hold_candidate.amplitude
                            if segment_tone_reduction is not None:
                                if segment_tone_reduction < 0.0:
                                    next_amplitude = clamp(
                                        next_amplitude - float(args.final_hold_predictive_amplitude_step),
                                        args.min_search_amplitude,
                                        args.max_search_amplitude,
                                    )
                                elif segment_tone_reduction > 0.0:
                                    next_amplitude = clamp(
                                        next_amplitude + float(args.final_hold_predictive_amplitude_step) * 0.5,
                                        args.min_search_amplitude,
                                        args.max_search_amplitude,
                                    )
                            current_hold_candidate = Candidate(
                                frequency_hz=current_hold_candidate.frequency_hz,
                                amplitude=next_amplitude,
                                phase_deg=next_phase_deg,
                            )
                            print(
                                f"predictive tracking segment {segment_index} from source phase {segment_control_phase:.1f}° "
                                f"rate {phase_rate_deg_per_sec:.2f}°/s bias {float(hold_phase_bias_deg):.1f}° -> "
                                f"{current_hold_candidate.phase_deg:.1f}° amp {current_hold_candidate.amplitude:.3f}",
                                flush=True,
                            )
                            hold_last_control_phase_deg = segment_control_phase
                            hold_last_control_segment_sec = segment_sec
                        remaining_hold_sec -= segment_sec
                        segment_index += 1
                        if remaining_hold_sec <= 0.0:
                            break
                        if args.final_hold_relock_rounds > 0:
                            refined_best_score = None
                            _, refined_best_score, refined_candidate = run_spsa_search(
                                center=current_hold_candidate,
                                spsa_rounds=args.final_hold_relock_rounds,
                                amplitude_step=args.final_hold_lock_amplitude_step,
                                phase_step_deg=0.0 if args.final_hold_freeze_phase else args.final_hold_lock_phase_step_deg,
                                move_fraction=0.5,
                                amplitude_decay=1.0,
                                phase_decay=1.0,
                                min_frequency_hz=args.min_search_frequency_hz,
                                max_frequency_hz=args.max_search_frequency_hz,
                                min_amplitude=hold_min_amplitude,
                                max_amplitude=args.max_search_amplitude,
                                anti_state=anti_state,
                                server_url=args.server_url,
                                settle_sec=args.settle_sec,
                                score_sec=args.confirmation_score_sec,
                                poll_sec=args.poll_sec,
                                baseline_rms=baseline_rms,
                                baseline_tone_mag=baseline_score["tone_mag_mean_dbfs"],
                                interleave_control=args.interleave_control,
                                all_samples=all_samples,
                                phase_prefix=f"final_lock_{segment_index:02d}",
                                rng=np.random.default_rng(args.spsa_seed + segment_index),
                            )
                            refined_tone_reduction = numeric_or_none(refined_best_score.get("tone_reduction_db")) if refined_best_score is not None else None
                            if (
                                refined_best_score is not None
                                and refined_best_score.get("candidate") is not None
                                and refined_tone_reduction is not None
                                and (
                                    current_hold_tone_reduction is None
                                    or refined_tone_reduction > current_hold_tone_reduction + 1e-9
                                )
                            ):
                                current_hold_candidate = Candidate(**refined_best_score["candidate"])
                                current_hold_tone_reduction = refined_tone_reduction
                                if best_hold_tone_reduction is None or refined_tone_reduction > best_hold_tone_reduction + 1e-9:
                                    best_hold_candidate = current_hold_candidate
                                    best_hold_tone_reduction = refined_tone_reduction

                    final_score = combine_hold_segments(hold_segments)
                    final_score = attach_separate_final_control_score(final_score, control_score)
            else:
                anti_state.set(80.0, 0.0, 0.0)
                final_score = None

            success_gate = evaluate_success_gate(
                final_score,
                target_reduction_db=args.target_reduction_db,
                required_duration_sec=args.required_success_sec,
                max_instant_worsening_db=args.max_instant_worsening_db,
                max_peak_dbfs=args.max_peak_dbfs,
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

    report = {
        "run_dir": str(run_dir),
        "config": config,
        "initial_phone_status": initial_status,
        "baseline_score": baseline_score,
        "candidate_scores": candidate_scores,
        "adaptive_rounds": adaptive_round_summaries,
        "best_score": best_score,
        "confirmation_summaries": confirmation_summaries,
        "confirmed_best_summary": confirmed_best_summary,
        "final_score": final_score,
        "success_gate": success_gate,
        "success_10db_for_10s": bool(success_gate["ok"]),
        "artifacts": {
            "config": str(run_dir / "config.json"),
            "samples": str(samples_path),
            "report": str(run_dir / "report.json"),
        },
    }
    (run_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2), flush=True)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765")
    parser.add_argument("--source-output-device", required=True)
    parser.add_argument("--anti-output-device", required=True)
    parser.add_argument("--source-frequency-hz", type=float, default=80.0)
    parser.add_argument("--source-amplitude", type=float, default=0.06)
    parser.add_argument(
        "--calibration-source-amplitudes",
        default="0.00,0.01,0.02,0.04,0.06,0.08",
        help="Ascending source amplitudes used by the built-in source visibility calibration.",
    )
    parser.add_argument("--source-variance-mode", choices=("none", "freq_drift", "amp_mod", "phase_drift", "both"), default="none")
    parser.add_argument("--source-frequency-drift-hz", type=float, default=0.0)
    parser.add_argument("--source-frequency-drift-rate-hz", type=float, default=0.1)
    parser.add_argument("--source-amplitude-mod-depth", type=float, default=0.0)
    parser.add_argument("--source-amplitude-mod-rate-hz", type=float, default=0.1)
    parser.add_argument("--source-phase-drift-deg", type=float, default=0.0)
    parser.add_argument("--source-phase-drift-rate-hz", type=float, default=0.1)
    parser.add_argument("--source-sample-rate", type=int, default=44100)
    parser.add_argument("--anti-sample-rate", type=int, default=48000)
    parser.add_argument("--initial-anti-frequency-hz", type=float, default=80.0)
    parser.add_argument("--search-frequencies-hz", default="60,80,100")
    parser.add_argument("--auto-frequency-half-width-hz", type=float, default=20.0)
    parser.add_argument("--auto-frequency-step-hz", type=float, default=10.0)
    parser.add_argument("--auto-frequency-min-confidence-db", type=float, default=6.0)
    parser.add_argument("--search-amplitudes", default="0.03,0.06,0.09")
    parser.add_argument("--search-phases-deg", default="0,90,180,270")
    parser.add_argument("--search-mode", choices=("grid", "adaptive", "spsa"), default="grid")
    parser.add_argument("--secondary-path-ir", default=None)
    parser.add_argument("--secondary-path-report", default=None)
    parser.add_argument("--authority-report", default=None)
    parser.add_argument(
        "--skip-authority-seed",
        action="store_true",
        help="Do not run authority self-calibration or inject an authority-derived seed candidate.",
    )
    parser.add_argument("--skip-source-calibration", action="store_true")
    parser.add_argument("--seed-frequency-hz", type=float, default=None)
    parser.add_argument("--seed-amplitude", type=float, default=None)
    parser.add_argument("--seed-phase-deg", type=float, default=None)
    parser.add_argument("--spsa-rounds", type=int, default=4)
    parser.add_argument("--spsa-amplitude-step", type=float, default=0.02)
    parser.add_argument("--spsa-phase-step-deg", type=float, default=30.0)
    parser.add_argument("--spsa-move-fraction", type=float, default=0.5)
    parser.add_argument("--spsa-amplitude-decay", type=float, default=0.75)
    parser.add_argument("--spsa-phase-decay", type=float, default=0.75)
    parser.add_argument("--spsa-seed", type=int, default=0)
    parser.add_argument("--adaptive-rounds", type=int, default=2)
    parser.add_argument("--adaptive-frequency-step-hz", type=float, default=10.0)
    parser.add_argument("--adaptive-amplitude-step", type=float, default=0.03)
    parser.add_argument("--adaptive-phase-step-deg", type=float, default=45.0)
    parser.add_argument("--adaptive-step-decay", type=float, default=0.5)
    parser.add_argument("--min-search-frequency-hz", type=float, default=40.0)
    parser.add_argument("--max-search-frequency-hz", type=float, default=260.0)
    parser.add_argument("--min-search-amplitude", type=float, default=0.0)
    parser.add_argument("--max-search-amplitude", type=float, default=0.30)
    parser.add_argument("--settle-sec", type=float, default=0.8)
    parser.add_argument("--source-warmup-sec", type=float, default=10.0)
    parser.add_argument("--score-sec", type=float, default=1.2)
    parser.add_argument("--baseline-sec", type=float, default=2.0)
    parser.add_argument("--final-hold-sec", type=float, default=4.0)
    parser.add_argument("--final-hold-segment-sec", type=float, default=1.0)
    parser.add_argument("--final-hold-relock-rounds", type=int, default=2)
    parser.add_argument("--final-control-sec", type=float, default=0.0)
    parser.add_argument("--confirmation-candidates", type=int, default=3)
    parser.add_argument("--confirmation-repeats", type=int, default=2)
    parser.add_argument("--confirmation-score-sec", type=float, default=2.0)
    parser.add_argument("--final-hold-relock-score-sec", type=float, default=1.0)
    parser.add_argument("--final-hold-predictive-track", action="store_true")
    parser.add_argument("--final-hold-raw-capture", action="store_true")
    parser.add_argument("--score-raw-capture", action="store_true")
    parser.add_argument("--final-hold-predictive-horizon-sec", type=float, default=0.25)
    parser.add_argument("--final-hold-predictive-amplitude-step", type=float, default=0.004)
    parser.add_argument("--final-hold-predictive-min-confidence-db", type=float, default=4.5)
    parser.add_argument("--final-hold-predictive-min-stability-score", type=float, default=0.0)
    parser.add_argument("--final-hold-predictive-complex-gain", type=float, default=0.75)
    parser.add_argument("--final-hold-stale-telemetry-repeat-limit", type=int, default=1)
    parser.add_argument("--final-hold-anti-floor", type=float, default=0.0)
    parser.add_argument("--target-reduction-db", type=float, default=10.0)
    parser.add_argument("--required-success-sec", type=float, default=10.0)
    parser.add_argument("--max-instant-worsening-db", type=float, default=1.0)
    parser.add_argument("--max-peak-dbfs", type=float, default=-3.0)
    parser.add_argument("--final-hold-lock-sec", type=float, default=5.0)
    parser.add_argument("--final-hold-lock-amplitude-step", type=float, default=0.006)
    parser.add_argument("--final-hold-lock-phase-step-deg", type=float, default=6.0)
    parser.add_argument("--final-hold-freeze-phase", action="store_true")
    parser.add_argument("--poll-sec", type=float, default=0.25)
    parser.add_argument("--interleave-control", action="store_true")
    parser.add_argument("--output-dir", default="runs/phone_quiet_spot_search")
    args = parser.parse_args()
    run(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
