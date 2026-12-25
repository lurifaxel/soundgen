"""The follower on recorded noise: a steady tone is cancelled, and a restless one less so."""

from __future__ import annotations

import numpy as np

from noise_cancelling.follow_recorded import SR, follow_recording, tone_strength_db


def _tone(seconds: float, wobble: float = 0.0) -> np.ndarray:
    times = np.arange(int(seconds * SR)) / SR
    return 1e-3 * np.cos(2 * np.pi * 400.0 * times + wobble * np.sin(2 * np.pi * 0.7 * times))


def test_a_steady_tone_is_cancelled_far_better_than_a_restless_one():
    steady = follow_recording(_tone(12.0), 400.0)
    restless = follow_recording(_tone(12.0, wobble=0.5), 400.0)

    assert steady["playing"] > 0 and not steady["gave_up"]
    assert steady["db"] > 25.0
    assert restless["db"] < steady["db"] - 10.0


def test_a_tone_stands_out_from_its_surroundings():
    noise = 1e-5 * np.random.default_rng(1).standard_normal(4 * SR)

    assert tone_strength_db(_tone(4.0) + noise, 400.0) > 30.0
    assert tone_strength_db(noise, 400.0) < 10.0
