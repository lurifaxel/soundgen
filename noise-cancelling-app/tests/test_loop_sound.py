"""A steady tone runs on unbroken past the end of a recording; one that changes, and noise, are only repeated."""

import numpy as np

from noise_cancelling.loop_sound import continued, steady_tones

RATE = 8_000
TIMES = np.arange(30 * RATE) / RATE
SHORT = 10 * RATE


def hiss() -> np.ndarray:
    return 0.3 * np.random.default_rng(1).standard_normal(TIMES.size)


def test_a_steady_tone_has_no_seam() -> None:
    tone = np.sin(2 * np.pi * 99.942 * TIMES + 1.0)
    noise = (tone + hiss())[:SHORT]

    longer = continued(noise, TIMES.size, RATE)

    assert np.allclose(longer[:SHORT], noise)
    assert np.std(longer - tone) < 1.1 * np.std(hiss())  # repeating as it is would leave a tone's worth more


def test_changing_tones_and_noise_are_left_alone() -> None:
    swelling = (1 + 0.5 * np.sin(2 * np.pi * 0.15 * TIMES)) * np.sin(2 * np.pi * 150 * TIMES)
    gliding = np.sin(2 * np.pi * (150 * TIMES + 0.02 * TIMES**2))

    for sound in (swelling + hiss(), gliding + hiss(), hiss()):
        assert steady_tones(sound[:SHORT], RATE) == []
