from __future__ import annotations

import numpy as np
from scipy import signal



def _resample(audio: np.ndarray, ratio: float) -> np.ndarray:
    n = max(1, int(round(len(audio) * ratio)))
    return signal.resample(audio, n).astype(np.float32)


def apply_variation(audio: np.ndarray, sample_rate: int, amount: float, rng: np.random.Generator) -> np.ndarray:
    out = audio.copy()

    # pitch-like change by speed + length correction (simple POC)
    pitch_ratio = 1.0 + rng.uniform(-0.03, 0.03) * amount / 0.35
    sped = _resample(out, 1.0 / pitch_ratio)
    out = _resample(sped, len(audio) / max(1, len(sped)))

    # subtle stretch
    stretch_ratio = 1.0 + rng.uniform(-0.05, 0.05) * amount / 0.35
    out = _resample(out, stretch_ratio)

    # envelope attack/decay tweak
    n = len(out)
    if n > 10:
        t = np.linspace(0, 1, n)
        attack_pow = 1.0 + rng.uniform(-0.4, 0.4) * amount
        decay_pow = 1.0 + rng.uniform(-0.4, 0.4) * amount
        env = np.power(np.clip(t, 1e-4, 1), attack_pow) * np.power(np.clip(1 - t, 1e-4, 1), decay_pow)
        env = env / (np.max(env) + 1e-8)
        out *= 0.7 + 0.3 * env

    # simple spectral tilt
    freqs = np.fft.rfftfreq(len(out), 1 / sample_rate)
    spec = np.fft.rfft(out)
    tilt = rng.uniform(-0.25, 0.25) * amount
    shape = np.power((freqs + 50.0) / (sample_rate / 2 + 50.0), tilt)
    out = np.fft.irfft(spec * shape, n=len(out)).astype(np.float32)

    # micro noise/body variation
    noise = rng.normal(0.0, 0.003 * amount, size=len(out)).astype(np.float32)
    out = out + noise

    # transient softening/sharpening
    b = np.array([1.0, -rng.uniform(0.0, 0.2) * amount], dtype=np.float32)
    out = signal.lfilter(b, [1.0], out).astype(np.float32)

    return out


def naive_pitch_volume(audio: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    ratio = rng.uniform(0.98, 1.02)
    out = _resample(audio, 1.0 / ratio)
    out = _resample(out, len(audio) / max(1, len(out)))
    return out * rng.uniform(0.96, 1.04)
