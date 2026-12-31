import numpy as np

from noise_cancelling.limit import RATE, held_out, limit_db


def test_a_steady_tone_is_bounded_by_the_head_and_hiss_by_nothing_to_foretell():
    times = np.arange(20 * RATE) / RATE
    tone = np.sin(2 * np.pi * 150.0 * times)
    hiss = np.random.default_rng(1).standard_normal(times.size)
    assert 14.0 < limit_db(tone, 200.0) < 16.0  # what a head 2 to 4 cm off still gets at 150 Hz
    assert limit_db(hiss, 52.0) < 0.2
    assert limit_db(np.sin(2 * np.pi * 50.0 * times), 0.0) < 0.1  # below the speakers


def test_a_third_of_the_recordings_is_held_out():
    assert held_out("491751")
    assert not held_out("268220") and not held_out("535945")
