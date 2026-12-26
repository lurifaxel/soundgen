"""Aim at ears that have moved, from measurements taken at a few head positions.

Hold the head still at a position, measure both ears with the phone (`ear_session.learn_ear`),
and do that again a few centimetres away. `aim_for` (or `reaim`, for running followers) then blends
those measurements according to how far the camera says the head has moved (`see/track.py`,
`moved_left` and `moved_right`).

Positions are `moved` from the first one, in metres: x to the right, y towards the screen, z up.
Along each direction the blend follows a straight line through the measurements, and it never
reaches past the outermost ones. A direction in which nothing was measured is ignored.

`HeadAim` does this while cancelling, and falls silent where the measurements say nothing: the app
cannot hear the ears, and far from where they were measured the anti-tones can be louder than none.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from noise_cancelling.solve.ear_aim import EarResponse, aim

OUTSIDE_M = 0.03  # how far past the outermost measured positions the head may be, sideways or forward
UNSEEN_CORRECTIONS = 5  # without the camera seeing the face for this many, about 3 s, it falls silent


@dataclass(frozen=True)
class MeasuredPosition:
    offset: np.ndarray  # where the head was, from the first position
    tones: list[list[EarResponse]]  # for each tone, the left ear and the right ear


def aim_for(positions: list[MeasuredPosition], moved: np.ndarray, noise: list[complex], limit: float,
            caution: float = 0.0) -> list[np.ndarray]:
    """One aim per tone for a head that has `moved`, to assign to each `EarFollower.aim`.

    `noise` is each tone's present level at the MacBook microphone, as `ear_aim.aim` takes it.
    """
    return [aim(ears, level, limit, caution) for ears, level in zip(ears_at(positions, moved), noise, strict=True)]


def ears_at(positions: list[MeasuredPosition], moved: np.ndarray) -> list[list[EarResponse]]:
    """What the ears would hear there, for each tone: left and right."""
    weights = blend_weights(np.array([p.offset for p in positions]), np.asarray(moved))
    tones = len(positions[0].tones)
    sides = range(len(positions[0].tones[0]))  # both ears, or the one that is aimed at
    return [[_blend([p.tones[tone][side] for p in positions], weights) for side in sides] for tone in range(tones)]


def blend_weights(offsets: np.ndarray, moved: np.ndarray) -> np.ndarray:
    """How much each measured position counts. The weights add up to one.

    This is a least-squares plane through the measurements, read at `moved` once that has been
    brought inside the range that was measured.
    """
    inside = np.clip(moved, offsets.min(axis=0), offsets.max(axis=0))
    middle = offsets.mean(axis=0)
    return 1.0 / len(offsets) + (inside - middle) @ np.linalg.pinv(offsets - middle, rcond=1e-6)


def _blend(responses: list[EarResponse], weights: np.ndarray) -> EarResponse:
    noise = complex(weights @ np.array([r.noise for r in responses]))
    return EarResponse(noise, weights @ np.array([r.paths for r in responses]))


def reaim(followers: list, positions: list[MeasuredPosition], moved: np.ndarray) -> None:
    """Point each tone's `EarFollower` at where the ears are now."""
    if any(follower.level == 0.0 for follower in followers):
        return  # not started: there is no noise level to aim for
    noise = [follower.level for follower in followers]
    limit = followers[0].limit
    caution = getattr(followers[0], "caution", 0.0)
    for follower, wanted in zip(followers, aim_for(positions, moved, noise, limit, caution), strict=True):
        follower.aim = wanted


class HeadAim:
    """What `ear_session.follow` calls after each correction to keep the aim on the head.

    `offset` says which way the head has moved, or None while the camera cannot tell; `tell`
    gets a line when the anti-tones are turned off for the head's sake, and when they come back.
    """

    def __init__(self, positions: list[MeasuredPosition], offset: Callable[[], np.ndarray | None],
                 tell: Callable[[str], object] = print) -> None:
        self.positions, self.offset, self.tell = positions, offset, tell
        self.unseen = 0
        self.quiet = ""  # why the anti-tones are off, if they are
        self.holding = False  # keep on through a lost face: the phone at an ear can hide it for a check
        self.fade_m = 0.0  # past OUTSIDE_M, the anti-tones weaken over this far instead of stopping at once

    def __call__(self, followers: list) -> None:
        moved = self.offset()
        self.unseen = self.unseen + 1 if moved is None else 0
        if moved is None:
            if self.unseen >= UNSEEN_CORRECTIONS and not self.holding:
                self._hush(followers, "the camera cannot see your face")
            elif self.quiet:
                self._hush(followers, self.quiet)
        elif (past := outside(self.positions, moved) - OUTSIDE_M) > self.fade_m:
            self._hush(followers, "your head is outside where the ears were measured")
        else:
            if self.quiet:
                self.tell("the anti-tones are on again")
                self.quiet = ""
            reaim(followers, self.positions, moved)
            if past > 0.0:
                for follower in followers:
                    follower.aim = follower.aim * (1.0 - past / self.fade_m)

    def _hush(self, followers: list, why: str) -> None:
        if why != self.quiet:
            self.tell(f"anti-tones off for now: {why}")
            self.quiet = why
        for follower in followers:
            follower.aim = np.zeros(2, dtype=complex)


def outside(positions: list[MeasuredPosition], moved: np.ndarray) -> float:
    """How far the head is past the measured positions, seen from above, in metres."""
    offsets = np.array([p.offset for p in positions])[:, :2]
    flat = np.asarray(moved)[:2]
    return float(np.linalg.norm(flat - np.clip(flat, offsets.min(axis=0), offsets.max(axis=0))))
