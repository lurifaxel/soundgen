"""Where the anti-tones are aimed while `live_ears.py` cancels. Start at `Pointer`."""

from __future__ import annotations

import numpy as np

from noise_cancelling.solve.ear_aim import aim
from noise_cancelling.solve.ear_positions import HeadAim, MeasuredPosition, turn_down_high_tones

FAR_M = 0.1  # from the only measured place
MOVED_M = 0.005  # the aim is worked out again once the head has moved this far


class Pointer:
    """Keeps the aim on the chosen ears, where the head now is if the camera follows it.

    Working out an aim can take a while, so it is done only when something has changed.
    """

    def __init__(self, session) -> None:
        self.session = session
        moving = session.head is not None and len(session.positions) > 1
        self.head = HeadAim(session.positions, session.head.offset, session.say) if moving else None
        if self.head:
            self.head.guess = True
        # Which ears the aim was last worked out for. Without the head followed, it starts out worked out.
        self.aimed = "" if moving else session.aimed
        self.offset: np.ndarray | None = None  # and where the head was then
        self.far = False  # said that the head is far from the one measured place
        self.turned_down = False  # said that the high tones are turned down for the head's sake

    def outside(self) -> dict:
        """For the log: how far past the measured places the head is, and what is guessed there."""
        if self.head is None:
            return self._from_measured()
        return {"outside_m": self.head.past_m, "expected_db": self.head.expected_db, "quiet": self.head.quiet}

    def _from_measured(self) -> dict:
        """With one measured place there is nothing to guess from: the aim stays, and says how far it is from it."""
        offset = self.session.head.offset() if self.session.head and self.session.positions else None
        if offset is None:
            return {}
        away = float(np.linalg.norm((offset - self.session.positions[0].offset)[:2]))
        if away > FAR_M and not self.far:
            self.session.say(f"your head is {away * 100:.0f} cm from where your ears were measured: the anti-tones "
                             "stay on, but may help less. w measures a wider area.")
        self.far = away > (FAR_M / 2 if self.far else FAR_M)
        return {"outside_m": away}

    def __call__(self, followers: list) -> None:
        if self.head is None:
            self._once(followers)
        else:
            self._on_the_head(followers)
        self._guard_high_tones(followers)

    def _guard_high_tones(self, followers: list) -> None:
        """Turn the high tones down as the head leaves the measured places (`high_tone_share`)."""
        offset = self.session.head.offset() if self.session.head and self.session.positions else None
        if offset is None:
            return  # as it was: the phone at an ear can hide the face
        away = min(float(np.linalg.norm(offset - position.offset)) for position in self.session.positions)
        shares = turn_down_high_tones(followers, self.session.rig.frequencies, away)
        least = min(shares, default=1.0)
        if least < 0.5 and not self.turned_down:
            self.session.say(f"your head is {away * 100:.0f} cm from where your ears were measured, so the higher "
                             "tones are turned down until you move back")
        self.turned_down = least < (0.9 if self.turned_down else 0.5)

    def _once(self, followers: list) -> None:
        if self.aimed == self.session.aimed or not all(follower.level for follower in followers):
            return
        ears = self.session.chosen(self.session.positions[0].tones)
        for follower, pair in zip(followers, ears, strict=True):
            follower.aim = aim(pair, follower.level, follower.limit, follower.caution)
        self.aimed = self.session.aimed

    def _on_the_head(self, followers: list) -> None:
        offset = self.session.head.offset()
        if self.aimed == self.session.aimed and self._still(offset):
            return
        self.head.positions = [MeasuredPosition(p.offset, self.session.chosen(p.tones))
                               for p in self.session.positions]
        self.head(followers)
        self.aimed, self.offset = self.session.aimed, offset

    def _still(self, offset: np.ndarray | None) -> bool:
        if offset is None or self.offset is None or self.head.quiet:
            return False
        return float(np.linalg.norm(offset - self.offset)) < MOVED_M
