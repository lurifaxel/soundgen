"""Aim at ears that have moved, from measurements taken at a few head positions.

Hold the head still at a position, measure both ears with the phone (`ear_session.learn_ear`),
and do that again a few centimetres away. `aim_for` (or `reaim`, for running followers) then blends
those measurements according to how far the camera says the head has moved (`see/track.py`,
`moved_left` and `moved_right`).

Positions are `moved` from the first one, in metres: x to the right, y towards the screen, z up.
Along each direction the blend follows a straight line through the measurements, and it never
reaches past the outermost ones. A direction in which nothing was measured is ignored.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from noise_cancelling.solve.ear_aim import EarResponse, aim


@dataclass(frozen=True)
class MeasuredPosition:
    offset: np.ndarray  # where the head was, from the first position
    tones: list[list[EarResponse]]  # for each tone, the left ear and the right ear


def aim_for(positions: list[MeasuredPosition], moved: np.ndarray, noise: list[complex], limit: float
            ) -> list[np.ndarray]:
    """One aim per tone for a head that has `moved`, to assign to each `EarFollower.aim`.

    `noise` is each tone's present level at the MacBook microphone, as `ear_aim.aim` takes it.
    """
    return [aim(ears, level, limit) for ears, level in zip(ears_at(positions, moved), noise, strict=True)]


def ears_at(positions: list[MeasuredPosition], moved: np.ndarray) -> list[list[EarResponse]]:
    """What the ears would hear there, for each tone: left and right."""
    weights = blend_weights(np.array([p.offset for p in positions]), np.asarray(moved))
    tones = len(positions[0].tones)
    return [[_blend([p.tones[tone][side] for p in positions], weights) for side in (0, 1)] for tone in range(tones)]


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
    for follower, wanted in zip(followers, aim_for(positions, moved, noise, limit), strict=True):
        follower.aim = wanted
