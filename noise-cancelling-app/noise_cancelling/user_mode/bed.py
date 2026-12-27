"""Bed mode: quiet at the upper ear of someone lying down, gently. Start at `BedSession`.

It is `QuietSession` with these differences: one ear is measured and aimed at, the anti-tones keep the night's
limits (`solve/night.py`), and the camera is closed once quiet starts, so that its light is out. It does not
follow the head: in the dark there is nothing to follow it by, and the MacBook's microphone cannot hear where an
ear is. So each side is measured once, and after turning over one key switches to the other (`run.py`).

With `try_again`, the safety stop against a noise that grows does not end the night: everything is silent for a
while and then starts again as gently as at first, `TRIES` times at most. The limits are the same.
"""

from __future__ import annotations

from collections.abc import Callable

from noise_cancelling.first_run.checks import Runaway
from noise_cancelling.solve.night import NightFollower, NightLevel
from noise_cancelling.user_mode.session import EAR_TEXT, OFF_BUTTON, SCREENS, QuietSession

SIDE_NAMES = {"l": "left", "r": "right"}
OTHER_SIDE = {"l": "r", "r": "l"}
TURNED_OVER = "x"  # the line the window types for it
TRIES = 3
WAIT_SEC = 120.0  # silent before the first new try, and twice as long before each one after


class BedSession(QuietSession):
    def __init__(self, *args, side: str, try_again: bool = False, **how) -> None:
        how.setdefault("follower", NightFollower)
        super().__init__(*args, **how)
        self.aimed, self.sides = side, (0,) if side == "l" else (1,)
        self.night = NightLevel(self.clock)
        self.try_again, self.tries = try_again, 0
        self.turned_over = False  # the other side is wanted

    def put(self, screen: str, **changed: object) -> None:
        if screen == "right":  # it is the only ear, not the second
            changed.setdefault("title", "Phone to your right ear")
            changed.setdefault("text", EAR_TEXT)
        elif screen == "phone":
            changed["buttons"] = []  # by ear there are none of the night's limits
        elif screen == "testing":
            changed.setdefault("text", "Lie as you will sleep.")
        elif screen == "quiet":
            changed["text"] = " ".join(filter(None, (str(changed.get("text", "")), "Sleep well.")))
            changed["title"] = SCREENS["quiet"][0]
            changed["buttons"] = [OFF_BUTTON, ("I turned over (S)", TURNED_OVER)]
        super().put(screen, **changed)

    def command(self, line: str, at: str) -> str:
        if line != TURNED_OVER:
            return super().command(line, at)
        self.turned_over = True
        self.did("turned over")
        return "q"

    def hassle(self) -> dict:
        return super().hassle() | {"bed": SIDE_NAMES[self.aimed], "faded_down": self.night.rustles,
                                   "tried_again": self.tries}

    def _follow(self, rig, followers: list) -> str:
        if self.head is not None:
            self.head.close()
            self.head = None
        self.night.limit(followers, self.noise_level)
        try:
            return super()._follow(rig, followers)
        except Runaway as problem:
            if not self.try_again or self.tries >= TRIES:
                raise
            return self._wait_and_try_again(str(problem))

    def _wait_and_try_again(self, why: str) -> str:
        """Silent, still taking keys, and then ear mode starts anew on what was measured."""
        self.silence()
        self.tries += 1
        self.note("trying again", why=why, tries=self.tries)
        self.put("paused")
        until = self.clock() + WAIT_SEC * 2 ** (self.tries - 1)
        while self.clock() < until:
            self._take_key()  # q, off and turning over work as ever
            self.sleep(0.1)
        return "ears"

    def _steer(self) -> Callable[[list], None]:
        steer = super()._steer()

        def at_night(followers: list) -> None:
            steer(followers)
            heard = getattr(self.rig, "other_sound", None)
            self.night.step(followers, heard() if heard else None)

        return at_night
