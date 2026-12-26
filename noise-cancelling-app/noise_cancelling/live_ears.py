"""Live mode that can move the quiet spot from the phone to your ears, and back. Start at `LiveEars.run`.

It starts as live mode does: quiet where the phone is. `e` moves the quiet spot to your ears. The first
time, the phone is held at each ear (and, with the camera, at a few head positions) while test tones play.
After that the phone can be put down: the MacBook microphone follows the noise, the camera moves the aim
with your head, and switching between phone and ears takes a few seconds.

Type a letter and Enter:

    e  quiet at your ears       p  quiet at the phone
    b  aim at both ears         l  left ear only      r  right ear only
    c  at the ears: measure what each ear gains, with the phone held there
    m  measure the ears again   Enter  cancelling off and on    q  stop

With `--unattended 180` nobody is needed: leave the phone where it is. It goes to "the ears" (that one spot),
measures what is gained there after 10 s and again after the given time, and stops. That shows how long the
quiet holds with only the MacBook microphone following.

A stall of the Mac's sound, or a changed volume, does not end it: the anti-tones go silent, the speakers
play their short test again, and it goes on (as `first_run/recover.py` does for the guided run).

The calibration and the following are those of the guided run (`ear_session.py`, `solve/ear_follow.py`).
"""

from __future__ import annotations

import time
from argparse import Namespace
from collections.abc import Callable
from datetime import UTC, datetime

import numpy as np

from noise_cancelling import ear_session
from noise_cancelling.ear_rig import STALLED, Rig
from noise_cancelling.ear_session import (
    back_off_if_distorting,
    check_ear,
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
from noise_cancelling.first_run.recording import RecordingMacAudio, RecordingRig, Spoiled
from noise_cancelling.first_run.recover import _common_factor, _turned
from noise_cancelling.first_run.session_log import SessionLog, encode
from noise_cancelling.live import Live, live
from noise_cancelling.paths import APP_ROOT
from noise_cancelling.play.devices import resolve_input_device
from noise_cancelling.play.mac_audio import SAMPLE_RATE
from noise_cancelling.play.players import ToneSet
from noise_cancelling.solve.ear_aim import aim
from noise_cancelling.solve.ear_positions import HeadAim, MeasuredPosition, ears_at

AIMS = {"b": ("both ears", (0, 1)), "l": ("the left ear only", (0,)), "r": ("the right ear only", (1,))}
SIDES = ("LEFT", "RIGHT")
GO_TO = {"q": "q", "p": "phone", "e": "ears"}
HELP = "e ears, p phone, b both ears, l left, r right, c check, m measure again, Enter off and on, q stop"
FOREVER_SEC = 8 * 3600.0
MOST_STALLS, STALLS_WITHIN_SEC = 4, 120.0  # more than this, and the Mac is too busy to go on
CAMERA_EVERY_SEC = 1 / 12  # faces looked for this often at most: a busy Mac stalls its sound
# Lines the app's window reads (`window/state.py`).
NOW, ASKED = "now: ", "asked: "


class _Remeasure(Exception):
    """The speakers sound too different for the short test to make up for."""


class _Leave(Exception):
    """A key asks for something else than what is going on."""

    def __init__(self, to: str) -> None:
        super().__init__(to)
        self.to = to


class LiveEars:
    def __init__(self, rig, phone, player, *, args: Namespace | None = None, positions: int = 5, head=None,
                 max_tones: int = 5, read: Callable[[], str | None] = typed, tell: Callable[[str], object] = print,
                 clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep) -> None:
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
        elif line == "c" and at == "ears":
            return "check"
        elif line == "m":
            self.positions = []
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
        return line

    def at_ears(self) -> str:
        self.last = "ears"
        self.silence()
        try:
            fresh = not self.positions
            if fresh:
                self.calibrate()
            rig = Faded(self.rig)  # no clicks when the sound comes and goes
            seat = ears_at(self.positions, np.zeros(3)) if len(self.positions) > 1 else self.positions[0].tones
            followers = start_following(self.args, rig, self.references, self._chosen(seat))
            if fresh:
                back_off_if_distorting(rig, followers)
            return self._follow(rig, followers)
        except _Leave as leave:
            return leave.to
        except Spoiled as problem:
            return self._recover(str(problem))
        except _Remeasure:
            self.positions = []
            return "ears"
        except Runaway as problem:
            self.positions = []
            self.say(f"{problem} Type e to measure your ears again, or p for the phone.")
            self.note("stopped", why=str(problem))
        except (SystemExit, RuntimeError, OSError) as problem:  # no tone, a silent phone, distortion
            self.say(f"could not cancel at the ears: {problem}")
            self.note("stopped", why=str(problem))
        self.last = "phone"
        return "off"

    # After a stall or a volume change

    def mend(self, problem: str, positions: list[MeasuredPosition]) -> list[MeasuredPosition] | None:
        """Play the speaker test again and turn what was measured by how the speakers now sound.

        None if they sound too different for that. The phone is not needed.
        """
        while True:
            self._count_stall(problem)
            try:
                self.rig.watch()
                self.rig.play(np.zeros((len(self.rig.frequencies), 2), dtype=complex))
                fresh = learn_speakers(self.args, self.rig, len(self.rig.frequencies))
                break
            except Spoiled as again:
                problem = str(again)
        factors = [_common_factor(old.paths, new.paths) for old, new in zip(self.references, fresh, strict=True)]
        self.note("mended", why=problem, factors=[f for f in factors if f is not None])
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
        while True:
            try:
                return [hold_at(self.args, self.rig, self.references, side, self.ask) for side in SIDES], positions
            except Spoiled as problem:  # this place is measured again
                mended = self.mend(str(problem), positions)
                if mended is None:
                    raise _Remeasure from problem
                positions = mended

    def calibrate(self) -> None:
        """Measure the speakers, then both ears at each head position."""
        self.rig.phone_clock = ""
        getattr(self.rig, "watch", lambda: None)()
        frequencies = self.rig.find_tones(self.args.listen_sec, self.args.max_tones)
        self.say("the MacBook hears " + ", ".join(f"{f:.1f} Hz" for f in frequencies))
        self.ask("Sit as you will sit, keep still and press Enter: the speakers play two short sets of test tones.")
        self.references = self._test_speakers()
        if self.head:
            self.head.restart()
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
        self.ask("Put the phone down, sit as before and press Enter to start cancelling.")
        self.positions = positions
        self.note("measured", frequencies_hz=list(self.rig.frequencies),
                  positions_m=[p.offset for p in positions],
                  ears=[[[{"noise": ear.noise, "paths": ear.paths} for ear in tone] for tone in p.tones]
                        for p in positions])

    def _chosen(self, tones: list) -> list:
        """Of each tone's two ears, those aimed at."""
        return [[pair[side] for side in AIMS[self.aimed][1]] for pair in tones]

    def _steer(self) -> Callable[[list], None]:
        """What `follow` calls after each correction: take keys, and point the aim."""
        moving = self.head is not None and len(self.positions) > 1
        head = HeadAim(self.positions, self.head.offset, self.say) if moving else None
        told = [-1.0]

        def steer(followers: list) -> None:
            if self.check_due:
                self.check_due = False
                raise _Leave("check")
            line = self.read()
            if line is not None and (to := self.command(line, "ears")):
                raise _Leave(to)
            self._point(followers, head)
            if self.clock() - told[0] >= 1.0:
                told[0] = self.clock()
                offset = self.head.offset() if self.head else None
                self.note("following", head_m=offset, noise=[f.level for f in followers],
                          commands=np.array([f.commands(0.0) for f in followers]))

        return steer

    def _point(self, followers: list, head: HeadAim | None) -> None:
        """Aim at the chosen ears, where the head now is if the camera follows it."""
        if head:
            head.positions = [MeasuredPosition(p.offset, self._chosen(p.tones)) for p in self.positions]
            head(followers)
            return
        for follower, ears in zip(followers, self._chosen(self.positions[0].tones), strict=True):
            if follower.level:
                follower.aim = aim(ears, follower.level, follower.limit)

    def _follow(self, rig, followers: list) -> str:
        self.say(f"{NOW}at the ears, {AIMS[self.aimed][0]}")
        self.say("Quiet at your ears. p moves it to the phone, b l r choose the ears, c checks, q stops.")
        guard = RunawayGuard(rig, self._steer())
        while True:
            try:
                follow(rig, followers, FOREVER_SEC, guard)
                return "off"  # the followers gave up, which the guard has already said
            except _Leave as leave:
                hush(rig, followers)
                if leave.to == "remeasure":
                    return "ears"
                if leave.to != "check":
                    return leave.to
            self._check(rig, followers)
            self.say(f"{NOW}at the ears, {AIMS[self.aimed][0]}")

    def _check(self, rig, followers: list) -> None:
        self.rig.phone_clock = ""
        for side in ("left", "right"):
            result = check_ear(rig, followers, side, self.ask)
            if result.get("lost") == ear_session.SLIPPED:
                self.check_due = True  # done again once the stall is mended
                raise Spoiled(STALLED)
            self.note("check", **result)
            if "reduction_db" in result:
                self.say(f"{side} ear measured {result['reduction_db']:.1f} dB quieter, aiming at "
                         f"{AIMS[self.aimed][0]}")


class Unattended:
    """Types for a person who is not there: go to the ears, answer each question, check twice, stop."""

    def __init__(self, seconds: float, tell: Callable[[str], object] = print,
                 clock: Callable[[], float] = time.monotonic, first_sec: float = 10.0) -> None:
        self.say, self.clock = tell, clock
        self.checks_at = [first_sec, max(seconds, first_sec)]
        self.lines = ["e"]
        self.since: float | None = None  # when cancelling at the ears began

    def tell(self, words: str) -> None:
        self.say(words)
        if words.startswith(ASKED):
            self.lines.append("")
        elif words.startswith(NOW + "at the ears") and self.since is None:
            self.since = self.clock()
        elif words.startswith(("could not", "the anti-tones are off")) or "Type e to measure" in words:
            self.lines = ["q"]

    def read(self) -> str | None:
        if self.lines:
            return self.lines.pop(0)
        if self.since is None:
            return None
        if not self.checks_at:
            return "q"
        if self.clock() - self.since < self.checks_at[0]:
            return None
        self.say(f"checking {self.clock() - self.since:.0f} s after cancelling began")
        self.checks_at.pop(0)
        return "c"


def run(args: Namespace, view) -> None:
    """`live_cancel.py --ears`: open the Mac's sound and camera, run, and keep what happened.

    The caller has set the volume and the sound output.
    """
    from noise_cancelling.phone.client import STEADY_MIC, Phone
    from noise_cancelling.play.devices import resolve_output_device
    from noise_cancelling.play.test_noise import TestNoise

    log = SessionLog.new(APP_ROOT / "runs" / "live-ears")
    print("This records sound, which may hold speech. It stays in", log.folder, flush=True)
    mac = RecordingMacAudio(ToneSet(SAMPLE_RATE, args.max_tones), log)
    anti_device = resolve_output_device(args.speakers, role="anti")[0]
    stream = noise = head = session = None
    try:
        stream = mac.open(resolve_input_device(args.microphone), anti_device)
        noise = TestNoise(args, anti_device) if args.source_wav else None
        phone = Phone(args.server_url, args.server_root, STEADY_MIC)
        head = None if args.no_camera or args.unattended else _camera(log, args.lid_deg, view)
        settings = ear_session.parse_args([])
        settings.speakers, settings.microphone = args.speakers, args.microphone
        stream.start()
        if noise:
            noise.stream.start()
        phone.prepare()
        typing = {}
        if args.unattended:
            nobody = Unattended(args.unattended)
            typing = {"read": nobody.read, "tell": nobody.tell}
        session = LiveEars(RecordingRig(Rig(mac, phone), log), phone, mac.player, args=settings,
                           positions=1 if args.unattended else args.positions, head=head,
                           max_tones=args.max_tones, **typing)
        session.run()
    except KeyboardInterrupt:
        pass
    finally:
        for sound in (stream, noise and noise.stream):
            if sound:
                sound.stop()
                sound.close()
        if head:
            head.close()
        mac.close()
        log.write("report.json", {"started_utc": datetime.now(UTC).isoformat(), "volume": args.volume,
                                  "positions": args.positions, "source_wav": str(args.source_wav or ""),
                                  "history": session.history if session else []})
        log.close()
        print("saved", log.folder / "report.json", flush=True)


def _camera(log: SessionLog, lid_deg: float, view):
    try:
        from noise_cancelling.first_run.camera import HeadWatch

        return HeadWatch(log, lid_deg=lid_deg, view=view, every_sec=CAMERA_EVERY_SEC)
    except (ImportError, RuntimeError, OSError) as problem:
        print(f"warning: no camera, so the aim will not follow your head: {problem}. "
              "For the camera: pip install -r requirements-camera.txt", flush=True)
        return None
