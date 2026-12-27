"""Continuous following holds a tone whose level swells."""

import numpy as np

from noise_cancelling.simulate_continuous import RATE, follow_continuously


def test_a_swelling_tone_is_followed() -> None:
    t = np.arange(20 * RATE) / RATE
    noise = (1 + 0.5 * np.sin(2 * np.pi * 0.2 * t)) * np.sin(2 * np.pi * 150 * t)
    noise += 0.01 * np.random.default_rng(1).standard_normal(t.size)

    assert follow_continuously(noise, "ideal") > 8.0
