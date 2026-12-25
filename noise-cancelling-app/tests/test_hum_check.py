"""The listening-only hum check, on made-up sounds."""

import numpy as np
import pytest

from noise_cancelling.listen.hum_check import SAMPLE_RATE, check, demo, in_words

T = np.arange(8 * SAMPLE_RATE) / SAMPLE_RATE


def hiss(level: float) -> np.ndarray:
    return level * np.random.default_rng(3).standard_normal(T.size)


def tone(hz, level: float = 0.01) -> np.ndarray:
    return level * np.sin(2 * np.pi * hz * T)


def test_a_hum_is_found_with_a_range_per_tone():
    result = check(demo(8.0))
    assert [round(t.frequency_hz) for t in result.tones if t.steady] == [100, 200]
    low, high = result.overall_db
    assert 3.0 <= low < high <= 15.0
    assert in_words(result).startswith("Yes")


def test_a_rush_has_nothing_to_reduce():
    result = check(hiss(0.01))
    assert not result.tones and result.overall_db == (0.0, 0.0)
    assert "No steady hum" in in_words(result)


def test_a_small_tone_under_a_loud_rush_is_not_oversold():
    result = check(tone(150.0, 0.001) + hiss(0.01))
    assert result.overall_db[1] < 2.0
    assert "hardly notice" in in_words(result)


def test_a_tone_that_comes_and_goes_is_not_promised():
    result = check(tone(300.0) * np.where(T < 4.0, 1.0, 0.2) + hiss(0.0002))
    assert [t.steady for t in result.tones] == [False]
    assert "come and go or wander" in in_words(result)


def test_a_wandering_pitch_is_not_promised():
    result = check(0.01 * np.sin(2 * np.pi * (300.0 * T + 0.5 * T**2)) + hiss(0.0002))  # 300 to 308 Hz
    assert not any(t.steady for t in result.tones)


def test_silence_says_so():
    with pytest.raises(ValueError, match="Nothing was heard"):
        check(np.zeros(8 * SAMPLE_RATE))
