"""Speakers too weak for the noise are held by the cap and leave the ears loud."""

from __future__ import annotations

import numpy as np

from noise_cancelling import simulate_next_try as sim


def test_weak_speakers_are_held_by_the_cap() -> None:
    noise = np.array([7e-4, 7e-4j])
    paths = np.array([[0.02, 0.002], [0.002, 0.02]], dtype=complex)
    strong, strong_share = sim.cancel(noise, paths, (noise, paths), np.random.default_rng(1))
    weak, weak_share = sim.cancel(noise, paths / 10, (noise, paths / 10), np.random.default_rng(1))
    assert strong > 8.0 and strong_share < 1.0
    assert weak < 2.0 and weak_share > 0.99
