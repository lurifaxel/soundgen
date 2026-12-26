"""Live mode that can move the quiet spot from the phone to your ears, and back. Start at `LiveEars.run`.

It starts as live mode does: quiet where the phone is. `e` moves the quiet spot to your ears. The first
time, the phone is held at each ear (and, with the camera, at a few head positions) while test tones play.
After that the phone can be put down: the MacBook microphone follows the noise, the camera moves the aim
with your head, and switching between phone and ears takes a few seconds.

Press a key, without Enter:

    e  quiet at your ears       p  quiet at the phone
    b  aim at both ears         l  left ear only      r  right ear only
    c  at the ears: measure what each ear gains, with the phone held there
    a  aim again, when the quiet has faded: the phone at one ear for a few seconds
    m  measure the ears again   space  anti-tones off and on    q  stop
    w  sweep the phone beside each ear, for a wider area

The first measurement is a pause of under two seconds at each ear (`live_ears_raw.py`), with the camera saying
when, so nothing is pressed. `w` measures a wider area by moving the phone about (`live_ears_sweep.py`). What is
measured is kept, and the next run starts cancelling on it by itself (`live_ears_saved.py`).

A stall of the Mac's sound, or a changed volume, does not end it: the anti-tones go silent, the speakers
play their short test again, and it goes on (as `first_run/recover.py` does for the guided run).

The calibration is that of the guided run (`ear_session.py`). The following is steadier (`solve/steady_follow.py`):
only the noise's turn is followed. `--adaptive` uses the guided run's own (`solve/ear_follow.py`) instead.
"""

from __future__ import annotations

import time
from argparse import Namespace
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import numpy as np

from noise_cancelling import ear_session
from noise_cancelling.ear_session import (
    back_off_if_distorting,
    follow,
    hush,
    learn_speakers,
    start_following,
    tune_in,
)
from noise_cancelling.first_run.checks import Runaway, RunawayGuard
from noise_cancelling.first_run.listen import Faded, typed
from noise_cancelling.first_run.recording import Spoiled
from noise_cancelling.first_run.recover import _common_factor, _turned
from noise_cancelling.first_run.session_log import encode
from noise_cancelling.live import Live, live
from noise_cancelling.live_ears_aim import Pointer
from noise_cancelling.live_ears_hands import AWAY_SEC, put_down, wait_for
from noise_cancelling.live_ears_holds import Remeasure, hold_ears
from noise_cancelling.live_ears_measure import check, keep_noise_level, realign
from noise_cancelling.live_ears_raw import leave_out, quick_ears
from noise_cancelling.live_ears_saved import save, speaker_test, speakers_then_saved
from noise_cancelling.live_ears_sweep import sweep_ears
from noise_cancelling.play.keys import TOGGLE
from noise_cancelling.solve.ear_positions import MeasuredPosition, ears_at
from noise_cancelling.solve.steady_follow import SteadyFollower

AIMS = {"b": ("both ears", (0, 1)), "l": ("the left ear only", (0,)), "r": ("the right ear only", (1,))}
SIDES = ("LEFT", "RIGHT")
GO_TO = {"q": "q", "p": "phone", "e": "ears"}
HELP = "e ears, p phone, b both, l left, r right, c check, a aim again, m again, w wider area, space off and on, q stop"
FOREVER_SEC = 8 * 3600.0
MOST_STALLS, STALLS_WITHIN_SEC = 4, 120.0  # more than this, and the Mac is too busy to go on
FAR_M = 0.08  # the phone's microphone this far from the ear is not at it; the camera is off by a few cm itself
FIND_TRIES = 3
SIT_SEC = 2.0
AT_LIMIT, LIMIT_READINGS = 0.9, 15  # of a speaker's ceiling, for so many readings in a row
# Lines the app's window reads (`window/state.py`).
NOW, ASKED = "now: ", "asked: "


class _Leave(Exception):
    """A key asks for something else than what is going on."""

    def __init__(self, to: str) -> None:
        super().__init__(to)
        self.to = to


class LiveEars:
    def __init__(self, rig, phone, player, *, args: Namespace | None = None, positions: int = 5, head=None,
                 max_tones: int = 5, read: Callable[[], str | None] = typed, tell: Callable[[str], object] = print,
                 clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep,
                 check_sides: tuple[str, ...] = ("left", "right"), follower: type = SteadyFollower,
                 sweep: bool = False, store: Path | None = None, voice: Callable[[str], object] = lambda words: None,
                 start: str = "phone", take_raw: Callable | None = None) -> None:
        self.rig, self.phone, self.player = rig, phone, player
        self.args = args or ear_session.parse_args([])
        self.args.max_tones = self.max_tones = max_tones
        self.head = head  # says which way the head has moved: `offset()` and `restart()`
        self.places = positions if head else 1
        self.read, self.say, self.clock, self.sleep = read, tell, clock, sleep
        self.aimed = "b"
        self.references: list = []
        self.positions: list[MeasuredPosition] = []  # where the ears were measured; empty until they are
        self.last = "phone"  # what space goes back to after off
        self.muted = False  # space was pressed: no anti-tones until it is pressed again
        self.typed_ahead: list[str] = []  # keys pressed during a check, taken after it
        self.history: list[dict] = []
        self.stalls: list[float] = []  # when each was mended
        self.check_due = False  # a check that a stall cut short
        self.check_sides = check_sides  # which ears a check asks for
        self.voice = voice  # shows large what to do next; nothing is spoken (`live_ears_hands.py`)
        self.start = start  # where it begins: "phone" or "ears"
        self.take_raw = take_raw  # records the phone's raw sound for the quick measurement (`live_ears_raw.py`)
        self.follower = follower  # how the noise is followed at the ears
        self.store = store  # where a measurement is kept for later runs (`live_ears_saved.py`)
        self.noise_level = None  # of each tone at the Mac, as it was when the ears were measured
        self.use_saved = True  # until it is asked to measure, or what is saved does not fit
        self.sweep = sweep and head is not None  # one sweep of the phone instead of holds (`live_ears_sweep.py`)
        if sweep and head is None:
            tell("--sweep needs the camera, so the ears are measured without it")
        self.sweep_asked = self.sweep  # what m goes back to after w
        self.left_out, self.takes = set(), None  # tones not played, and where the phone's sound is kept

    def run(self) -> None:
        mode = self.start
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
        elif line in ("m", "w"):
            return self._measure_again(line == "w", at)
        elif line in ("", TOGGLE):
            return self.last if at == "off" else "off"
        elif line in GO_TO:
            return "" if GO_TO[line] == at else GO_TO[line]
        else:
            self.say(HELP)
        return ""

    def _measure_again(self, wider: bool, at: str) -> str:
        if wider and self.head is None:
            self.say("sweeping for a wider area needs the camera")
            return ""
        self.positions, self.use_saved, self.sweep = [], False, wider or self.sweep_asked
        return "remeasure" if at == "ears" else "ears"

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
            if line in (None, "", TOGGLE):
                return None if line is None else ""  # live mode's own off and on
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
        self.say("cancelling OFF. Space switches it on again.")
        while True:
            line = self.read()
            if line is not None and (to := self.command(line, "off")):
                return to
            self.sleep(0.1)

    # At the ears

    def ask(self, prompt: str) -> str:
        self.say(ASKED + prompt)
        while (line := self.read()) in (None, TOGGLE):
            if line == TOGGLE:
                self.toggle_mute()
            self.sleep(0.1)
        self.leave_if_asked(line)
        for side, name in enumerate(SIDES):
            if f"at your {name} ear" in prompt:
                self._say_where(side, name.lower())
        return line

    def toggle_mute(self) -> None:
        """Space while something is asked: it does not answer, and counts once cancelling goes on."""
        self.muted = not self.muted
        self.say("anti-tones OFF until you press space again" if self.muted else "anti-tones on again")

    def leave_if_asked(self, line: str) -> None:
        if line in ("q", "p"):
            raise _Leave("q" if line == "q" else "phone")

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
            followers = start_following(self.args, rig, self.references, self.chosen(seat), self.follower)
            keep_noise_level(self, rig, followers, fresh)
            leave_out(self, followers)
            if fresh:
                back_off_if_distorting(rig, followers)
            return self._follow(rig, followers)
        except _Leave as leave:
            return leave.to
        except Spoiled as problem:
            return self._recover(str(problem))
        except Remeasure:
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
        self.references = [replace(new, drift=old.drift) for old, new in zip(self.references, fresh, strict=True)]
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

    def _test_speakers(self, quiet: bool = False) -> list:
        """The first speaker test, again after anything that spoiled it. `quiet` is enough to check what is saved."""
        while True:
            try:
                references = tune_in(self.rig, learn_speakers(*speaker_test(self, quiet)))
                if getattr(self.rig, "slips", 0):
                    self.note("stall in speaker test")  # to tell where stalls come from
                return references
            except Spoiled as problem:
                self._count_stall(str(problem))
                self.rig.watch()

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
        self.rig.phone_clock, self.left_out = "", set()
        getattr(self.rig, "watch", lambda: None)()
        frequencies = self._find_tones()
        self.say("the MacBook hears " + ", ".join(f"{f:.1f} Hz" for f in frequencies))
        if (saved := speakers_then_saved(self)) is not None:
            self.positions = saved
            return
        self.need_phone()
        if self.sweep or self.take_raw:
            positions = sweep_ears(self) if self.sweep else quick_ears(self)
            self.phone_down()
            self._measured(positions)
            return
        positions = hold_ears(self)
        self.ask("Put the phone down, sit as before and press Enter to start cancelling.")
        self._measured(positions)

    def sit_sec(self) -> float:
        """How long to give the person to settle before the speaker test."""
        return SIT_SEC

    def phone_down(self) -> None:
        wait_for(self, "Put the phone down and sit as before: cancelling starts by itself.",
                 "Done. Put the phone down.", put_down(self.head), AWAY_SEC, ASKED)

    def need_phone(self) -> None:
        """Called before the ears are measured with the phone. `user_mode/session.py` waits for it here."""

    def _measured(self, positions: list[MeasuredPosition]) -> None:
        self.positions = positions
        self.note("measured", frequencies_hz=list(self.rig.frequencies),
                  positions_m=[p.offset for p in positions],
                  ears=[[[{"noise": ear.noise, "paths": ear.paths} for ear in tone] for tone in p.tones]
                        for p in positions])
        if self.store:
            save(self.store, self)

    def chosen(self, tones: list) -> list:
        """Of each tone's two ears, those aimed at."""
        return [[pair[side] for side in AIMS[self.aimed][1]] for pair in tones]

    def _steer(self) -> Callable[[list], None]:
        """What `follow` calls after each correction: take keys, and point the aim."""
        point = Pointer(self)
        told = [-1.0]
        gone = [False]
        at_limit = [0]

        def steer(followers: list) -> None:
            if self.check_due:
                self.check_due = False
                raise _Leave("check")
            self._take_key()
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
                self.note("following", head_m=offset, noise=[f.level for f in followers], **point.outside(),
                          commands=np.array([f.commands(0.0) for f in followers]),
                          silenced=[getattr(f, "why", "") or f.lost for f in followers])

        return steer

    def _take_key(self) -> None:
        line = self.typed_ahead.pop(0) if self.typed_ahead else self.read()
        if line is not None and (to := self.command(line, "ears")):
            raise _Leave(to)

    def _watch_the_limit(self, followers: list, count: list[int]) -> None:
        """Say once that the speakers cannot play as loud as the aim asks."""
        full = any(np.abs(f.commands(0.0)).max() >= AT_LIMIT * f.limit for f in followers)
        count[0] = count[0] + 1 if full else 0
        if count[0] == LIMIT_READINGS:
            self.say("the speakers are at their limit, so your ears get less quiet than they could. Start again "
                     "with a higher --volume, such as 75.")
            self.note("at the limit")

    def _follow(self, rig, followers: list) -> str:
        self.say(f"{NOW}at the ears, {AIMS[self.aimed][0]}")
        self.say("Quiet at your ears. p moves it to the phone, b l r choose the ears, c checks, a aims again, q stops.")
        guard, checking = RunawayGuard(rig, self._steer()), False
        while True:
            try:
                if self.muted:
                    raise _Leave("off")
                if checking:
                    checking = False
                    self._check(rig, followers)
                    self.say(f"{NOW}at the ears, {AIMS[self.aimed][0]}")
                follow(rig, followers, FOREVER_SEC, guard)
                return "off"  # the followers gave up, which the guard has already said
            except _Leave as leave:
                hush(rig, followers)
                if leave.to == "check":
                    checking = True
                elif (to := self._after(leave.to, rig, followers)) is None:
                    guard = RunawayGuard(rig, self._steer())
                else:
                    return to

    def _after(self, to: str, rig, followers: list) -> str | None:
        """Where a key leads from cancelling at the ears: None to go on cancelling there."""
        if to == "realign":
            return realign(self, rig, followers)
        if to == "off":
            to = self._paused()
            return None if to == "ears" and self.positions else to
        return "ears" if to == "remeasure" else to

    def _paused(self) -> str:
        """Silent, with everything kept, until a key asks for something."""
        self.note("mode", mode="off")
        to = self.off()
        self.muted = False
        if to == "ears":
            self.note("mode", mode="ears")
            self.say(f"{NOW}at the ears, {AIMS[self.aimed][0]}")
        return to

    def listen_for_off(self) -> None:
        """While a check plays the anti-tones: space stops them."""
        line = self.read()
        if line == TOGGLE:
            self.muted = True
            raise _Leave("off")
        if line is not None:
            self.typed_ahead.append(line)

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
