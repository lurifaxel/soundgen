"""Bed mode: quiet at the upper ear of someone lying down, gently. Start at `BedSession`.

It is `QuietSession` with three differences: one ear is measured and aimed at, the anti-tones keep the night's
limits (`solve/night.py`), and the camera is closed once quiet starts, so that its light is out. It does not
follow the head: in the dark there is nothing to follow it by.
"""

from __future__ import annotations

from collections.abc import Callable

from noise_cancelling.solve.night import NightFollower, NightLevel
from noise_cancelling.user_mode.session import EAR_TEXT, SCREENS, QuietSession

SIDE_NAMES = {"l": "left", "r": "right"}


class BedSession(QuietSession):
    def __init__(self, *args, side: str, **how) -> None:
        how.setdefault("follower", NightFollower)
        super().__init__(*args, **how)
        self.aimed, self.sides = side, (0,) if side == "l" else (1,)
        self.night = NightLevel(self.clock)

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
        super().put(screen, **changed)

    def hassle(self) -> dict:
        return super().hassle() | {"bed": SIDE_NAMES[self.aimed], "faded_down": self.night.rustles}

    def _follow(self, rig, followers: list) -> str:
        if self.head is not None:
            self.head.close()
            self.head = None
        self.night.limit(followers, self.noise_level)
        return super()._follow(rig, followers)

    def _steer(self) -> Callable[[list], None]:
        steer = super()._steer()

        def at_night(followers: list) -> None:
            steer(followers)
            heard = getattr(self.rig, "other_sound", None)
            self.night.step(followers, heard() if heard else None)

        return at_night
