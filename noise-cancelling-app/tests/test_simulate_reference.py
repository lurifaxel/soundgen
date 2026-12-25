"""A reference microphone helps only if it hears the noise earlier than the delay."""

from __future__ import annotations

import numpy as np

from noise_cancelling import simulate_reference as sim


def _db(lead_ms: float, delay_ms: float) -> float:
    """Free space: the noise reaches the ears `lead_ms` after the microphone, the speakers 1 ms after playing."""
    shift = lambda ms: np.exp(-2j * np.pi * sim.FREQUENCIES * ms / 1000.0)  # noqa: E731
    mic = np.ones(len(sim.FREQUENCIES), dtype=complex)
    ears = np.stack([shift(lead_ms), shift(lead_ms)], axis=1)
    speakers = shift(1.0)[:, None, None] * np.eye(2)
    power = sim.fan_rush()
    filters, floor = sim.best_filters(mic, ears, speakers, power, delay_ms / 1000.0)
    return sim.band_db(mic, ears, speakers, filters, floor, power)[-1]


def test_a_rush_is_cancelled_only_when_the_lead_covers_the_delay() -> None:
    assert _db(lead_ms=10.0, delay_ms=3.0) > 15.0
    assert _db(lead_ms=3.0, delay_ms=30.0) < 1.0
