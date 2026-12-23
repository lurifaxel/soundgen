import numpy as np
import pytest

from noise_cancelling.room.estimate import from_many_noises, from_this_noise
from noise_cancelling.simulate_ears import Scene
from noise_cancelling.simulate_estimates import METHODS, PHONE_PLACES, Trial, compare


def _random(*shape: int) -> np.ndarray:
    rng = np.random.default_rng(3)
    return rng.normal(size=shape) + 1j * rng.normal(size=shape)


def test_one_measurement_is_enough_for_the_same_noise_at_any_level_and_moment() -> None:
    microphones, ears = _random(2), _random(2, 1)[:, 0] + 1.0
    table = from_this_noise(microphones, ears)
    later = 0.3 * np.exp(2.1j)

    assert table @ (later * microphones) == pytest.approx(later * ears)


def test_many_noises_reveal_a_fixed_relation() -> None:
    truth, microphones = _random(2, 2), _random(2, 50)

    assert from_many_noises(microphones, truth @ microphones, doubt=1e-6) == pytest.approx(truth, abs=1e-6)


def test_unrelated_sound_is_estimated_as_nearly_nothing() -> None:
    sound = _random(3, 4000)

    assert np.abs(from_many_noises(sound[:1], sound[1:])).max() < 0.1


def _medians(phone: str = "desk", **changes) -> dict[str, float]:
    trial = Trial(Scene(headroom_db=40.0), PHONE_PLACES[phone], examples=10, **changes)
    return {str(r["strategy"]): float(r["median_db"]) for r in compare(trial, [200.0], rooms=5)}


def test_measuring_this_noise_at_the_ears_beats_every_guess() -> None:
    result = _medians()
    best = result.pop("this noise, phone")

    assert best > 10.0
    assert best > max(result.values()) + 6.0


def test_a_perfect_measurement_and_a_still_head_silence_the_ears() -> None:
    assert _medians(moved_m=0.0, error=0.0)["this noise, phone"] == 60.0


def test_the_phone_is_a_better_stand_in_beside_the_head() -> None:
    assert _medians("head")["phone only"] > _medians("desk")["phone only"] + 3.0


def test_every_method_is_reported() -> None:
    assert tuple(_medians()) == METHODS
