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
# Guessing further out: what the straight line through the measurements says is left there, and no less than
# this share of the noise for each metre past. Silent from GIVE_UP_LEFT of the noise left, on again under BACK.
DOUBT_M, GIVE_UP_LEFT, BACK_LEFT = 0.35, 0.9, 0.8
NARROW_M = 0.04  # measured over less than this, a direction says nothing about further out
UNSEEN_GUESSING = 20  # corrections without the face, about 12 s, for which the last aim is kept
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


def ears_at(positions: list[MeasuredPosition], moved: np.ndarray,
            beyond: bool = False) -> list[list[EarResponse]]:
    """What the ears would hear there, for each tone: left and right. `beyond` follows the line past the measured."""
    weights = blend_weights(np.array([p.offset for p in positions]), np.asarray(moved), beyond)
    tones = len(positions[0].tones)
    sides = range(len(positions[0].tones[0]))  # both ears, or the one that is aimed at
    return [[_blend([p.tones[tone][side] for p in positions], weights) for side in sides] for tone in range(tones)]


def blend_weights(offsets: np.ndarray, moved: np.ndarray, beyond: bool = False) -> np.ndarray:
    """How much each measured position counts. The weights add up to one.

    This is a least-squares plane through the measurements, read at `moved` once that has been
    brought inside the range that was measured.
    """
    low, high = offsets.min(axis=0), offsets.max(axis=0)
    inside = np.clip(moved, low, high)
    if beyond:  # seen from above only, and only where the measurements span enough to say how it goes on
        wide = (high - low >= NARROW_M) & np.array([True, True, False])
        inside = np.where(wide, moved, inside)
    middle = offsets.mean(axis=0)
    return 1.0 / len(offsets) + (inside - middle) @ np.linalg.pinv(offsets - middle, rcond=1e-6)


def _blend(responses: list[EarResponse], weights: np.ndarray) -> EarResponse:
    """Each hold has a common phase of its own, the noise and both paths turned together, which the aim from one
    does not notice and a blend does. So each is first turned to where its paths lie closest to the first's."""
    turns = np.exp(1j * np.array([np.angle(np.vdot(r.paths, responses[0].paths)) for r in responses]))
    noise = complex(weights @ (turns * np.array([r.noise for r in responses])))
    return EarResponse(noise, weights @ (turns[:, None] * np.array([r.paths for r in responses])))


@dataclass
class Spots:
    """Many measured places of one ear."""

    places: np.ndarray  # a row each: where the camera saw the ear
    heard: np.ndarray  # places by tones by (noise, left speaker, right speaker)

    def first(self, count: int) -> Spots:
        return Spots(self.places[:count], self.heard[:count])


def ears_at_spots(spots: Spots, seen: np.ndarray, near: int = 1) -> list[EarResponse]:
    """What that ear would hear, tone by tone: the spot nearest to `seen`, or a blend of the `near` nearest, the
    closer the more. A straight line through all of them, as `ears_at` draws, cannot follow a short wave.
    """
    away = np.linalg.norm(spots.places - seen, axis=1)
    picked = np.argsort(away)[:near]
    weights = 1.0 / (away[picked] ** 2 + 1e-4)
    weights /= weights.sum()
    return [_blend([EarResponse(row[0], row[1:]) for row in spots.heard[picked, tone]], weights)
            for tone in range(spots.heard.shape[1])]


# Above this pitch, a tone is turned down as the head leaves the places where the ears were measured: its anti-tone
# then soon adds instead of taking away. The two figures are head movement times pitch, in cm x kHz, up to which the
# tone stays as it is and from which it is off (docs/experiments/2026-12-27_10-00_how_high_can_a_tone_go.md).
GUARDED_ABOVE_HZ = 500.0
FULL_CM_KHZ, OFF_CM_KHZ = 4.0, 10.0


def high_tone_share(frequency_hz: float, away_m: float) -> float:
    """How much of its anti-tone a tone keeps with the head `away_m` from where the ears were measured."""
    if frequency_hz <= GUARDED_ABOVE_HZ:
        return 1.0
    moved = away_m * 100.0 * frequency_hz / 1000.0
    return float(np.clip((OFF_CM_KHZ - moved) / (OFF_CM_KHZ - FULL_CM_KHZ), 0.0, 1.0))


def turn_down_high_tones(followers: list, frequencies_hz: list[float], away_m: float) -> list[float]:
    """Give each follower that share of its aim, and return the shares.

    Whoever sets `aim` anew sets it in full, so what was last set here is kept apart from that.
    """
    shares = [high_tone_share(hz, away_m) for hz in frequencies_hz]
    for follower, share in zip(followers, shares, strict=True):
        if getattr(follower, "turned_down", None) is not follower.aim:
            follower.full_aim = follower.aim
        follower.aim = follower.turned_down = share * follower.full_aim
    return shares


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
        self.guess = False  # past OUTSIDE_M, go on while the guess is decent, instead of falling silent
        self.past_m = 0.0  # how far past the measured positions the head is
        self.expected_db: float | None = None  # and, guessing there, how much quieter it may be
        self._said_past = 0.0

    def __call__(self, followers: list) -> None:
        moved = self.offset()
        self.unseen = self.unseen + 1 if moved is None else 0
        if moved is None:
            if self.unseen >= (UNSEEN_GUESSING if self.guess else UNSEEN_CORRECTIONS) and not self.holding:
                self._hush(followers, "the camera cannot see your face")
            elif self.quiet:
                self._hush(followers, self.quiet)
            elif self.guess and self.unseen == UNSEEN_CORRECTIONS:
                self.tell("the camera cannot see your face, so the aim stays where it was for now")
            return
        past = outside(self.positions, moved)
        self.past_m, self.expected_db = max(0.0, past - OUTSIDE_M), None
        if past <= OUTSIDE_M:
            if self._said_past:
                self.tell("back where your ears were measured")
                self._said_past = 0.0
            self._resume()
            reaim(followers, self.positions, moved)
        elif not self.guess:
            self._hush(followers, "your head is outside where the ears were measured")
        else:
            self._guess(followers, moved, past)

    def _guess(self, followers: list, moved: np.ndarray, past: float) -> None:
        """Further out than measured: keep the aim of the nearest measured place, if it still looks worth it."""
        reaim(followers, self.positions, moved)
        if any(follower.level == 0.0 for follower in followers):
            return
        there = ears_at(self.positions, moved, beyond=True)
        left = [abs(ear.noise + ear.paths @ follower.aim) ** 2
                for follower, pair in zip(followers, there, strict=True) for ear in pair]
        total = sum(abs(ear.noise) ** 2 for pair in there for ear in pair)
        share = max(float(np.sqrt(sum(left) / max(total, 1e-24))), self.past_m / DOUBT_M)
        if share >= (BACK_LEFT if self.quiet else GIVE_UP_LEFT):
            self._hush(followers, f"your head is {past * 100:.0f} cm outside where the ears were measured, too far "
                                  "to guess")
            return
        self.expected_db = float(-20.0 * np.log10(max(share, 1e-3)))
        self._resume()
        if abs(past - self._said_past) >= 0.05 or not self._said_past:
            self._said_past = past
            self.tell(f"{past * 100:.0f} cm outside where your ears were measured: still on, guessing about "
                      f"{min(self.expected_db, 20.0):.0f} dB quieter")

    def _resume(self) -> None:
        if self.quiet:
            self.tell("the anti-tones are on again")
            self.quiet = ""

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
