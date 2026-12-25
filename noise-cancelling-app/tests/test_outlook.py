import numpy as np
import pytest

from noise_cancelling.first_run.outlook import call, expected_db, verdict
from noise_cancelling.solve.ear_aim import EarResponse


def test_an_ear_the_speakers_barely_reach_is_expected_to_gain_little() -> None:
    noise = np.array([1.0 + 0j])
    strong = [EarResponse(1.0, np.array([0.1, 0.0]))]
    weak = [EarResponse(1.0, np.array([0.0, 0.01]))]

    left, right = expected_db([strong, weak], noise, limit=200.0)
    assert left == right == 20.0

    left, right = expected_db([strong, weak], noise, limit=25.0 / 2.0)  # the right ear needs 100

    assert left == 20.0
    assert right == pytest.approx(-20.0 * np.log10(1 - 0.01 * 12.5))
    assert "speakers, too weak" in verdict("right", right, 1.0)
    assert "something else" in verdict("left", left, 3.0)
    assert "about what" in verdict("left", left, 15.0)


def test_a_pass_needs_every_reading_at_the_goal() -> None:
    assert call(9.0, [8.0, 9.0, 11.0]).startswith("passes")
    assert call(9.0, [5.0, 9.0, 14.0]).startswith("too close")
    assert call(3.0, [2.0, 3.0, 7.0]).startswith("below")
