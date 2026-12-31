"""A tone that swells and wanders is foretold nearer than its latest reading; a steady one in hiss is left alone."""

import numpy as np

from noise_cancelling.solve.foretell import Foretell

STEP, LEAD = 0.1, 0.34


def misses(noise_at, hiss: float) -> tuple[float, float]:
    """Mean square miss `LEAD` ahead, of what `Foretell` says and of the smoothed reading."""
    rng, foretell = np.random.default_rng(1), Foretell()
    held, said, smoothed = None, 0.0, 0.0
    for k in range(400):
        reading = np.array([noise_at(k * STEP)]) + hiss * (rng.standard_normal() + 1j * rng.standard_normal())
        held = reading if held is None else held + 0.3 * (reading - held)
        aimed = foretell.ahead(k * STEP, reading, held, LEAD)
        if k > 100:
            truth = noise_at(k * STEP + round(LEAD / STEP) * STEP)
            said += abs(aimed[0] - truth) ** 2
            smoothed += abs(held[0] - truth) ** 2
    return said, smoothed


def test_a_swelling_wandering_tone_is_foretold() -> None:
    said, smoothed = misses(lambda t: (1 + 0.6 * np.sin(4.0 * t)) * np.exp(1j * 0.8 * np.sin(1.3 * t)), 0.01)
    assert said < 0.3 * smoothed


def test_a_steady_tone_in_hiss_is_not_made_worse() -> None:
    said, smoothed = misses(lambda t: 1.0 + 0j, 0.1)
    assert said < 1.1 * smoothed
