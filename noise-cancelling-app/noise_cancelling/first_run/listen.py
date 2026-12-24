"""Sit and listen: is the cancelling audible? Start at `listen`.

First the anti-tones play while you sit normally, and Enter switches them off and on. Then come the
blind rounds: after a moment without them, each round plays them or not, picked at random, and you
say which it was. Switching off fades out; switching on starts the followers again from silence, as
after any pause, and fades in each step. The followers' caps, the runaway guard and the mending of
stalls work as while cancelling.
"""

from __future__ import annotations

import math
import random
import select
import sys
from collections.abc import Callable

import numpy as np

from noise_cancelling.ear_session import FOLLOW_SETTLE_SEC, FOLLOW_WINDOW_SEC, follow, hush

FADE_STEPS, FADE_STEP_SEC = 5, 0.04
LONGEST_SEC = 600.0  # of switching by hand, after which the blind rounds start by themselves
ROUND_SEC = 6.0
GAP_SEC = 2.0  # without anti-tones before each round, to compare with
ANSWERS = {"o": "on", "on": "on", "f": "off", "off": "off"}


def typed() -> str | None:
    """A line the user has typed since last asked, without waiting for one."""
    if not select.select([sys.stdin], [], [], 0)[0]:
        return None
    line = sys.stdin.readline()
    return line.strip().lower() if line else "q"  # the input is gone: stop


class Faded:
    """The rig, with every start from silence and every fall into it spread over a fraction of a second."""

    def __init__(self, rig) -> None:
        self.rig = rig
        self.last: np.ndarray | None = None
        self.drifts: np.ndarray | None = None

    def __getattr__(self, name: str):
        return getattr(self.rig, name)

    def play(self, commands: np.ndarray, drifts: np.ndarray | None = None) -> None:
        commands = np.asarray(commands, dtype=complex)
        before = np.zeros_like(commands) if self.last is None else self.last
        if before.any() != commands.any():
            turning = drifts if commands.any() else self.drifts
            for step in range(1, FADE_STEPS):
                self.rig.play(before + (commands - before) * step / FADE_STEPS, turning)
                self.rig.sleep(FADE_STEP_SEC)
        self.rig.play(commands, drifts)
        self.last, self.drifts = commands, drifts


class _Switch(Exception):
    """A key was pressed while the anti-tones played."""

    def __init__(self, pressed: str) -> None:
        super().__init__(pressed)
        self.pressed = pressed


def listen(session, cancelling, guard: Callable[[], Callable], rounds: int) -> dict:
    """Switching by hand, then `rounds` blind rounds. Returns what was answered."""
    rig = Faded(session.rig)
    session.prompt("Now listen. Sit as you like and press Enter: the anti-tones start. After that, Enter switches "
                   "them off and on, and q then Enter goes on to the blind test.")
    switches = _by_hand(session, cancelling, guard, rig)
    said = _blind(session, cancelling, guard, rig, rounds)
    right = sum(one["played"] == one["said"] for one in said)
    result = {"switches": switches, "rounds": said, "right": right, "of": len(said),
              "chance_of_guessing_as_well": _by_chance(right, len(said))}
    if said:
        session.tell(f"Listening test: {right} of {len(said)} right. Guessing does as well "
                     f"{result['chance_of_guessing_as_well']:.0%} of the time.")
    return result


def _by_hand(session, cancelling, guard, rig: Faded) -> int:
    on, switches, spent = True, 0, 0.0
    session.tell("anti-tones ON")

    def play(followers: list) -> str:
        """Until a key is pressed or the time is up. Returns the key."""
        nonlocal spent
        again = guard()

        def watch(followers: list) -> None:
            nonlocal spent
            again(followers)
            spent += FOLLOW_SETTLE_SEC + FOLLOW_WINDOW_SEC
            pressed = session.key()
            if pressed is not None:
                raise _Switch(pressed)

        try:
            if on:
                follow(rig, followers, max(0.0, LONGEST_SEC - spent), watch)
                return "q"
            while spent < LONGEST_SEC:
                rig.sleep(FOLLOW_WINDOW_SEC)
                spent += FOLLOW_WINDOW_SEC
                pressed = session.key()
                if pressed is not None:
                    return pressed
            return "q"
        except _Switch as switch:
            return switch.pressed

    while True:
        pressed = cancelling.run(play)
        cancelling.run(lambda followers: hush(rig, followers))
        session.log.event("key", pressed=pressed, was_on=on)
        if pressed == "q" or followers_lost(cancelling):
            return switches
        on, switches = not on, switches + 1
        session.tell(f"anti-tones {'ON' if on else 'OFF'}")


def followers_lost(cancelling) -> bool:
    return bool(cancelling.run(lambda followers: followers[0].lost))


def _blind(session, cancelling, guard, rig: Faded, rounds: int) -> list[dict]:
    if not rounds:
        return []
    session.prompt(f"Blind test, {rounds} rounds. In each you first hear {GAP_SEC:.0f} s without anti-tones, then "
                   f"{ROUND_SEC:.0f} s that may or may not have them. Press Enter to start.")
    pick = random.SystemRandom()
    said: list[dict] = []
    for number in range(1, rounds + 1):
        played = pick.choice(("on", "off"))

        def one(followers: list, played: str = played) -> None:
            hush(rig, followers)
            rig.sleep(GAP_SEC)
            session.tell("now")
            if played == "on":
                follow(rig, followers, ROUND_SEC, guard())
            else:
                rig.sleep(ROUND_SEC)
            hush(rig, followers)

        session.tell(f"round {number} of {rounds}")
        cancelling.run(one)
        answer = ""
        while answer not in ANSWERS and answer != "q":
            answer = session.prompt("Were the anti-tones on or off? Type o or f and press Enter (q to stop).")
        if answer == "q":
            break
        said.append({"played": played, "said": ANSWERS[answer]})
        session.log.event("listening_round", **said[-1])
    return said


def _by_chance(right: int, of: int) -> float:
    """How often coin flips would get at least this many right."""
    return sum(math.comb(of, k) for k in range(right, of + 1)) / 2**of
