"""When does what was measured no longer hold, so that the speakers must be checked anew? Start at `Doubt.judge`.

The Mac may be moved, or a source may move to another pitch. A path that no longer holds shows as a playing hum that
is lost over and over while it is still there, or that seems to grow (`growth.py`, which also silences it). The path
is then forgotten and the speakers checked again (`live.py`) before anything plays on that hum. A hum that stops says
nothing of the path, and is not played at while it is away.

A hum the runaway stop has given up on twice sits out `RETRY_SEC`, three times as long the next time, and then its
speakers are checked anew (`bench`, `back`). The stop itself is unchanged, and so is `growth.ALL_STRIKES`, which still
ends the app.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from noise_cancelling.always_on.decide import SAME_HZ, Tone

# A hum that was playing and gets lost this often within `AGAIN_SEC` is checked anew.
LOST_TIMES, AGAIN_SEC = 2, 60.0
HEARD_ALONE_SEC = 2.5  # after it got lost, silent meanwhile: then whether the hum is still there, or had stopped
# Under this share of the level it was tested at, a hum has stopped. With a louder one this close in pitch, it is what
# is left of the same source.
GONE_SHARE, SAME_SOURCE_HZ = 0.6, 6.0
RETRY_SEC, LONGER = 300.0, 3.0  # before a hum given up on is tried again, and how much longer each next time


@dataclass
class Doubt:
    unjudged: list[tuple[float, float]] = field(default_factory=list)  # (pitch, when) a playing hum was lost
    lost_at: list[tuple[float, float]] = field(default_factory=list)  # those of a hum still there afterwards
    # For a check anew: what `saved.Store.speakers_at` would say, and the hum's level then.
    again: dict[float, tuple[tuple[complex, complex], float]] = field(default_factory=dict)
    waiting: dict[float, float] = field(default_factory=dict)
    benched: list[tuple[float, float]] = field(default_factory=list)  # (pitch, when to try it again)

    def judge(self, now: float, lost: list[float], stopped: Callable[[float], bool]) -> list[float]:
        """The pitches to check anew, given those just `lost`. `stopped` is asked a moment after each loss."""
        due = [(hz, at) for hz, at in self.unjudged if now - at >= HEARD_ALONE_SEC]
        self.unjudged = [one for one in self.unjudged if one not in due] + [(hz, now) for hz in lost]
        self.lost_at = [(hz, at) for hz, at in self.lost_at if now - at < AGAIN_SEC]
        self.lost_at += [(hz, at) for hz, at in due if not stopped(hz)]
        return [hz for hz, _ in due if sum(abs(hz - other) <= SAME_HZ for other, _ in self.lost_at) >= LOST_TIMES]

    def bench(self, hz: float, now: float, times_before: int) -> float:
        """Sit `hz` out, and say for how many seconds."""
        wait = RETRY_SEC * LONGER**times_before
        self.benched.append((hz, now + wait))
        return wait

    def back(self, now: float) -> list[float]:
        """The pitches whose wait is over, once each."""
        due = [hz for hz, at in self.benched if now >= at]
        self.benched = [(hz, at) for hz, at in self.benched if now < at]
        return due

    def forget(self, hz: float, split: tuple[complex, complex], size: float, level: float) -> None:
        """The path at `hz` is given up: keep what the check anew needs, and count its losses from nothing."""
        self.lost_at = [(other, at) for other, at in self.lost_at if abs(other - hz) > SAME_HZ]
        self.take(hz)
        self.again[hz], self.waiting[hz] = (split, size), level

    def take(self, hz: float) -> tuple[tuple[complex, complex], float] | None:
        """For the check anew, once."""
        return next((self.again.pop(one) for one in list(self.again) if abs(one - hz) <= SAME_HZ), None)

    def away(self, hz: float, level: float) -> bool:
        """Whether a hum waiting for its check anew is not there to be checked on."""
        return any(abs(hz - one) <= SAME_HZ and level < GONE_SHARE * then for one, then in self.waiting.items())


def remnants(tones: list[Tone], tested_level: Callable[[float], float]) -> list[Tone]:
    """What a hum that moved to another pitch leaves behind: weak, and hearing the hum beside it, so it plays on.
    `tested_level` is 0 for a pitch whose speakers are not measured."""

    def gone(tone: Tone) -> bool:
        return abs(tone.hum.z) < GONE_SHARE * tested_level(tone.hum.hz)

    def beside(old: Tone, new: Tone) -> bool:
        return (0 < abs(new.hum.hz - old.hum.hz) <= SAME_SOURCE_HZ and tested_level(new.hum.hz) > 0 and not gone(new)
                and abs(new.hum.z) > abs(old.hum.z))

    return [old for old in tones if gone(old) and any(beside(old, new) for new in tones)]
