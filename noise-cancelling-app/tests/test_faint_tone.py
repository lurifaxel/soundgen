"""A faint tone that seems to grow is dropped by itself. The loudest one still stops the run."""

from types import SimpleNamespace

import numpy as np
import pytest

from noise_cancelling.first_run.checks import RUNAWAY_UPDATES, Runaway, RunawayGuard


def follower(level: float):
    one = SimpleNamespace(level=level, previous=(0.0, level), lost="", muted=False)
    one.mute = lambda: setattr(one, "muted", True)
    return one


def guard() -> RunawayGuard:
    rig = SimpleNamespace(frequencies=[100.0, 125.0], play=lambda commands: None)
    return RunawayGuard(rig, lambda followers: None)


def test_a_faint_tone_that_grows_is_left_alone_and_the_loud_one_goes_on() -> None:
    loud, faint = follower(4.0), follower(1.0)
    faint.previous = (0.0, 2.0)
    check = guard()

    for _ in range(2 * RUNAWAY_UPDATES):
        check([loud, faint])

    assert faint.muted and not loud.muted


def test_the_loudest_tone_growing_still_stops_everything() -> None:
    loud, faint = follower(4.0), follower(1.0)
    loud.previous = (0.0, np.float64(8.0))
    check = guard()

    with pytest.raises(Runaway):
        for _ in range(RUNAWAY_UPDATES):
            check([loud, faint])
