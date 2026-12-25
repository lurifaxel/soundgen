"""The ear compared with the MacBook: what a change in it allows."""

from __future__ import annotations

import numpy as np

from noise_cancelling.ratio_change import SR, limit_db, quiet_level


def test_a_ratio_that_doubled_allows_6_db():
    assert abs(limit_db(2.0) - 6.0) < 0.1
    assert limit_db(1.0) > 30.0


def test_the_level_comes_only_from_windows_with_nothing_played():
    times = np.arange(6 * SR) / SR
    audio = np.zeros((len(times), 3), dtype=np.float32)
    audio[:, 0] = 1e-3 * np.cos(2 * np.pi * 400.0 * times)
    audio[3 * SR:, 0] *= 10.0
    audio[3 * SR:, 1] = 0.01

    assert abs(quiet_level(audio, 3 * SR, 400.0) - 1e-3) < 1e-5
