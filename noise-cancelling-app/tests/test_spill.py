"""A faint tone's wandering readings are not distortion. A real gain on a tone is."""

import numpy as np
import pytest

from noise_cancelling.ear_session import MAX_SPILL
from noise_cancelling.solve.spill import spill_shares

# A recorded run: an 800 Hz tone, and a 100 Hz hum so faint that its readings are mostly noise.
# Silent, with the 800 Hz anti-tone playing, silent: at full level twice, half and a quarter.
TONE = 0.00097 + 0.00042j
HUM = [(1.04e-4 - 3.8e-5j, 7.8e-5 - 5.4e-5j, 1.09e-4 - 5.6e-6j),
       (2.33e-4 + 4.6e-5j, 4.6e-5 + 3.05e-4j, 8.7e-5 + 7.0e-5j),
       (5.0e-5 + 8.9e-5j, 2.2e-5 + 8.9e-5j, -1.48e-4 + 1.96e-4j),
       (-3.7e-4 - 4.5e-5j, -7.0e-5 - 4.0e-5j, -6.9e-5 - 4.1e-5j)]


def shares(hum: tuple[complex, complex, complex]) -> np.ndarray:
    before, during, after = (np.array([TONE, reading]) for reading in hum)
    return spill_shares(before, during, after, np.zeros(2))


def test_a_faint_hum_that_wanders_is_not_taken_for_distortion() -> None:
    full_level = np.minimum(shares(HUM[0]), shares(HUM[1]))  # the session takes the lower of two
    assert full_level.max() <= MAX_SPILL
    assert shares(HUM[2]).max() <= MAX_SPILL
    assert shares(HUM[3]).max() <= MAX_SPILL


@pytest.mark.parametrize("level", [1.0, 0.3])
def test_what_spills_onto_a_steady_tone_is_still_seen(level: float) -> None:
    noise = np.array([TONE, level * TONE])
    during = noise + np.array([0.0, 0.3 * level * TONE])
    assert spill_shares(noise, during, noise, np.zeros(2))[1] == pytest.approx(0.3)


def test_much_spilling_onto_a_faint_tone_is_still_seen() -> None:
    noise = np.array([TONE, 0.05 * TONE])
    assert spill_shares(noise, noise + np.array([0.0, 0.2 * TONE]), noise, np.zeros(2))[1] > MAX_SPILL
