"""Measuring with nothing to press: the camera says when the phone is where it should be. Start at `wait_for`.

What comes next is shown large in the terminal and in the window. Nothing is spoken: a voice from the Mac was
loud and unwelcome, and waiting for it to finish slowed every step.
"""

from __future__ import annotations

import sys
from collections.abc import Callable

from noise_cancelling.play.keys import TOGGLE

NEAR_EAR_M = 0.1  # the camera is off by a few cm, so this is at the ear
AT_EAR_SEC = 1.5  # there for this long
AWAY_M, AWAY_SEC = 0.25, 2.0  # further than this from both ears, for this long: the phone has been put down
REMIND_SEC = 20.0
FAR_M = 0.08  # the phone's microphone this far from the ear is not at it; the camera is off by a few cm itself


def show_large(words: str) -> None:
    """In double-height letters, to read from where the phone is held. Only in a terminal: the window shows its own."""
    if sys.stdout.isatty():
        print(f"\n\x1b#3\x1b[1m{words}\x1b[0m\n\x1b#4\x1b[1m{words}\x1b[0m\n", flush=True)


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


def say_where(session, side: int, name: str) -> None:
    """Whether the phone really is at the ear, if the camera knows it by the marker on its page."""
    if not getattr(session.head, "phone_ever_seen", False):
        return
    away = session.head.phone_to_ear(side)
    session.note("phone_at_ear", side=name, away_m=away)
    if away is None:
        session.say(f"the camera cannot tell how near the phone is to your {name} ear")
    else:
        doubt = ". That is far: hold it at the ear" if away > FAR_M else ""
        session.say(f"the camera sees the phone's microphone {away * 100:.0f} cm from your {name} ear{doubt}")
