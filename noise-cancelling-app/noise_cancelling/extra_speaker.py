"""A third speaker for ear mode, on a clock of its own, such as a Bluetooth speaker. Start at `ExtraRig`.

    python3 scripts/live_cancel.py --ears --extra-speaker "JBL Flip"

`ExtraRig` wraps the rig that `live_ears.py` uses: commands then have a third column, played by the other device.
Besides its anti-tones that device plays two quiet pilot tones near 18.5 kHz. The MacBook microphone reads from
them how far the device's clock has moved (`PilotClock`), and the device's tones are turned back by as much, so
that the calibration and the following see a speaker that shares the Mac's clock.

It is dropped for the rest of the run, and the Mac's two speakers go on alone, if its pilot is lost, its sound
keeps jumping, or the MacBook no longer hears it as measured (`ExtraRig.prove`).
"""

from __future__ import annotations

import math
import threading
from collections import deque

import numpy as np

from noise_cancelling.listen.readings import demodulate
from noise_cancelling.play.mac_audio import SAMPLE_RATE

PILOT_HZ, SECOND_PILOT_HZ = 18_500.0, 18_700.0  # the second tells whole periods of the first apart
NOBODY_HZ = 18_100.0  # nothing plays here: what the room has up there
PILOT_LEVEL = 0.02  # of full scale, each pilot
WINDOW_SEC = 0.05
HEARD = 5.0  # times the room's sound up there
LOST_SEC = 2.0
FIT_SEC = 5.0  # the clock's rate is taken from the latest this much
FIT_LEAST_SEC = 1.0
MOST_RATE = 500e-6  # no sound device is this far off
JUMP_SEC = 100e-6  # the two pilots disagreeing by this much: the sound skipped
COARSE_WINDOWS = 20
MOST_JUMPS, JUMPS_WITHIN_SEC = 3, 60.0
LOCK_SEC = 5.0
LATE_SEC = 0.3  # a Bluetooth speaker plays this much after the Mac's own, at most
CHANGED = 0.3  # of the command: a change this large is waited for
PROOF_SETTLE_SEC, PROOF_SEC = 0.3, 0.3
PROOF_OFF = 0.35  # heard against measured; 0.35 is about 20 degrees
PROOF_STRIKES = 2
PROOF_SHARE = 0.05  # of what is heard: the extra speaker must add this much for the test to say anything

NOT_HEARD = "its pilot tone is not heard"
JUMPING = "its sound keeps jumping"
NOT_AS_MEASURED = "the MacBook no longer hears it as when it was measured"


class ExtraPlayer:
    """The other device's stream callback: the anti-tones, turned to follow its clock, and the pilots."""

    def __init__(self, sample_rate: int = SAMPLE_RATE) -> None:
        self.sample_rate = sample_rate
        self.sample_index = 0
        self.tones: list[tuple[float, complex]] = []  # frequency, command
        self.clock = (0.0, 0.0, 0.0)  # how far ahead the device is, how fast that grows, since which of its seconds
        self.origin = 0.0  # lines the device's seconds up with the Mac player's
        self._lock = threading.Lock()

    def __call__(self, outdata: np.ndarray, frames: int, _time: object, status: object) -> None:
        with self._lock:
            n = self.sample_index + np.arange(frames)
            self.sample_index += frames
            outdata[:] = self.wave(n)[:, None]

    def wave(self, n: np.ndarray) -> np.ndarray:
        """The signal at these samples of the device. The pilots are never turned: they show the clock."""
        seconds = n / self.sample_rate
        ahead, rate, since = self.clock
        mac = seconds + self.origin - (ahead + rate * (seconds - since))
        signal = sum(PILOT_LEVEL * np.sin(2.0 * math.pi * hz * seconds) for hz in (PILOT_HZ, SECOND_PILOT_HZ))
        for hz, command in self.tones:
            signal = signal + np.imag(command * np.exp(2j * math.pi * hz * mac))
        return np.clip(signal, -1.0, 1.0)

    def set(self, tones: list[tuple[float, complex]]) -> None:
        with self._lock:
            self.tones = tones

    def steer(self, ahead: float, rate: float) -> None:
        with self._lock:
            self.clock = (ahead, rate, self.sample_index / self.sample_rate)


class PilotClock:
    """How far the device's clock has moved against the MacBook microphone's, from its two pilots."""

    def __init__(self) -> None:
        self.ahead: float | None = None  # seconds, from an arbitrary start
        self.start = 0.0  # `ahead` when first heard
        self.rate = 0.0
        self.done = 0  # samples read so far
        self.lost = ""
        self.jumps: list[float] = []  # when each was
        self._offset = 0.0  # between what the pilots' difference says and what the first pilot says
        self._at = 0.0
        self._heard_at = 0.0
        self._history: deque[tuple[float, float]] = deque()
        self._coarse: deque[float] = deque(maxlen=COARSE_WINDOWS)

    @property
    def moved(self) -> float:
        return 0.0 if self.ahead is None else self.ahead - self.start

    def read(self, samples: np.ndarray, first: int) -> None:
        """`samples` from the microphone, the first of which is number `first` of its stream."""
        size = int(WINDOW_SEC * SAMPLE_RATE)
        at = max(self.done, first)
        while at + size <= first + samples.size:
            window = samples[at - first: at - first + size]
            self._window((at + size / 2) / SAMPLE_RATE, window, at)
            at += size
        self.done = at

    def _window(self, time_sec: float, window: np.ndarray, at: int) -> None:
        one, two, nobody = (demodulate(window, SAMPLE_RATE, hz, at) for hz in (PILOT_HZ, SECOND_PILOT_HZ, NOBODY_HZ))
        if min(abs(one), abs(two)) < HEARD * max(abs(nobody), 1e-9):
            if time_sec - self._heard_at > LOST_SEC:
                self.lost = self.lost or NOT_HEARD
            return
        self._heard_at = time_sec
        fine = np.angle(one) / (2.0 * math.pi * PILOT_HZ)
        coarse = np.angle(two / one) / (2.0 * math.pi * (SECOND_PILOT_HZ - PILOT_HZ))
        if self.ahead is None:
            self.ahead = self.start = float(fine)
            self._offset = float(coarse - fine)
        else:
            expected = self.ahead + self.rate * (time_sec - self._at)
            self.ahead = float(expected + _wrap(fine - expected, 1.0 / PILOT_HZ))
        self._at = time_sec
        self._note_coarse(time_sec, float(coarse - self._offset))
        self._note_rate(time_sec)

    def _note_coarse(self, time_sec: float, coarse: float) -> None:
        """The first pilot alone cannot see a skip of a whole period or more. The two together can."""
        self._coarse.append(_wrap(coarse - self.ahead, 1.0 / (SECOND_PILOT_HZ - PILOT_HZ)))
        apart = float(np.median(self._coarse))
        if len(self._coarse) < COARSE_WINDOWS // 2 or abs(apart) < JUMP_SEC:
            return
        self.ahead += round(apart * PILOT_HZ) / PILOT_HZ
        self._coarse.clear()
        self._history.clear()
        self.jumps = [t for t in self.jumps if time_sec - t < JUMPS_WITHIN_SEC] + [time_sec]
        if len(self.jumps) > MOST_JUMPS:
            self.lost = self.lost or JUMPING

    def _note_rate(self, time_sec: float) -> None:
        self._history.append((time_sec, self.ahead))
        while self._history[0][0] < time_sec - FIT_SEC:
            self._history.popleft()
        if time_sec - self._history[0][0] >= FIT_LEAST_SEC:
            times, ahead = np.array(self._history).T
            self.rate = float(np.clip(np.polyfit(times - time_sec, ahead, 1)[0], -MOST_RATE, MOST_RATE))


def _wrap(value: float, period: float) -> float:
    return float((value + period / 2.0) % period - period / 2.0)


class ExtraRig:
    """The rig with a third speaker. `player` is the callback of that speaker's stream."""

    def __init__(self, rig, player: ExtraPlayer) -> None:
        self.rig = rig
        self.player = player
        self.pilot = PilotClock()
        self.speakers = 2  # 3 once `lock` has heard the pilot
        self.dropped = ""  # why it is not used any more
        self._late = 0.0  # still to wait for the last change to sound
        self._sent: np.ndarray | None = None
        self._strikes = 0

    def __getattr__(self, name: str):
        return getattr(self.rig, name)

    def lock(self) -> bool:
        """Start a calibration: find the pilot and line the device up with the Mac. False if it cannot be used."""
        self.pilot, self.dropped, self._strikes, self.speakers = PilotClock(), "", 0, 3
        self.silence_extra()
        self.player.origin = self.rig.mac.player.clock_sec() - self.player.sample_index / self.player.sample_rate
        self.player.steer(0.0, 0.0)
        self.pilot.done = self.rig.mac.heard_samples  # nothing from before
        self.pilot._heard_at = self.pilot.done / SAMPLE_RATE
        self.sleep(LOCK_SEC)
        if self.pilot.ahead is None or self.pilot.lost:
            self.dropped, self.speakers = self.pilot.lost or NOT_HEARD, 2
        return not self.dropped

    def play(self, commands: np.ndarray, drifts: np.ndarray | None = None) -> None:
        commands = np.asarray(commands, dtype=complex)
        drifts = np.zeros(len(commands)) if drifts is None else np.asarray(drifts, dtype=float)
        self.rig.play(commands[:, :2], drifts)
        third = commands[:, 2] if commands.shape[1] > 2 and not self.dropped else np.zeros(len(commands))
        pitches = [tone + drift / (2.0 * math.pi) for tone, drift in zip(self.rig.frequencies, drifts, strict=True)]
        self.player.set(list(zip(pitches, third, strict=True)))
        before = self._sent
        if before is None or before.shape != third.shape:
            before = np.zeros_like(third)
        if np.any(np.abs(third - before) > CHANGED * np.maximum(np.abs(before), 1e-4)):
            self._late = LATE_SEC
        self._sent = np.array(third)

    def silence_extra(self) -> None:
        self.player.set([])
        self._sent = None

    def sleep(self, seconds: float) -> None:
        late, self._late = self._late, 0.0
        self.rig.sleep(seconds + late)
        self.follow_clock()

    def follow_clock(self) -> None:
        """Read the pilots heard since last time, and turn the device's tones by what its clock moved."""
        unread = (self.rig.mac.heard_samples - self.pilot.done) / SAMPLE_RATE
        if unread < WINDOW_SEC:
            return
        self.pilot.read(*self.rig.mac.recent(min(unread + WINDOW_SEC, 9.0)))
        if self.pilot.lost and not self.dropped and self.speakers == 3:
            self.drop(self.pilot.lost)
        if not self.dropped:
            self.player.steer(self.pilot.moved, self.pilot.rate)

    def drop(self, why: str) -> None:
        self.dropped = why
        self.silence_extra()

    def prove(self, held: np.ndarray, drifts: np.ndarray, paths: np.ndarray) -> float | None:
        """Switch the third speaker off for a moment: does the Mac lose what was measured of it?

        `held` and `drifts` are what plays now, `paths` its paths to the Mac, a number a tone. Returns how far
        off the worst telling tone is, as a share, or None if none tells.
        """
        added = held[:, 2] * paths
        if not np.any(added):
            return None
        with_it = self._turned_back(drifts)
        quiet = held.copy()
        quiet[:, 2] = 0.0
        self.play(quiet, drifts)
        without = self._turned_back(drifts)
        self.play(held, drifts)
        self.sleep(PROOF_SETTLE_SEC)
        tells = np.abs(added) > PROOF_SHARE * np.maximum(np.abs(with_it), np.abs(without))
        if not np.any(tells):
            return None
        worst = np.flatnonzero(tells)[int(np.argmax(np.abs(added[tells])))]  # the loudest says it best
        off = float(abs((with_it[worst] - without[worst]) / added[worst] - 1.0))
        self._strikes = self._strikes + 1 if off > PROOF_OFF else 0
        if self._strikes >= PROOF_STRIKES:
            self.drop(NOT_AS_MEASURED)
        return off

    def _turned_back(self, drifts: np.ndarray) -> np.ndarray:
        """What the Mac hears now at each tone, with the noise's turning taken out."""
        self.sleep(PROOF_SETTLE_SEC + PROOF_SEC)
        heard, at = self.rig.mac_tones(PROOF_SEC)
        return heard * np.exp(-1j * drifts * at)
