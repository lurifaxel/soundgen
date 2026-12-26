"""Measuring with nothing to press: the camera says when the phone is where it should be. Start at `wait_for`.

The Mac says aloud what comes next, as the eyes are not on the terminal while the phone is at an ear. It speaks
only between measurements, and waits until it has finished.
"""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Callable

from noise_cancelling.play.keys import TOGGLE

NEAR_EAR_M = 0.1  # the camera is off by a few cm, so this is at the ear
AT_EAR_SEC = 1.5  # there for this long
AWAY_M, AWAY_SEC = 0.25, 2.0  # further than this from both ears, for this long: the phone has been put down
REMIND_SEC = 20.0


def speak(words: str) -> None:
    """Say it on the Mac's speakers. Silent elsewhere, and where the Mac cannot."""
    if sys.platform == "darwin":
        try:
            subprocess.run(["say", words], check=False, timeout=15)
        except (OSError, subprocess.TimeoutExpired):
            pass


def seen_at_ear(head, side: int) -> Callable[[], bool] | None:
    """Whether the phone is at that ear now, or None without a camera that knows the phone."""
    to_ear = getattr(head, "phone_to_ear", None)
    if to_ear is None:
        return None
    return lambda: (away := to_ear(side)) is not None and away <= NEAR_EAR_M


def put_down(head) -> Callable[[], bool] | None:
    to_ear = getattr(head, "phone_to_ear", None)
    if to_ear is None:
        return None
    return lambda: all((away := to_ear(side)) is None or away > AWAY_M for side in (0, 1))


def wait_for(session, prompt: str, spoken: str, ready: Callable[[], bool] | None, for_sec: float,
             asked: str) -> None:
    """Ask, then go on once `ready` has been true for `for_sec`. Enter goes on too; q and p leave."""
    session.say(asked + prompt + ("" if ready else " Press Enter."))
    session.voice(spoken)
    since, reminded = None, session.clock()
    while True:
        line = session.read()
        if line == TOGGLE:
            session.toggle_mute()
        elif line is not None:
            session.leave_if_asked(line)
            return
        now = session.clock()
        since = (since or now) if ready and ready() else None
        if since is not None and now - since >= for_sec:
            return
        if ready and now - reminded >= REMIND_SEC:
            reminded = now
            session.say("still waiting: the camera has to see the phone's screen and your face. Enter goes on anyway.")
            session.voice(spoken)
        session.sleep(0.1)
