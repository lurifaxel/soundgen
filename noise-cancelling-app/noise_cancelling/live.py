"""Cancel where the phone is, within seconds, and keep correcting while you move. Start at `live`.

No calibration and no holds. The phone stays by your ear and is listened to all the time. The tone is found,
a short test tone shows how the Mac's speakers sound at the phone, and from then on every reading corrects
the anti-tone. Move the phone far enough and what was learned stops fitting: the anti-tone goes silent and
it is learned again. Enter switches cancelling off and on, q and Enter stops.

Several tones can be asked for. The loudest is always kept at. Each of the others is left alone when it does not
get clearly quieter, as one that wanders or drowns in other sound would only be made louder. Switching off and
on tries them all again.

The quiet spot is at the phone. The ears gain as far as they are near it, which is farther for a low tone.
"""

from __future__ import annotations

import math
import statistics
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field, replace

from noise_cancelling.listen.readings import bank_measurements
from noise_cancelling.listen.tones import find_tones
from noise_cancelling.phone.client import PhoneGone
from noise_cancelling.solve.controller import PhasorConfig, PhasorController
from noise_cancelling.track.follow import control_tones

TOO_LOUD_DB = -3.0  # clearly louder than before cancelling: better silent and learning again than playing on
TOO_LOUD_STEPS = 2
# A moved phone can leave the anti-tone circling a little below the noise, which never looks broken enough for
# the controller to start over by itself.
# A reading is poor under NEVER_DB, or under POOR_DB when it is also LOST_DB short of the tone's best.
NEVER_DB, POOR_DB, LOST_DB = 3.0, 10.0, 8.0
POOR_OF, POOR_AMONG = 5, 8  # this many of the latest readings being poor starts it over
# An extra tone, after the loudest: it must hold steady to be tried, and earn its place.
EXTRA_SCATTER = 0.15  # of its level, while listening to it before the test tone
EXTRA_KEEP_DB, EXTRA_AMONG = 6.0, 6  # the middle of its latest readings must be this much quieter
EXTRA_UNHEARD = 2  # test tones it may miss
EXTRA_TRIES = 1  # times it is left alone before it stays so, until Enter switches off and on
TELL_EVERY_SEC = 1.0
AT_LIMIT = 0.98  # of the loudest command
LISTEN_SEC = 1.5
QUIET_PHONE_SEC = 5.0  # its page reports once a second
MARGIN_SEC = 0.7  # reading age and output delay, with room for Wi-Fi


@dataclass
class Heard:
    """What has been seen of one tone since it was last learned."""

    seen: dict = field(default_factory=dict)  # the latest reading, to count each only once
    too_loud: int = 0
    best: float = 0.0
    poor: deque[bool] = field(default_factory=lambda: deque(maxlen=POOR_AMONG))
    gains: deque[float] = field(default_factory=lambda: deque(maxlen=EXTRA_AMONG))
    unheard: int = 0

    def fresh(self) -> None:
        self.too_loud, self.best, self.unheard = 0, 0.0, 0
        self.poor.clear()
        self.gains.clear()

    def main_fails(self, gained: float | None) -> str:
        """Why the loudest tone must be learned again, or ""."""
        if gained is None:  # still being learned
            return ""
        self.best = max(self.best, gained)
        self.too_loud = self.too_loud + 1 if gained < TOO_LOUD_DB else 0
        self.poor.append(gained < max(NEVER_DB, min(POOR_DB, self.best - LOST_DB)))
        if self.too_loud >= TOO_LOUD_STEPS:
            return "got louder"
        return "lost its quiet" if sum(self.poor) >= POOR_OF else ""

    def extra_fails(self, gained: float | None, reason: str) -> bool:
        self.unheard += reason == "probe_not_visible"
        if gained is not None:
            self.gains.append(gained)
        poor = len(self.gains) == self.gains.maxlen and statistics.median(self.gains) < EXTRA_KEEP_DB
        return poor or self.unheard >= EXTRA_UNHEARD or (gained is not None and gained < TOO_LOUD_DB)


class Live:
    def __init__(self, phone, anti, *, max_tones: int = 1, probe: float = 0.04, limit: float = 0.12,
                 tell: Callable[[str], object] = print, clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        self.phone, self.anti = phone, anti
        self.max_tones, self.limit = max_tones, limit
        # The test tone is not tied to the noise's level at the phone, which says nothing about how
        # loud the speakers must play to be heard there.
        # A moving phone turns the anti-tone just as a wrong pitch does, so the pitch is trimmed only slowly:
        # trimmed at the usual rate, a move left it off and the anti-tone circling.
        self.config = PhasorConfig(probe_amplitude=probe, probe_per_source=math.inf, max_amplitude=limit,
                                   recalibrate_after=4, drift_gain=0.05)
        self.tell, self.clock, self.sleep = tell, clock, sleep
        self.frequencies: list[float] = []
        self.controllers: list[PhasorController] = []
        self.on = True
        self.history: list[dict] = []  # one entry a second: time, on or off, each tone
        self.levels: dict[str, float | None] = {}  # for the debug page
        self.heard: list[Heard] = []
        self.left_alone: set[int] = set()
        self.times_left: list[int] = []
        self.heard_on: list[float] = []  # each tone's latest level with cancelling on
        self.told = -math.inf

    def listen(self) -> None:
        """Find the tones, with everything silent, and give each a controller."""
        self.phone.listen_for([])
        while not self.frequencies:
            audio, rate = self.phone.record("listen", LISTEN_SEC)
            found = find_tones(audio, rate, max_tones=self.max_tones)
            self.frequencies = [tone["frequency_hz"] for tone in found]
            if not found:
                self.tell("no steady tone at the phone yet, listening again")
        self.controllers = [PhasorController(self.config) for _ in self.frequencies]
        for extra in self.controllers[1:]:
            extra.config = replace(self.config, max_scatter=EXTRA_SCATTER)
        self.heard = [Heard() for _ in self.frequencies]
        self.times_left = [0] * len(self.frequencies)
        self.phone.listen_for(self.frequencies)
        self.tell("cancelling " + ", ".join(f"{f:.1f} Hz" for f in self.frequencies)
                  + ". Enter switches it off and on, q and Enter stops.")

    def run(self, seconds: float, key: Callable[[], str | None]) -> None:
        began = self.clock()
        self.beat, self.beat_at, self.asked = None, began, -math.inf
        pressed: list[str] = []

        def key_pressed() -> bool:
            self._expect_phone()
            line = key()
            if line is not None:
                pressed.append(line)
            return bool(pressed)

        while (left := seconds - (self.clock() - began)) > 0:
            if self.on:
                control_tones(self.controllers, self.phone.tone_bank, self._apply, duration_sec=left,
                              margin_sec=MARGIN_SEC, stop=key_pressed, on_step=self._corrected,
                              clock=self.clock, sleep=self.sleep)
            else:
                while self.clock() - began < seconds and not key_pressed():
                    self.sleep(0.2)
                    self._heard_while_off()
            if pressed:
                if pressed.pop() == "q":
                    break
                self._switch()
        self.silence()

    def wait_for_phone(self, key: Callable[[], str | None]) -> bool:
        """True once the phone sends again, False if q comes first."""
        stale = self._heartbeat()
        while True:
            self.sleep(1.0)
            if key() == "q":
                return False
            now = self._heartbeat()
            if now is not False and (now is None or now != stale):
                return True

    def _heartbeat(self):
        """When the phone last said it was there. False if it says it is not, None for a phone that never says."""
        ask = getattr(self.phone, "mic_meter", None)
        if ask is None:
            return None
        try:
            meter = ask()
        except (OSError, ValueError):
            return False
        if not meter.get("updated_at_ms"):
            return None  # no heartbeat ever came: nothing to judge by
        return False if meter.get("is_streaming") is False else meter["updated_at_ms"]

    def _expect_phone(self) -> None:
        """Raise if the phone has not been heard from for a while: the anti-tone must not play on unheard."""
        now = self.clock()
        if now - self.asked < 1.0:
            return
        self.asked, beat = now, self._heartbeat()
        if beat is not False and (beat is None or beat != self.beat):
            self.beat, self.beat_at = beat, now
        elif now - self.beat_at > QUIET_PHONE_SEC:
            raise PhoneGone(f"nothing from it for {QUIET_PHONE_SEC:.0f} s")

    def silence(self) -> None:
        for i, frequency in enumerate(self.frequencies):
            self.anti.set(i, frequency, 0.0)

    def _apply(self, index: int, command) -> None:
        frequency = self.frequencies[index] + command.frequency_offset_hz
        amplitude = 0.0 if index in self.left_alone else command.amplitude
        self.anti.set(index, frequency, amplitude, command.phase_rad)

    def _switch(self) -> None:
        self.on = not self.on
        self.told = -math.inf
        if self.on:
            for i, controller in enumerate(self.controllers):
                controller.step = 0j  # what changed while off says nothing about the speakers
                self._apply(i, controller.command())
            for i in list(self.left_alone):  # the phone may have moved: try them afresh
                self.times_left[i] = 0
                self._start_over(i, "switched on")
            self.tell("cancelling ON")
        else:
            self.silence()
            self.tell("cancelling OFF")

    def _corrected(self, tones: list[dict]) -> None:
        """After each correction: start over on what no longer works, and say how it goes."""
        for i, tone in enumerate(tones):
            # Every tone is reported whenever one of them is corrected: only its own new readings count.
            new, self.heard[i].seen = tone != self.heard[i].seen, dict(tone)
            if new and i not in self.left_alone:
                self._judge(i, tone)
            if i in self.left_alone:
                tone.update(reason="left alone", reduction_db=None, amplitude=0.0)
        self.heard_on = [tone["tone_dbfs"] for tone in tones]
        self._note(tones, [_said(f, tone, self.limit) for f, tone in zip(self.frequencies, tones, strict=True)])

    def _judge(self, i: int, tone: dict) -> None:
        if i:
            if self.heard[i].extra_fails(tone["reduction_db"], tone["reason"]):
                self.left_alone.add(i)
                self.times_left[i] += 1
                self._apply(i, self.controllers[i].command())
                self.tell(f"{self.frequencies[i]:.0f} Hz does not get quieter, so it is left alone")
        elif why := self.heard[i].main_fails(tone["reduction_db"]):
            self.tell(f"{self.frequencies[i]:.0f} Hz {why}, so it is learned again")
            for every in range(len(self.controllers)):
                if self.times_left[every] < EXTRA_TRIES:
                    self._start_over(every, why)

    def _start_over(self, i: int, why: str) -> None:
        self.heard[i].fresh()
        self.left_alone.discard(i)
        self.controllers[i].reset(why)
        self._apply(i, self.controllers[i].command())

    def _heard_while_off(self) -> None:
        found = bank_measurements(self.phone.tone_bank(), len(self.frequencies))
        if found is None:
            return
        tones = [{"tone_dbfs": 20.0 * math.log10(max(abs(r.phasor), 1e-9))} for r in found[0]]
        said = [f"{f:.0f} Hz off: {tone['tone_dbfs']:.0f} dB" + (f" ({tone['tone_dbfs'] - on:+.0f} dB against on)"
                if on is not None else "") for f, tone, on in
                zip(self.frequencies, tones, self.heard_on or [None] * len(tones), strict=True)]
        self._note(tones, said)

    def _note(self, tones: list[dict], said: list[str]) -> None:
        self.levels = {f"phone, {f:.0f} Hz": t["tone_dbfs"] for f, t in zip(self.frequencies, tones, strict=True)}
        now = self.clock()
        if now - self.told >= TELL_EVERY_SEC:
            self.told = now
            self.history.append({"t": now, "on": self.on, "tones": [dict(tone) for tone in tones]})
            self.tell("; ".join(said))


def _said(frequency: float, tone: dict, limit: float) -> str:
    if tone["reason"] == "left alone":
        return f"{frequency:.0f} Hz: left alone"
    if tone["reduction_db"] is None:
        return f"{frequency:.0f} Hz: learning ({tone['reason']})"
    held = ", speakers at their limit" if tone["amplitude"] >= AT_LIMIT * limit else ""
    return f"{frequency:.0f} Hz: {tone['reduction_db']:.0f} dB quieter than when last learned{held}"


def live(session: Live, seconds: float, key: Callable[[], str | None]) -> None:
    """Listen, cancel until `seconds` are up or q, and always fall silent."""
    began = session.clock()
    try:
        while True:
            try:
                session.listen()
                session.run(seconds - (session.clock() - began), key)
                return
            except (PhoneGone, OSError) as problem:
                session.silence()
                session.tell(f"the phone stopped sending ({problem}), so the anti-tone is off. Keep web_phone.py "
                             "running, open its page on the phone and tap Start. It goes on by itself; q stops.")
                if not session.wait_for_phone(key):
                    return
                session.tell("the phone is back")
    finally:
        session.silence()
