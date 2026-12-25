"""The ear compared with the MacBook: what a change in it allows."""

from __future__ import annotations

import numpy as np

from noise_cancelling.first_run.outlook import ratio_note
from noise_cancelling.ratio_change import SR, limit_db, quiet_level
from noise_cancelling.solve.ear_aim import EarResponse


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


def test_a_run_says_so_only_when_the_ratio_moved_enough_to_matter():
    ears = [EarResponse(noise=0.8 + 0j, paths=np.zeros(2, dtype=complex))]

    assert ratio_note("right", ears, [0.8], [1.0]) == ""
    assert "moved +6.0 dB" in ratio_note("right", ears, [1.6], [1.0])
    assert ratio_note("right", ears, [1.6], [0.0]) == ""
