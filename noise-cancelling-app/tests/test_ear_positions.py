"""Blending the ear measurements of several head positions."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

from noise_cancelling.live_ears_aim import Pointer
from noise_cancelling.solve.ear_aim import EarResponse
from noise_cancelling.solve.ear_positions import (
    UNSEEN_CORRECTIONS,
    HeadAim,
    MeasuredPosition,
    aim_for,
    blend_weights,
    ears_at,
    turn_down_high_tones,
)

CROSS = np.array([(0, 0, 0), (-0.08, 0, 0), (0.08, 0, 0), (0, -0.08, 0), (0, 0.08, 0)])


def position(offset, noise: complex) -> MeasuredPosition:
    ear = EarResponse(noise, np.array([1.0 + 0j, 0.5j]))
    other = EarResponse(noise * 1j, np.array([0.5j, 1.0 + 0j]))
    return MeasuredPosition(np.array(offset, dtype=float), [[ear, other]])


def test_one_measured_position_is_used_wherever_the_head_goes():
    assert blend_weights(CROSS[:1], np.array([0.1, 0.1, 0.1])) == pytest.approx([1.0])


def test_between_two_positions_the_measurements_are_blended():
    positions = [position((0, 0, 0), 1.0), position((0.08, 0, 0), 3.0)]

    ((left, _),) = ears_at(positions, np.array([0.02, 0.05, -0.01]))  # only the sideways part was measured

    assert left.noise == pytest.approx(1.5)


def test_it_does_not_reach_past_what_was_measured():
    positions = [position((0, 0, 0), 1.0), position((0.08, 0, 0), 3.0)]

    ((left, _),) = ears_at(positions, np.array([0.3, 0.0, 0.0]))

    assert left.noise == pytest.approx(3.0)


@pytest.mark.parametrize("moved", [(0, 0, 0), (0.03, -0.05, 0.02), (-0.2, 0.2, 0)])
def test_the_weights_add_up_to_one(moved):
    assert blend_weights(CROSS, np.array(moved, dtype=float)).sum() == pytest.approx(1.0)


def test_something_that_changes_evenly_across_the_desk_is_read_off_exactly():
    positions = [position(p, 1.0 + 2.0 * p[0] - 3.0 * p[1]) for p in CROSS]

    ((left, _),) = ears_at(positions, np.array([0.04, -0.03, 0.0]))

    assert left.noise == pytest.approx(1.0 + 0.08 + 0.09)


def test_each_tone_gets_an_aim_that_can_be_given_to_its_follower():
    (command,) = aim_for([position((0, 0, 0), 0.02)], np.zeros(3), [1.0], limit=1.0)

    ears = np.array([[1.0, 0.5j], [0.5j, 1.0]])
    assert ears @ command == pytest.approx(-np.array([0.02, 0.02j]))


@pytest.mark.parametrize("tilt_deg, size", [(20.0, 1.0), (-15.0, 0.8), (0.0, 1.3)])
def test_a_camera_with_the_wrong_lid_angle_or_size_blends_the_same(tilt_deg, size):
    places = 0.08 * np.array([(0, 0, 0), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)])
    moved = np.array((0.05, 0.02, 0.0))
    angle = np.radians(tilt_deg)
    wrong = size * np.array([(1, 0, 0), (0, np.cos(angle), -np.sin(angle)), (0, np.sin(angle), np.cos(angle))])

    assert blend_weights(places @ wrong.T, wrong @ moved) == pytest.approx(blend_weights(places, moved))


class Follower:
    def __init__(self) -> None:
        self.level, self.limit, self.aim = 1.0, 1.0, None


def head_aim(seen: list):
    """Run a `HeadAim` over what the camera says, one entry per correction; None is a lost face."""
    followers, told = [Follower()], []
    positions = [position((-0.08, 0, 0), 0.02), position((0.08, 0, 0), 0.04)]
    readings = iter(seen)
    again = HeadAim(positions, lambda: next(readings), told.append)
    aims = []
    for _ in seen:
        again(followers)
        aims.append(None if followers[0].aim is None else float(np.abs(followers[0].aim).sum()))
    return aims, told


def test_a_face_lost_for_a_moment_keeps_the_aim_and_for_longer_silences_it():
    here = np.zeros(3)

    aims, told = head_aim([here] + [None] * (UNSEEN_CORRECTIONS + 2) + [here])

    assert all(a == aims[0] for a in aims[:UNSEEN_CORRECTIONS])
    assert aims[UNSEEN_CORRECTIONS] == aims[-2] == 0.0
    assert aims[-1] == pytest.approx(aims[0])
    assert len(told) == 2 and "cannot see your face" in told[0]


def test_a_quick_move_past_the_measured_places_silences_it_until_the_head_is_back():
    far, near = np.array([0.2, 0.0, 0.0]), np.array([0.09, 0.0, 0.0])

    aims, told = head_aim([np.zeros(3), far, None, near])

    assert aims[1] == aims[2] == 0.0 and aims[3] > 0.0  # a face lost out there does not turn it on again
    assert "outside" in told[0]


def test_a_hold_with_another_common_phase_blends_the_same() -> None:
    one = EarResponse(1.0 + 0.5j, np.array([0.5, 0.2j]))
    turned = EarResponse(one.noise * np.exp(2.0j), one.paths * np.exp(2.0j))
    places = [MeasuredPosition(np.array([0.0, 0.0, 0.0]), [[one]]),
              MeasuredPosition(np.array([0.1, 0.0, 0.0]), [[turned]])]
    halfway = ears_at(places, np.array([0.05, 0.0, 0.0]))[0][0]
    assert halfway.noise == pytest.approx(one.noise) and np.allclose(halfway.paths, one.paths)


def test_high_tones_are_turned_down_as_the_head_leaves_and_come_back() -> None:
    followers = [SimpleNamespace(aim=np.array([1.0 + 0j, 1.0])) for _ in range(2)]
    assert turn_down_high_tones(followers, [300.0, 900.0], 0.02) == [1.0, 1.0]
    assert turn_down_high_tones(followers, [300.0, 900.0], 0.2) == [1.0, 0.0]
    assert not followers[1].aim.any() and followers[0].aim[0] == 1.0
    turn_down_high_tones(followers, [300.0, 900.0], 0.02)  # back again: all of it, not a share of a share
    assert followers[1].aim[0] == 1.0
    followers[1].aim = np.array([2.0 + 0j, 0.0])  # aimed anew while turned down
    share = turn_down_high_tones(followers, [300.0, 900.0], 0.08)[1]
    assert 0.0 < share < 1.0 and followers[1].aim[0] == 2.0 * share


def test_the_pointer_turns_high_tones_down_by_what_the_camera_sees() -> None:
    seen, said = [np.zeros(3)], []
    session = SimpleNamespace(head=SimpleNamespace(offset=lambda: seen[0]), aimed="b", say=said.append,
                              positions=[MeasuredPosition(np.zeros(3), [])], rig=SimpleNamespace(frequencies=[800.0]))
    point, followers = Pointer(session), [SimpleNamespace(aim=np.array([1.0 + 0j, 1.0]), level=1.0)]
    for offset, expected in (((0.0, 0.02, 0.0), 1.0), ((0.15, 0.0, 0.0), 0.0), (None, 0.0), ((0.0, 0.0, 0.0), 1.0)):
        seen[0] = None if offset is None else np.array(offset)
        point(followers)
        assert followers[0].aim[0] == expected
    assert len([words for words in said if "turned down" in words]) == 1
