"""Quiet where the phone lies, beside your head, after one measurement there. Start at `BesideEars`.

`scripts/phone_beside.py` runs it. It waits for a steady tone, asks for the phone to be put down about 20 cm beside the
head, and after one Enter measures there once, as ear mode measures one ear (`live_ears_raw.py`), and cancels at
`STRENGTH` of what would silence that spot: the ears are not quite where the phone is. The command says it: space off
and on, q stops. Why: docs/experiments, "the phone as an extra microphone" (simulated).

The MacBook follows the noise. Where it cannot hear the noise well under the anti-tone, it does not follow what it
reads then, as the by-ear mode does not: it listens in silence first, holds that, and listens again now and then.

What it found is kept for always-on (`always_on/saved.py`), which then starts from it without the phone. A later
check at the phone that reads less than `PASS_DB` quieter takes it back.

With `unattended`, in seconds, nobody is asked anything: the phone stays where it was left, how much quieter it hears
the tone is measured off against on, early, every `CHECK_EVERY_SEC` and at the end, and `verdict` sums it up.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import replace

import numpy as np

from noise_cancelling.always_on.saved import Store
from noise_cancelling.ear_session import _resume
from noise_cancelling.live_ears import NOW, LiveEars, _Leave
from noise_cancelling.play.keys import TOGGLE
from noise_cancelling.solve.ear_positions import MeasuredPosition
from noise_cancelling.solve.start_guess import mac_model
from noise_cancelling.solve.steady_follow import (
    FAINT_AT_MAC,
    FOLLOW_AT_MOST,
    SILENT_READINGS,
    SLEW,
    listen_in_silence,
    silent_readings,
)

# Of the anti-tone that silences the phone's spot: gives up a little there, and is louder at the ears less often.
STRENGTH = 0.7
RECHECK_SEC = 60.0  # while the noise is held, not followed: listened to again this often
FIRST_CHECK_SEC, CHECK_EVERY_SEC = 5.0, 300.0  # of the unattended checks, from when cancelling began
CHECK_ROUNDS, SETTLE_SEC = 3, 1.5  # off and on in turn, each given this long before the phone is read
PASS_DB = 3.0  # quieter at the phone for a PASS; at `STRENGTH` an exact measurement gives 10
TONE_WAIT_SEC = 120.0  # unattended, without a steady tone for this long: give up
PUT_DOWN = ("Put the phone down about 20 cm beside your head, its microphone up, sit or lie as you will and press "
            "Enter. Leave it there.")
QUIET = "Cancelling, aimed beside your head. Space switches the anti-tone off and on, q stops."
WORDS = {"at the ears, the left ear only": "cancelling beside your head", "your left ear": "the phone's spot",
         "left ear": "phone's spot"}


class BesideEars(LiveEars):
    phone_lies = True  # it is where it will stay: nothing is asked before the recording

    def __init__(self, *args, tell=print, unattended: float = 0.0, **how) -> None:
        super().__init__(*args, tell=lambda words: tell(_reword(words)), **{**how, "store": None, "start": "ears",
                                                                            "positions": 1, "check_sides": ()})
        self.aimed, self.sides = "l", (0,)
        self.unattended = unattended
        self.switched_off = False  # by space, with the following going on
        self.checks: list[dict] = []  # each: seconds after cancelling began, dB quieter at the phone
        self.failed = ""  # why nothing more can be measured
        self._begin_again()

    def _begin_again(self) -> None:
        self.full: list = []  # each follower's aim
        self.cancelling_since = self.listened_at = None
        self.due = FIRST_CHECK_SEC

    def calibrate(self) -> None:
        self._wait_for_a_tone()
        if not self.unattended:
            self.ask(PUT_DOWN)
        super().calibrate()

    def _wait_for_a_tone(self) -> None:
        began, told = self.clock(), False
        while True:
            try:
                self.rig.find_tones(self.args.listen_sec, self.args.max_tones)
                return
            except SystemExit:
                if not told:
                    self.say(f"{NOW}waiting for a steady tone. Turn the noise on (q stops).")
                    told = True
            if self.unattended and self.clock() - began > TONE_WAIT_SEC:
                raise SystemExit(f"no steady tone in {TONE_WAIT_SEC:.0f} s")
            if (line := self.read()) is not None:
                self.leave_if_asked(line)
            self.sleep(0.5)

    def off(self) -> str:
        """Unattended, anything that ends the cancelling ends the run: nobody is there to switch it on again."""
        return "q" if self.unattended else super().off()

    def phone_down(self) -> None:
        """It already is."""

    def _measured(self, positions: list[MeasuredPosition]) -> None:
        super()._measured([weaker(position, STRENGTH) for position in positions])

    def command(self, line: str, at: str) -> str:
        """While cancelling, space only mutes: the following goes on, so it is back at once."""
        if at != "ears" or line == "q":
            return super().command(line, at)
        if line in ("", TOGGLE):
            self.switched_off = not self.switched_off
            self.note("off" if self.switched_off else "on")
            self.say("anti-tone OFF" if self.switched_off else "anti-tone ON")
        else:
            self.say(QUIET)
        return ""

    def _follow(self, rig, followers: list) -> str:
        self.played_on = rig
        self._begin_again()
        return super()._follow(rig, followers)

    def _steer(self) -> Callable[[list], None]:
        steer = super()._steer()

        def beside(followers: list) -> None:
            if not self.full:
                self.full = [follower.aim.copy() for follower in followers]
                self.cancelling_since = self.clock()
                for follower in followers:
                    follower.slew = SLEW
                self._keep(followers, True)  # the measurement has already heard it quieter at the phone
            steer(followers)
            self._hold_where_drowned(followers)
            self._set(followers, not self.switched_off)
            if self.unattended:
                self._check_when_due(followers)

        return beside

    def _keep(self, followers: list, good: bool) -> None:
        """Save each tone's setting for always-on, or forget it where the phone did not hear it quieter."""
        if not self.takes or self.full[0].size != 2:  # nothing to keep it by, or a third speaker
            return
        store = Store(self.takes.parents[1] / "always-on" / "settings.json", "desk", mac_model())
        for hz, full, follower in zip(self.rig.frequencies, self.full, followers, strict=True):
            if np.any(full):  # not left out
                paths = follower.paths.now
                both = complex(paths.sum())
                store.put(hz, tuple(-full * both) if good else None, tuple(paths / both), abs(both))

    def _unheard(self, follower, full: np.ndarray) -> bool:
        """Whether what the MacBook reads while the anti-tone plays says too little to follow by."""
        return bool(follower.heard_level < FAINT_AT_MAC or abs(np.dot(full, follower.paths.now)) > FOLLOW_AT_MOST)

    def _hold_where_drowned(self, followers: list) -> None:
        for i, (follower, full) in enumerate(zip(followers, self.full, strict=True)):
            if self.listened_at is None:
                if not self._unheard(follower, full):
                    continue
                self.say(f"{NOW}listening: the anti-tone would drown the tone at the MacBook, so keep it quiet for "
                         "ten seconds or so")
                listen_in_silence(self.rig, followers, i)
                self.listened_at = self.clock()
                self.note("held", off_pitch_hz=follower.drift / (2.0 * math.pi), noise_at_mac=follower.heard_level,
                          doubt_hz=follower.pitch_doubt_hz())
                self.say(QUIET)
            elif self.clock() - self.listened_at >= RECHECK_SEC:
                slipped = follower.hear_again(*silent_readings(self.rig, followers, i, SILENT_READINGS // 3))
                self.listened_at = self.clock()
                self.note("checked", slipped_deg=math.degrees(slipped))
            follower.holding = True

    def _set(self, followers: list, on: bool) -> None:
        """Each follower's aim, or nothing, and heard at once."""
        changed = False
        for follower, full in zip(followers, self.full, strict=True):
            aim = full if on else np.zeros_like(full)
            if not np.array_equal(aim, follower.aim):
                follower.aim_to(aim)
                follower.turn()
                changed = True
        if changed or self.listened_at is not None:
            _resume(self.played_on, followers)

    def _check_when_due(self, followers: list) -> None:
        since = self.clock() - self.cancelling_since
        if since < min(self.due, self.unattended):
            return
        last = since >= self.unattended
        self._check_at_phone(followers, since)
        self.due = since + CHECK_EVERY_SEC
        if last:
            raise _Leave("q")

    def _check_at_phone(self, followers: list, since: float) -> None:
        """How much quieter the phone hears the tone with the anti-tone on than off, in turns."""
        heard: dict[bool, list[float]] = {False: [], True: []}
        try:
            for _ in range(CHECK_ROUNDS):
                for on in (False, True):
                    self._set(followers, on)
                    self.played_on.sleep(SETTLE_SEC)
                    self.rig.phone_clock = ""
                    heard[on].append(float(np.abs(self.rig.phone_tones()[0][0])))
        except (RuntimeError, OSError) as problem:
            self.failed = f"the phone stopped sending: {problem}"
            self.note("no phone", why=str(problem))
            raise _Leave("q") from problem
        off, on = (float(np.median(heard[state])) for state in (False, True))
        gain = 20.0 * math.log10(max(off, 1e-12) / max(on, 1e-12))
        self.checks.append({"at_sec": since, "quieter_db": gain, "off": off, "on": on})
        self._keep(followers, float(np.median([check["quieter_db"] for check in self.checks])) >= PASS_DB)
        self.note("phone check", at_sec=since, quieter_db=gain)
        self.say(f"at the phone: {gain:.1f} dB quieter with the anti-tone on, {since:.0f} s after it began")


def verdict(session: BesideEars | None, stopped: str = "") -> tuple[str, dict]:
    """The line to print last, "RESULT: PASS ..." or "RESULT: FAIL ...", and the same for the report."""
    checks = session.checks if session else []
    gains = [check["quieter_db"] for check in checks]
    why = [reason for reason in (stopped, session.failed if session else "") if reason]
    if session and not stopped:
        why += [event["why"] for event in session.history if event["kind"] == "stopped"][:3]
    if not gains:
        why.append("nothing was measured at the phone")
    elif np.median(gains) < PASS_DB:
        why.append(f"only {np.median(gains):.1f} dB quieter at the phone")
    found = {"passed": not why, "checks": checks, "why": why}
    if why:
        return f"RESULT: FAIL: {'; '.join(why)}", found
    held = ", held from silence" if session.listened_at is not None else ""
    return (f"RESULT: PASS: {float(np.median(gains)):.1f} dB quieter at the phone (first {gains[0]:.1f}, last "
            f"{gains[-1]:.1f}, {len(gains)} checks{held}; not measured at the ears)"), found


def weaker(position: MeasuredPosition, strength: float) -> MeasuredPosition:
    """As if the speakers reached the spot that much better, so that the aim asks that much less of them."""
    tones = [[replace(ear, paths=ear.paths / strength) for ear in tone] for tone in position.tones]
    return replace(position, tones=tones)


def _reword(words: str) -> str:
    if words.startswith("Quiet at your ears"):  # its keys for ears and phone do not fit here
        return QUIET
    for said, meant in WORDS.items():
        words = words.replace(said, meant)
    return words
