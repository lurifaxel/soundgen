"""The guided check of the camera against a ruler, without a camera."""

from __future__ import annotations

import numpy as np
import pytest

from noise_cancelling.see.pose import Viewer
from noise_cancelling.see.ruler_check import FRAMES, STEPS, check, look

START = np.array([(-0.07, -0.55, 0.3), (0.07, -0.55, 0.3)])


def test_each_step_is_compared_with_what_was_asked():
    places = iter([START] + [START + np.array(wanted) * 0.8 for _, wanted in STEPS])
    told = []

    results = check(lambda: next(places), ask=lambda words: None, tell=told.append)

    assert [r["off_cm"] for r in results] == pytest.approx([2.0, 2.0, 2.0, 2.0, 0.0])
    assert "+8.0 cm right" in told[0]
    assert len(told) == len(STEPS)


def test_a_head_that_moved_during_the_check_is_reported():
    wobbled = START + np.array((0.03, 0.0, 0.0))
    places = iter([START] + [START + np.array(wanted) for _, wanted in STEPS[:-1]] + [wobbled])
    told = []

    check(lambda: next(places), ask=lambda words: None, tell=told.append)

    assert "your head moved" in told[-1]


def test_no_face_ends_with_a_plain_message():
    with pytest.raises(SystemExit, match="no face"):
        look(iter([None] * (FRAMES * 20)), Viewer())
