"""Several tones in live mode, on a made-up hum and on the recorded ones, scored on the whole sound."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.io import wavfile

from noise_cancelling.simulate_live import run

SOUNDS = Path(__file__).resolve().parents[1] / "sounds"


def mains_hum(seconds: float = 30.0, rate: int = 48_000) -> np.ndarray:
    t = np.arange(int(seconds * rate)) / rate
    tones = ((100, 1.0), (200, 0.7), (300, 0.5), (400, 0.3), (500, 0.2))
    hiss = 0.1 * np.random.default_rng(2).standard_normal(t.size)
    return sum(level * np.sin(2 * np.pi * hz * t + hz) for hz, level in tones) + hiss


def recorded(name: str) -> tuple[np.ndarray, int]:
    rate, samples = wavfile.read(SOUNDS / name)
    return (samples if samples.ndim == 1 else samples[:, 0]).astype(float), rate


def test_several_steady_tones_make_the_whole_hum_much_quieter() -> None:
    one = run(mains_hum(), 48_000, max_tones=1)["quieter_dba"]
    five = run(mains_hum(), 48_000, max_tones=5)["quieter_dba"]
    assert five > 14.0 and five > one + 10.0, (one, five)


def test_tones_that_wander_do_not_cost_the_loudest_one() -> None:
    noise, rate = recorded("transformer-120Hz.wav")
    result = run(noise, rate, max_tones=5)
    assert result["quieter_dba"] > 3.0 and result["learned_again"] == 0, result["said"][-5:]
