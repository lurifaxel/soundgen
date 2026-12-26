"""Ear mode on a made-up buzz: all its tones are cancelled, which one tone alone cannot match."""

import numpy as np

from noise_cancelling.simulate_live_ears import RATE, Settings, ceiling, run


def test_three_tones_at_once_take_most_of_a_buzz_away() -> None:
    t = np.arange(10 * RATE) / RATE
    buzz = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((150, 1.0), (300, 0.5), (450, 0.3)))
    buzz += 0.02 * np.random.default_rng(1).standard_normal(t.size)
    short = Settings(seconds=15.0, settle=6.0)

    all_three = run(buzz, short)

    assert len(all_three["tones_hz"]) == 3 and not all_three["stopped"]
    assert min(ear["a_90_1500"] for ear in all_three["ears"].values()) > 12.0, all_three
    assert ceiling(buzz)["a_90_1500"] > ceiling(buzz, 1)["a_90_1500"] + 12.0
