"""The aim goes where the head is about to be, and is played at once."""

from __future__ import annotations

import numpy as np

from noise_cancelling.first_run.camera import FARTHEST_M, HeadPosition
from noise_cancelling.solve.ear_aim import Reference
from noise_cancelling.solve.ear_follow import FOLLOWING, EarFollower

FRAME = 1.0 / 12.0
EARS = np.array([[-0.07, 0.5, 0.3], [0.07, 0.5, 0.3]])


def seen(speed_m_s: float, jitter_m: float = 0.0) -> tuple[HeadPosition, float]:
    """A head that sat still and then went to the right for a second. Gives the time of the last sighting."""
    head, rng, at = HeadPosition(), np.random.default_rng(1), 0.0
    for i in range(40):
        at = i * FRAME
        moved = max(0.0, at - 27 * FRAME) * speed_m_s
        head.add(at, EARS + [moved, 0.0, 0.0] + rng.normal(scale=jitter_m, size=3))
    return head, at


def test_a_moving_head_is_aimed_at_ahead_of_it_where_the_median_trails() -> None:
    head, now = seen(0.1)
    true = (now - 27 * FRAME) * 0.1

    assert head.offset(now)[0] < true - 0.04  # the median of the last 15 sightings
    assert true + 0.01 < head.ahead(now)[0] < true + 0.03  # where it will be 0.2 s on


def test_a_still_head_is_not_carried_off_by_jitter_and_a_fast_one_not_far() -> None:
    head, now = seen(0.0, jitter_m=0.001)
    assert np.linalg.norm(head.ahead(now)) < 0.004

    head, now = seen(1.0)
    assert head.ahead(now)[0] <= (now - 27 * FRAME) * 1.0 + FARTHEST_M


def test_a_face_not_seen_for_a_while_gives_nothing() -> None:
    head, now = seen(0.1)

    assert head.ahead(now + 2.0) is None


def test_a_new_aim_is_played_at_once_on_the_noise_as_last_read() -> None:
    follower = EarFollower(Reference(np.array([0.1 + 0j, 0.1j]), 0.0), np.array([1.0 + 0j, 0.0]), 1.0)
    follower.state, follower.previous = FOLLOWING, (0.0, 0.02 + 0j)
    follower.aim = np.array([0.0, 0.5j])

    follower.turn()

    assert np.allclose(follower.commands(0.0), [0.0, 0.01j])
