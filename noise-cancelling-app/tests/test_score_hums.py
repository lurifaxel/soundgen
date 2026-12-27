"""The hum scoring: a steady tone is all there for the taking, and hiss is not."""

import numpy as np

from noise_cancelling.score_hums import CEILINGS, RATE, cause, without_tones


def test_a_tone_is_cut_out_and_hiss_stays() -> None:
    t = np.arange(4 * RATE) / RATE
    hiss = 0.01 * np.random.default_rng(1).standard_normal(t.size)
    tone = np.sin(2 * np.pi * 200 * t)

    left = without_tones(tone + hiss, *CEILINGS["low5"])[RATE:-RATE]

    assert 0.8 * np.std(hiss) < np.std(left) < 1.3 * np.std(hiss)
    assert cause({"now": 0.0, "low5": 0.0, "low": 0.0, "mid": 0.0, "any": 0.0}) == "airy noise"
