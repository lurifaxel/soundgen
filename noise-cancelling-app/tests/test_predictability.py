"""The ceiling on cancelling: all of a steady tone, none of a hiss."""

from __future__ import annotations

import numpy as np

from noise_cancelling.predictability import as_heard, reducible_db


def test_a_tone_can_be_taken_away_and_a_hiss_cannot():
    t = np.arange(20 * 48000) / 48000
    hiss = np.random.default_rng(1).standard_normal(t.size)

    tone = as_heard(np.sin(2 * np.pi * 200.0 * t) + 0.001 * hiss, 48000)

    assert reducible_db(tone, 200.0) > 20.0
    assert reducible_db(as_heard(hiss, 48000), 200.0) < 0.5
    assert reducible_db(as_heard(hiss, 48000), 10.0) < 1.0
