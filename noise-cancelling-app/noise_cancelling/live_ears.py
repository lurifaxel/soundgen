"""Live mode that can move the quiet spot from the phone to your ears, and back. Start at `LiveEars.run`.

It starts as live mode does: quiet where the phone is. `e` moves the quiet spot to your ears. The first
time, the phone is held at each ear (and, with the camera, at a few head positions) while test tones play.
After that the phone can be put down: the MacBook microphone follows the noise, the camera moves the aim
with your head, and switching between phone and ears takes a few seconds.

Type a letter and Enter:

    e  quiet at your ears       p  quiet at the phone
    b  aim at both ears         l  left ear only      r  right ear only
    c  at the ears: measure what each ear gains, with the phone held there
    a  aim again, when the quiet has faded: the phone at one ear for a few seconds
    m  measure the ears again   Enter  cancelling off and on    q  stop

What is measured is kept, and the next run uses it again if it still fits (`live_ears_saved.py`).
The sound is made and heard in Python, so other Python work in this process can make it stall. So the aim
is only worked out again when it can have changed, threads take turns often, and no sound is recorded.

A stall of the Mac's sound, or a changed volume, does not end it: the anti-tones go silent, the speakers
play their short test again, and it goes on (as `first_run/recover.py` does for the guided run).

The calibration is that of the guided run (`ear_session.py`). The following is steadier (`solve/steady_follow.py`):
only the noise's turn is followed. `--adaptive` uses the guided run's own (`solve/ear_follow.py`) instead.
"""

from __future__ import annotations

import time
from argparse import Namespace
from collections.abc import Callable
from pathlib import Path

import numpy as np

from noise_cancelling import ear_session
from noise_cancelling.ear_session import (
    back_off_if_distorting,
    follow,
    hold_at,
    hush,
    learn_speakers,
    start_following,
    tune_in,
)
from noise_cancelling.first_run.checks import Runaway, RunawayGuard
from noise_cancelling.first_run.guide import PLACES
from noise_cancelling.first_run.listen import Faded, typed
from noise_cancelling.first_run.recording import Spoiled
from noise_cancelling.first_run.recover import _common_factor, _turned
from noise_cancelling.first_run.session_log import encode
from noise_cancelling.live import Live, live
from noise_cancelling.live_ears_measure import check, realign
from noise_cancelling.live_ears_saved import reuse, save
from noise_cancelling.live_ears_sweep import sweep_ears
from noise_cancelling.solve.ear_aim import aim
from noise_cancelling.solve.ear_positions import HeadAim, MeasuredPosition, ears_at
from noise_cancelling.solve.steady_follow import SteadyFollower

AIMS = {"b": ("both ears", (0, 1)), "l": ("the left ear only", (0,)), "r": ("the right ear only", (1,))}
SIDES = ("LEFT", "RIGHT")
GO_TO = {"q": "q", "p": "phone", "e": "ears"}
HELP = "e ears, p phone, b both, l left, r right, c check, a aim again, m measure again, Enter off and on, q stop"
FOREVER_SEC = 8 * 3600.0
MOST_STALLS, STALLS_WITHIN_SEC = 4, 120.0  # more than this, and the Mac is too busy to go on
FAR_M = 0.08  # the phone's microphone this far from the ear is not at it; the camera is off by a few cm itself
FADE_M = 0.08  # further out than the ears were measured, the anti-tones weaken over this far, then stop
FIND_TRIES = 3
AT_LIMIT, LIMIT_READINGS = 0.9, 15  # of a speaker's ceiling, for so many readings in a row
MOVED_M = 0.005  # the aim is worked out again once the head has moved this far
# Lines the app's window reads (`window/state.py`).
NOW, ASKED = "now: ", "asked: "


class _Remeasure(Exception):
    """The speakers sound too different for the short test to make up for."""


class _Leave(Exception):
    """A key asks for something else than what is going on."""

    def __init__(self, to: str) -> None:
        super().__init__(to)
        self.to = to


class _Pointer:
    """Keeps the aim on the chosen ears, where the head now is if the camera follows it.

    Working out an aim can take a while, so it is done only when something has changed.
    """

    def __init__(self, session: LiveEars) -> None:
        self.session = session
        moving = session.head is not None and len(session.positions) > 1
        self.head = HeadAim(session.positions, session.head.offset, session.say) if moving else None
        if self.head:
            self.head.fade_m = FADE_M
        # Which ears the aim was last worked out for. Without the head followed, it starts out worked out.
        self.aimed = "" if moving else session.aimed
        self.offset: np.ndarray | None = None  # and where the head was then

    def __call__(self, followers: list) -> None:
        if self.head is None:
            self._once(followers)
        else:
            self._on_the_head(followers)

    def _once(self, followers: list) -> None:
        if self.aimed == self.session.aimed or not all(follower.level for follower in followers):
            return
        ears = self.session._chosen(self.session.positions[0].tones)
        for follower, pair in zip(followers, ears, strict=True):
            follower.aim = aim(pair, follower.level, follower.limit, follower.caution)
        self.aimed = self.session.aimed

    def _on_the_head(self, followers: list) -> None:
        offset = self.session.head.offset()
        if self.aimed == self.session.aimed and self._still(offset):
            return
        self.head.positions = [MeasuredPosition(p.offset, self.session._chosen(p.tones))
                               for p in self.session.positions]
        self.head(followers)
        self.aimed, self.offset = self.session.aimed, offset

    def _still(self, offset: np.ndarray | None) -> bool:
        if offset is None or self.offset is None or self.head.quiet:
            return False
        return float(np.linalg.norm(offset - self.offset)) < MOVED_M


class LiveEars:
    def __init__(self, rig, phone, player, *, args: Namespace | None = None, positions: int = 5, head=None,
                 max_tones: int = 5, read: Callable[[], str | None] = typed, tell: Callable[[str], object] = print,
                 clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep,
                 check_sides: tuple[str, ...] = ("left", "right"), follower: type = SteadyFollower,
                 sweep: bool = False, store: Path | None = None) -> None:
        self.rig, self.phone, self.player = rig, phone, player
        self.args = args or ear_session.parse_args([])
        self.args.max_tones = self.max_tones = max_tones
        self.head = head  # says which way the head has moved: `offset()` and `restart()`
        self.places = positions if head else 1
        self.read, self.say, self.clock, self.sleep = read, tell, clock, sleep
        self.aimed = "b"
        self.references: list = []
        self.positions: list[MeasuredPosition] = []  # where the ears were measured; empty until they are
        self.last = "phone"  # what Enter goes back to after off
        self.history: list[dict] = []
        self.stalls: list[float] = []  # when each was mended
        self.check_due = False  # a check that a stall cut short
        self.check_sides = check_sides  # which ears a check asks for
        self.follower = follower  # how the noise is followed at the ears
        self.store = store  # where a measurement is kept for later runs (`live_ears_saved.py`)
        self.use_saved = True  # until it is asked to measure, or what is saved does not fit
        self.sweep = sweep and head is not None  # one sweep of the phone instead of holds (`live_ears_sweep.py`)
        if sweep and head is None:
            tell("--sweep needs the camera, so the ears are measured by holds")

    def run(self) -> None:
        mode = "phone"
        steps = {"phone": self.at_phone, "ears": self.at_ears, "off": self.off}
        try:
            while mode != "q":
                self.note("mode", mode=mode)
                mode = steps[mode]()
        finally:
            self.silence()

    def note(self, kind: str, **values: object) -> None:
        self.history.append(encode({"t": self.clock(), "kind": kind, "aim": self.aimed, **values}))

    def silence(self) -> None:
        for i in range(self.max_tones):
            self.player.set_balance(i, 1, 1)
            self.player.set(i, 100.0, 0.0)

    def command(self, line: str, at: str) -> str:
        """What a typed line asks for: where to go next, or "" to carry on."""
        if line in AIMS:
            self._aim_at(line, at)
        elif line in ("c", "a") and at == "ears":
            return "check" if line == "c" else "realign"
        elif line == "m":
            self.positions, self.use_saved = [], False
            return "remeasure" if at == "ears" else "ears"
        elif line == "":
            return self.last if at == "off" else "off"
        elif line in GO_TO:
            return "" if GO_TO[line] == at else GO_TO[line]
        else:
            self.say(HELP)
        return ""

    def _aim_at(self, line: str, at: str) -> None:
        self.aimed = line
        later = "" if at == "ears" else ", which applies once the quiet spot is at the ears"
        self.say(f"aiming at {AIMS[line][0]}{later}")
        self.note("aim")
        if at == "ears":
            self.say(f"{NOW}at the ears, {AIMS[line][0]}")

    # At the phone: live mode as it is

    def at_phone(self) -> str:
        self.last = "phone"
        self.silence()
        self.say(f"{NOW}at the phone")
        self.say("Quiet at the phone. e moves it to your ears, q stops.")
        leaving: list[str] = []
        session = None

        def key() -> str | None:
            line = self.read()
            if line in (None, ""):
                return line  # Enter is live mode's own off and on
            to = self.command(line, "phone")
            if not to:
                return None
            leaving.append(to)
            return "q"

        def tell(words: str) -> None:
            self.say(words)
            if words.startswith("no steady tone") and key() == "q":
                raise _Leave(leaving[-1])

        session = Live(self.phone, self.player, max_tones=self.max_tones, tell=tell, clock=self.clock,
                       sleep=self.sleep)
        try:
            live(session, FOREVER_SEC, key)
        except _Leave:
            pass
        finally:
            self.note("phone", frequencies_hz=session.frequencies, history=session.history)
        return leaving[-1] if leaving else "q"

    # Off

    def off(self) -> str:
        self.silence()
        self.say(f"{NOW}off")
        self.say("cancelling OFF. Enter switches it on again.")
        while True:
            line = self.read()
            if line is not None and (to := self.command(line, "off")):
                return to
            self.sleep(0.1)

    # At the ears

    def ask(self, prompt: str) -> str:
        self.say(ASKED + prompt)
        while (line := self.read()) is None:
            self.sleep(0.1)
        if line in ("q", "p"):
            raise _Leave("q" if line == "q" else "phone")
        for side, name in enumerate(SIDES):
            if f"at your {name} ear" in prompt:
                self._say_where(side, name.lower())
        return line

    def _say_where(self, side: int, name: str) -> None:
        """Whether the phone really is at the ear, if the camera knows it by the marker on its page."""
        if not getattr(self.head, "phone_ever_seen", False):
            return
        away = self.head.phone_to_ear(side)
        self.note("phone_at_ear", side=name, away_m=away)
        if away is None:
            self.say(f"the camera cannot tell how near the phone is to your {name} ear")
        else:
            doubt = ". That is far: hold it at the ear" if away > FAR_M else ""
            self.say(f"the camera sees the phone's microphone {away * 100:.0f} cm from your {name} ear{doubt}")

    def at_ears(self) -> str:
        self.last = "ears"
        self.silence()
        try:
            fresh = not self.positions
            if fresh:
                self.calibrate()
            rig = Faded(self.rig)  # no clicks when the sound comes and goes
            seat = ears_at(self.positions, np.zeros(3)) if len(self.positions) > 1 else self.positions[0].tones
            followers = start_following(self.args, rig, self.references, self._chosen(seat), self.follower)
            if fresh:
                back_off_if_distorting(rig, followers)
            return self._follow(rig, followers)
        except _Leave as leave:
            return leave.to
        except Spoiled as problem:
            return self._recover(str(problem))
        except _Remeasure:
            self.positions, self.use_saved = [], False
            return "ears"
        except Runaway as problem:
            self.positions, self.use_saved = [], False
            self.say(f"{problem} Type e to measure your ears again, or p for the phone.")
            self.note("stopped", why=str(problem))
        except (SystemExit, RuntimeError, OSError) as problem:  # no tone, a silent phone, distortion
            self.say(f"could not cancel at the ears: {problem}")
            self.note("stopped", why=str(problem))
        self.last = "phone"
        return "off"

    # After a stall or a volume change

    def mend(self, problem: str, positions: list[MeasuredPosition]) -> list[MeasuredPosition] | None:
        """After a stall or a volume change: count it, then `mend_speakers`. None if that is not enough."""
        self._count_stall(problem)
        self.note("mending", why=problem)
        return self.mend_speakers(positions)

    def mend_speakers(self, positions: list[MeasuredPosition]) -> list[MeasuredPosition] | None:
        """Play the speaker test again and turn what was measured by how the speakers now sound.

        None if they sound too different for that. The phone is not needed.
        """
        while True:
            try:
                getattr(self.rig, "watch", lambda: None)()
                self.rig.play(np.zeros((len(self.rig.frequencies), 2), dtype=complex))
                fresh = learn_speakers(self.args, self.rig, len(self.rig.frequencies))
                break
            except Spoiled as again:
                self._count_stall(str(again))
        factors = [_common_factor(old.paths, new.paths) for old, new in zip(self.references, fresh, strict=True)]
        self.note("mended", factors=[f for f in factors if f is not None])
        if any(factor is None for factor in factors):
            self.say("The speakers now sound too different, so the ears are measured again.")
            return None
        self.references = fresh
        return [_turned(position, factors) for position in positions]

    def _count_stall(self, problem: str) -> None:
        now = self.clock()
        self.stalls = [at for at in self.stalls if now - at < STALLS_WITHIN_SEC] + [now]
        self.note("stall", why=problem)
        if len(self.stalls) > MOST_STALLS:
            raise SystemExit(f"{problem}, {len(self.stalls)} times in a short while. Close other programs.")
        self.say(f"a short break: {problem}. The speakers play their short test again, then it goes on.")

    def _recover(self, problem: str) -> str:
        try:
            self.positions = self.mend(problem, self.positions) or []
        except (SystemExit, RuntimeError, OSError) as failed:
            self.say(f"could not cancel at the ears: {failed}")
            self.note("stopped", why=str(failed))
            self.last = "phone"
            return "off"
        return "ears"

    def _test_speakers(self) -> list:
        """The first speaker test, again after anything that spoiled it."""
        while True:
            try:
                return tune_in(self.rig, learn_speakers(self.args, self.rig, len(self.rig.frequencies)))
            except Spoiled as problem:
                self._count_stall(str(problem))
                self.rig.watch()

    def _hold_both(self, positions: list) -> tuple[list, list]:
        """Both ears where the head now is, and the earlier places, turned if a stall changed the speakers."""
        ears: list = []
        while len(ears) < len(SIDES):
            try:
                ears.append(hold_at(self.args, self.rig, self.references, SIDES[len(ears)], self.ask))
                self.stalls = []  # it is getting somewhere, so the earlier stalls do not count against it
            except Spoiled as problem:  # only this ear is measured again
                here = [MeasuredPosition(np.zeros(3), list(zip(*ears, strict=True)))] if ears else []
                mended = self.mend(str(problem), positions + here)
                if mended is None:
                    raise _Remeasure from problem
                positions = mended[:len(positions)]
                ears = [[tone[side] for tone in mended[-1].tones] for side in range(len(ears))]
        return ears, positions

    def _find_tones(self) -> list[float]:
        """Listen again if nothing steady is heard: the first try after phone mode has missed a tone that was on."""
        for _ in range(FIND_TRIES - 1):
            try:
                return self.rig.find_tones(self.args.listen_sec, self.args.max_tones)
            except SystemExit as nothing:
                self.say(f"{nothing}, listening again")
        return self.rig.find_tones(self.args.listen_sec, self.args.max_tones)

    def calibrate(self) -> None:
        """Measure the speakers, then both ears at each head position."""
        self.rig.phone_clock = ""
        getattr(self.rig, "watch", lambda: None)()
        frequencies = self._find_tones()
        self.say("the MacBook hears " + ", ".join(f"{f:.1f} Hz" for f in frequencies))
        self.ask("Sit as you will sit, keep still and press Enter: the speakers play two short sets of test tones.")
        self.references = self._test_speakers()
        if self.head:
            self.head.restart()
        if (saved := reuse(self)) is not None:
            self.ask("Put the phone down, sit as before and press Enter to start cancelling.")
            self.positions = saved
            return
        if self.sweep:
            self._measured(sweep_ears(self))
            return
        positions = []
        for words, asked in [("", (0.0, 0.0, 0.0)), *PLACES[: self.places - 1]]:
            if words:
                self.ask(f"Move your head {words}, keep it there and press Enter.")
            ears, positions = self._hold_both(positions)
            seen = self.head.offset() if self.head else None
            if self.head and seen is None and words:
                self.say("the camera did not see your face, so the position is taken to be as asked")
            positions.append(MeasuredPosition(np.array(asked) if seen is None else seen,
                                              list(zip(*ears, strict=True))))
        self._measured(positions)

    def _measured(self, positions: list[MeasuredPosition]) -> None:
        self.ask("Put the phone down, sit as before and press Enter to start cancelling.")
        self.positions = positions
        self.note("measured", frequencies_hz=list(self.rig.frequencies),
                  positions_m=[p.offset for p in positions],
                  ears=[[[{"noise": ear.noise, "paths": ear.paths} for ear in tone] for tone in p.tones]
                        for p in positions])
        if self.store:
            save(self.store, self)

    def _chosen(self, tones: list) -> list:
        """Of each tone's two ears, those aimed at."""
        return [[pair[side] for side in AIMS[self.aimed][1]] for pair in tones]

    def _steer(self) -> Callable[[list], None]:
        """What `follow` calls after each correction: take keys, and point the aim."""
        point = _Pointer(self)
        told = [-1.0]
        gone = [False]
        at_limit = [0]

        def steer(followers: list) -> None:
            if self.check_due:
                self.check_due = False
                raise _Leave("check")
            line = self.read()
            if line is not None and (to := self.command(line, "ears")):
                raise _Leave(to)
            point(followers)
            if all(f.noise_gone for f in followers) != gone[0]:
                gone[0] = not gone[0]
                self.say("the noise has stopped, so the anti-tone is off. It comes back with the noise." if gone[0]
                         else "the noise is back")
                self.note("noise", gone=gone[0])
            self._watch_the_limit(followers, at_limit)
            if self.clock() - told[0] >= 1.0:
                told[0] = self.clock()
                offset = self.head.offset() if self.head else None
                self.note("following", head_m=offset, noise=[f.level for f in followers],
                          commands=np.array([f.commands(0.0) for f in followers]))

        return steer

    def _watch_the_limit(self, followers: list, count: list[int]) -> None:
        """Say once that the speakers cannot play as loud as the aim asks."""
        full = any(np.abs(f.commands(0.0)).max() >= AT_LIMIT * f.limit for f in followers)
        count[0] = count[0] + 1 if full else 0
        if count[0] == LIMIT_READINGS:
            self.say("the speakers are at their limit, so your ears get less quiet than they could. Start again "
                     "with a higher --volume, such as 65.")
            self.note("at the limit")

    def _follow(self, rig, followers: list) -> str:
        self.say(f"{NOW}at the ears, {AIMS[self.aimed][0]}")
        self.say("Quiet at your ears. p moves it to the phone, b l r choose the ears, c checks, a aims again, q stops.")
        guard = RunawayGuard(rig, self._steer())
        while True:
            try:
                follow(rig, followers, FOREVER_SEC, guard)
                return "off"  # the followers gave up, which the guard has already said
            except _Leave as leave:
                hush(rig, followers)
                if leave.to == "realign":
                    return realign(self, rig, followers)
                if leave.to != "check":
                    return "ears" if leave.to == "remeasure" else leave.to
            self._check(rig, followers)
            self.say(f"{NOW}at the ears, {AIMS[self.aimed][0]}")

    def _check(self, rig, followers: list) -> None:
        self.rig.phone_clock = ""
        for side in self.check_sides:
            try:
                check(self, rig, followers, side)
            except Spoiled:
                self.check_due = True  # done again once the stall is mended
                raise
            except (RuntimeError, OSError) as problem:  # cancelling at the ears goes on without the phone
                self.say(f"no check, as the phone stopped sending ({problem}). Open its page, tap Start and type c.")
                self.note("no phone", why=str(problem))
                return
