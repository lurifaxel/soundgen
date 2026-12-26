"""Cancel where the phone is, within seconds, and keep correcting while you move. Start at `live`.

No calibration and no holds. The phone stays by your ear and is listened to all the time. The tone is found,
a short test tone shows how the Mac's speakers sound at the phone, and from then on every reading corrects
the anti-tone. Move the phone far enough and what was learned stops fitting: the anti-tone goes silent and
it is learned again. Enter switches cancelling off and on, q and Enter stops.

The quiet spot is at the phone. The ears gain as far as they are near it, which is farther for a low tone.
"""

from __future__ import annotations

import math
import time
from collections import deque
from collections.abc import Callable

from noise_cancelling.listen.readings import bank_measurements
from noise_cancelling.listen.tones import find_tones
from noise_cancelling.solve.controller import PhasorConfig, PhasorController
from noise_cancelling.track.follow import control_tones

TOO_LOUD_DB = -6.0  # twice as loud as before cancelling
TOO_LOUD_STEPS = 2
# A moved phone can leave the anti-tone circling a little below the noise, which never looks broken enough for
# the controller to start over by itself.
# A reading is poor under NEVER_DB, or under POOR_DB when it is also LOST_DB short of the tone's best.
NEVER_DB, POOR_DB, LOST_DB = 3.0, 10.0, 8.0
POOR_OF, POOR_AMONG = 5, 8  # this many of the latest readings being poor starts it over
TELL_EVERY_SEC = 1.0
AT_LIMIT = 0.98  # of the loudest command
LISTEN_SEC = 1.5
MARGIN_SEC = 0.7  # reading age and output delay, with room for Wi-Fi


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
        self.too_loud: list[int] = []
        self.poor: list[deque[bool]] = []
        self.best: list[float] = []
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
        self.too_loud = [0] * len(self.frequencies)
        self.poor = [deque(maxlen=POOR_AMONG) for _ in self.frequencies]
        self.best = [0.0] * len(self.frequencies)
        self.phone.listen_for(self.frequencies)
        self.tell("cancelling " + ", ".join(f"{f:.1f} Hz" for f in self.frequencies)
                  + ". Enter switches it off and on, q and Enter stops.")

    def run(self, seconds: float, key: Callable[[], str | None]) -> None:
        began = self.clock()
        pressed: list[str] = []

        def key_pressed() -> bool:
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

    def silence(self) -> None:
        for i, frequency in enumerate(self.frequencies):
            self.anti.set(i, frequency, 0.0)

    def _apply(self, index: int, command) -> None:
        frequency = self.frequencies[index] + command.frequency_offset_hz
        self.anti.set(index, frequency, command.amplitude, command.phase_rad)

    def _switch(self) -> None:
        self.on = not self.on
        self.told = -math.inf
        if self.on:
            for i, controller in enumerate(self.controllers):
                controller.step = 0j  # what changed while off says nothing about the speakers
                self._apply(i, controller.command())
            self.tell("cancelling ON")
        else:
            self.silence()
            self.tell("cancelling OFF")

    def _corrected(self, tones: list[dict]) -> None:
        """After each correction: start over on what no longer works, and say how it goes."""
        for i, tone in enumerate(tones):
            why = self._no_longer_works(i, tone["reduction_db"])
            if why:
                self.too_loud[i], self.best[i] = 0, 0.0
                self.poor[i].clear()
                self.controllers[i].reset(why)
                self._apply(i, self.controllers[i].command())
                self.tell(f"{self.frequencies[i]:.0f} Hz {why}, so it is learned again")
        self.heard_on = [tone["tone_dbfs"] for tone in tones]
        self._note(tones, [_said(f, tone, self.limit) for f, tone in zip(self.frequencies, tones, strict=True)])

    def _no_longer_works(self, i: int, gained: float | None) -> str:
        if gained is None:  # still being learned
            return ""
        self.best[i] = max(self.best[i], gained)
        self.too_loud[i] = self.too_loud[i] + 1 if gained < TOO_LOUD_DB else 0
        self.poor[i].append(gained < max(NEVER_DB, min(POOR_DB, self.best[i] - LOST_DB)))
        if self.too_loud[i] >= TOO_LOUD_STEPS:
            return "got louder"
        return "lost its quiet" if sum(self.poor[i]) >= POOR_OF else ""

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
    if tone["reduction_db"] is None:
        return f"{frequency:.0f} Hz: learning ({tone['reason']})"
    held = ", speakers at their limit" if tone["amplitude"] >= AT_LIMIT * limit else ""
    return f"{frequency:.0f} Hz: {tone['reduction_db']:.0f} dB quieter than when last learned{held}"


def live(session: Live, seconds: float, key: Callable[[], str | None]) -> None:
    """Listen, cancel until `seconds` are up or q, and always fall silent."""
    try:
        session.listen()
        session.run(seconds, key)
    finally:
        session.silence()
