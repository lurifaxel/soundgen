"""A check's figures without the moments an anti-tone was ramping or silenced, in all and tone by tone."""

import numpy as np

from noise_cancelling import live_ears_measure as measure


def test_silenced_moments_are_left_out() -> None:
    off = np.array([[1.0, 0.5, 0.2]] * 4)
    on = np.array([[1.0, 0.5, 0.2], [0.1, 0.25, 0.2], [0.1, 0.25, 0.2], [1.0, 0.5, 0.2]])
    played = np.array([[0.0, 1.0, 0.0], [1.0, 1.0, 0.0], [0.9, 1.0, 0.0], [0.3, 1.0, 0.0]])

    apart = measure._steady(off, on, played)

    assert np.isclose(apart["tones_db"][0], 20.0) and apart["tones_db"][2] is None
    assert apart["steady_db"] > measure._gain(off, on) + 3.0
    assert apart["steady_share"] == [0.5, 1.0, 0.0]
