from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class SignalFeatures:
    spectral_flatness: float
    low_band_ratio: float
    crest_factor: float
    zero_crossing_rate: float
    energy_cv: float


@dataclass(frozen=True)
class ControllerProfile:
    regime: str
    filter_len: int
    step_size: float
    leak: float
    output_limit: float


def _safe_rms(signal: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(signal), dtype=np.float64) + 1e-12))


def signal_features(signal: np.ndarray, sample_rate: int) -> SignalFeatures:
    x = np.asarray(signal, dtype=np.float32)
    if x.size == 0:
        return SignalFeatures(0.0, 0.0, 0.0, 0.0, 0.0)

    centered = x - float(np.mean(x))
    window = np.hanning(len(centered)).astype(np.float32)
    spectrum = np.abs(np.fft.rfft(centered * window)).astype(np.float64) + 1e-12
    freqs = np.fft.rfftfreq(len(centered), d=1.0 / sample_rate)
    total_power = float(np.sum(spectrum))
    geom_mean = float(np.exp(np.mean(np.log(spectrum))))
    spectral_flatness = geom_mean / (float(np.mean(spectrum)) + 1e-12)

    low_mask = freqs <= 300.0
    low_band_ratio = float(np.sum(spectrum[low_mask]) / (total_power + 1e-12))

    rms = _safe_rms(centered)
    crest_factor = float(np.max(np.abs(centered)) / (rms + 1e-12))

    signs = np.signbit(centered)
    zero_crossing_rate = float(np.mean(signs[1:] != signs[:-1])) if len(signs) > 1 else 0.0

    block_count = max(4, min(16, len(centered) // max(1, sample_rate // 32)))
    blocks = np.array_split(centered, block_count)
    block_rms = np.array([_safe_rms(block) for block in blocks], dtype=np.float64)
    energy_cv = float(np.std(block_rms) / (np.mean(block_rms) + 1e-12))

    return SignalFeatures(
        spectral_flatness=float(spectral_flatness),
        low_band_ratio=low_band_ratio,
        crest_factor=crest_factor,
        zero_crossing_rate=zero_crossing_rate,
        energy_cv=energy_cv,
    )


def classify_noise_regime(features: SignalFeatures) -> str:
    if features.energy_cv > 0.8 or features.crest_factor > 6.0:
        return "transient"
    if features.low_band_ratio > 0.45 and features.spectral_flatness < 0.35:
        return "narrowband"
    if features.spectral_flatness > 0.55 and features.low_band_ratio < 0.3:
        return "broadband"
    return "mixed"


def controller_profile_for_regime(regime: str) -> ControllerProfile:
    if regime == "narrowband":
        return ControllerProfile(regime, filter_len=48, step_size=0.02812, leak=1e-5, output_limit=1.0)
    if regime == "broadband":
        return ControllerProfile(regime, filter_len=192, step_size=0.06, leak=1e-5, output_limit=0.7)
    if regime == "transient":
        return ControllerProfile(regime, filter_len=64, step_size=0.03, leak=1e-6, output_limit=0.5)
    return ControllerProfile("mixed", filter_len=128, step_size=0.08, leak=1e-5, output_limit=0.6)


def choose_controller_profile(signal: np.ndarray, sample_rate: int) -> tuple[SignalFeatures, ControllerProfile]:
    features = signal_features(signal, sample_rate)
    regime = classify_noise_regime(features)
    return features, controller_profile_for_regime(regime)
