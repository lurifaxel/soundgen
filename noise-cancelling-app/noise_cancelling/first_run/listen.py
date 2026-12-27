"""Sit and listen: is the cancelling audible? Start at `listen`.

First the anti-tones play while you sit normally, and Enter switches them off and on. Then come the
blind rounds: after a moment without them, each round plays them or not, picked at random, and you
say which it was. Switching off fades out; switching on starts the followers again from silence, as
after any pause, and fades in each step. The followers' caps, the runaway guard and the mending of
stalls work as while cancelling. In a blind round nothing is shown that could give it away. Keys and
picks are logged, so that a replay takes the same path.
"""

from __future__ import annotations

import math
import random
import select
import sys
from collections.abc import Callable

import numpy as np

from noise_cancelling.ear_session import FOLLOW_SETTLE_SEC, FOLLOW_WINDOW_SEC, follow, hush
from noise_cancelling.first_run.recording import Spoiled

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
        if np.any(before.any(axis=-1) != commands.any(axis=-1)):  # any one tone: each cuts in and out by itself
            turning = drifts if commands.any() else self.drifts
            before = self._turning_at(before, turning)
            for step in range(1, FADE_STEPS):
                self.rig.play(before + (commands - before) * step / FADE_STEPS, turning)
                self.rig.sleep(FADE_STEP_SEC)
        self.rig.play(commands, drifts)
        self.last, self.drifts = commands, drifts

    def _turning_at(self, commands: np.ndarray, drifts: np.ndarray | None) -> np.ndarray:
        """`commands`, last played turning at `self.drifts`, so that they sound the same turning at `drifts`.

        A command's phase counts from when the sound started, so a drift changed by a tenth of a radian a second is,
        some minutes in, a different phase altogether.
        """
        clock = getattr(self.rig, "played_sec", None)
        now = clock() if clock else None
        if now is None or drifts is None or self.drifts is None:
            return commands
        return commands * np.exp(1j * (np.asarray(self.drifts) - np.asarray(drifts)) * now)[:, None]


class _Switch(Exception):
    """A key was pressed while the anti-tones played."""

    def __init__(self, pressed: str) -> None:
        super().__init__(pressed)
        self.pressed = pressed


def random_pick() -> str:
    return random.SystemRandom().choice(("on", "off"))


def listen_after_checks(session, report: dict, cancelling, guard: Callable[[], Callable]) -> None:
    """The listening mode, unless the checks say the anti-tones could make the ears louder."""
    if not report.get("saved_calibration_fits", True) or min(ear["reduction_db"] for ear in report["ears"]) < 0.0:
        session.tell("no listening test: the anti-tones do not fit, and could make your ears louder")
        return
    report["listening"] = listen(session, cancelling, guard, session.listen_rounds)


def _run(cancelling, rig: Faded, step: Callable[[list], object]) -> object:
    """`cancelling.run`. After something spoiled the step all is silent, so there is nothing to fade from."""

    def attempt(followers: list) -> object:
        try:
            return step(followers)
        except Spoiled:
            rig.last = None
            raise

    return cancelling.run(attempt)


def _pressed(session) -> str | None:
    line = session.key()
    session.log.event("key_poll", line=line)
    return line


def listen(session, cancelling, guard: Callable[[], Callable], rounds: int) -> dict:
    """Switching by hand, then `rounds` blind rounds. Returns what was answered."""
    rig = Faded(session.rig)
    sit = "Sit as you like" if session.phone_spot is None else "Keep the phone still on your shoulder, sit as you like"
    session.prompt(f"Now listen. {sit} and press Enter: the anti-tones start. After that, Enter switches "
                   "them off and on, and q then Enter goes on to the blind test.")
    switches = _by_hand(session, cancelling, guard, rig)
    said = _blind(session, cancelling, guard, rig, rounds)
    counted = [one for one in said if not one.get("aim_was_off")]
    right = sum(one["played"] == one["said"] for one in counted)
    result = {"switches": switches, "rounds": said, "right": right, "of": len(counted),
              "chance_of_guessing_as_well": _by_chance(right, len(counted))}
    if len(counted) < len(said):
        session.tell(f"{len(said) - len(counted)} rounds do not count: the camera lost you in them.")
    if counted:
        session.tell(f"Listening test: {right} of {len(counted)} right. Guessing does as well "
                     f"{result['chance_of_guessing_as_well']:.0%} of the time.")
    return result


def _until_key(session, rig: Faded, followers: list, guard, on: bool, spent: float) -> tuple[str, float]:
    """Play, or stay quiet, until a key is pressed or the time is up. Returns the key and the time used."""
    again = guard()

    def watch(followers: list) -> None:
        nonlocal spent
        again(followers)
        session.log.event("followers", states=[f.state for f in followers], shares=[f._share() for f in followers],
                          why=[getattr(f, "why", "") for f in followers])
        spent += FOLLOW_SETTLE_SEC + FOLLOW_WINDOW_SEC
        pressed = _pressed(session)
        if pressed is not None:
            raise _Switch(pressed)

    try:
        if on:
            follow(rig, followers, max(0.0, LONGEST_SEC - spent), watch)
            return "q", spent
        while spent < LONGEST_SEC:
            rig.sleep(FOLLOW_WINDOW_SEC)
            spent += FOLLOW_WINDOW_SEC
            pressed = _pressed(session)
            if pressed is not None:
                return pressed, spent
        return "q", spent
    except _Switch as switch:
        return switch.pressed, spent


def _by_hand(session, cancelling, guard, rig: Faded) -> int:
    on, switches, spent = True, 0, 0.0
    session.tell("anti-tones ON")

    def play(followers: list) -> str:
        nonlocal spent
        pressed, spent = _until_key(session, rig, followers, guard, on, spent)
        return pressed

    while True:
        pressed = _run(cancelling, rig, play)
        _run(cancelling, rig, lambda followers: hush(rig, followers))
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
    said: list[dict] = []
    for number in range(1, rounds + 1):
        played = session.pick()
        session.log.event("listening_pick", played=played)
        held: list[str] = []

        def one(followers: list, played: str = played, held: list = held) -> None:
            hush(rig, followers)
            rig.sleep(GAP_SEC)
            session.tell("now")
            aloud = session.tell
            session.tell = held.append  # what the head's aim says would give away that they are playing
            try:
                if played == "on":
                    follow(rig, followers, ROUND_SEC, guard())
                else:
                    rig.sleep(ROUND_SEC)
            finally:
                session.tell = aloud
            hush(rig, followers)

        session.tell(f"round {number} of {rounds}")
        _run(cancelling, rig, one)
        answer = ""
        while answer not in ANSWERS and answer != "q":
            answer = session.prompt("Were the anti-tones on or off? Type o or f and press Enter (q to stop).")
        if answer == "q":
            break
        said.append({"played": played, "said": ANSWERS[answer], **({"aim_was_off": held} if held else {})})
        session.log.event("listening_round", **said[-1])
    return said


def _by_chance(right: int, of: int) -> float:
    """How often coin flips would get at least this many right."""
    return sum(math.comb(of, k) for k in range(right, of + 1)) / 2**of
