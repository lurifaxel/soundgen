"""The guided check of the camera against a ruler, without a camera."""

from __future__ import annotations

import numpy as np
import pytest

from noise_cancelling.see.camera import Mount
from noise_cancelling.see.pose import Viewer
from noise_cancelling.see.ruler_check import FRAMES, STEPS, check, fit_tilt_and_size, look

START = np.array([(-0.07, -0.55, 0.3), (0.07, -0.55, 0.3)])


def test_each_step_is_compared_with_what_was_asked():
    places = iter([START] + [START + np.array(wanted) * 0.8 for _, wanted in STEPS])
    told = []

    results = check(lambda: next(places), ask=lambda words: None, tell=told.append)

    assert [r["off_cm"] for r in results] == pytest.approx([2.0, 2.0, 2.0, 2.0, 0.0])
    assert "+8.0 cm right" in told[0]
    assert len(told) == len(STEPS) + 1  # a line for each step, and the summary


def test_a_head_that_moved_during_the_check_is_reported():
    wobbled = START + np.array((0.03, 0.0, 0.0))
    places = iter([START] + [START + np.array(wanted) for _, wanted in STEPS[:-1]] + [wobbled])
    told = []

    check(lambda: next(places), ask=lambda words: None, tell=told.append)

    assert "your head moved" in told[-1]


def test_the_slides_themselves_show_the_lid_angle_and_the_size():
    assumed, true = Mount(110.0), Mount(123.0)
    as_seen = assumed.axes() @ true.axes().T  # how a movement comes out with the wrong lid angle
    places = iter([START] + [START + 0.8 * as_seen @ np.array(wanted) for _, wanted in STEPS])
    told = []

    results = check(lambda: next(places), ask=lambda words: None, tell=told.append)
    tilt_deg, size = fit_tilt_and_size(results)

    assert assumed.lid_deg + tilt_deg == pytest.approx(true.lid_deg, abs=0.5)
    assert size == pytest.approx(0.8, abs=0.01)
    assert max(r["fitted_off_cm"] for r in results) <= 0.1
    assert "at most 0.0 cm" in told[-1] or "at most 0.1 cm" in told[-1]


def test_a_mac_that_was_not_moved_is_reported_without_a_crash():
    told = []

    check(lambda: START, ask=lambda words: None, tell=told.append)

    assert "hardly any movement" in told[-1]


def test_no_face_ends_with_a_plain_message():
    with pytest.raises(SystemExit, match="no face"):
        look(iter([None] * (FRAMES * 20)), Viewer())
