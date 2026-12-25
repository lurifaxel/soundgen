"""Ear microphones correct wrong paths; badly wrong ones leave the speakers silent."""

from __future__ import annotations

import numpy as np

from noise_cancelling import simulate_setups as sim


def test_following_settles_on_roughly_right_paths_and_stays_silent_on_opposite_ones() -> None:
    paths = np.array([[1.0, 0.3j], [0.2, 0.8]], dtype=complex)
    noise = np.array([1.0, -0.5j])
    commands = sim.follow(paths, noise, paths * np.exp(0.5j), limit=10.0)
    assert sim.ears_db(noise, paths, commands)[1] > 25.0
    assert not np.any(sim.follow(paths, noise, -paths, limit=10.0))
