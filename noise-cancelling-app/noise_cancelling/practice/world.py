"""The air, the speakers, the microphones and the Mac's audio stream, stepped in virtual time.

`World.advance` is where all time passes: it runs the session's audio callback block by block, so
that a sleep in the code under test plays and records sound, and then lets the phone app have a turn.
"""

from __future__ import annotations

import cmath
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy.io import wavfile

from noise_cancelling.practice import measured
from noise_cancelling.room.head import SPEED_OF_SOUND
from noise_cancelling.simulate_ears import Scene

RATE = 48_000
BLOCK = 480
RING = 1 << 20  # samples kept of what was played and heard, about 22 s
MIC_HISS = 2e-5
UNSTEADY = 0.03  # how much the noise at an ear differs from second to second, beyond the MacBook's share
ENVELOPE_SEC = 0.25
NOISE_FROM = np.array((0.8, 0.5, 1.1))  # where a moving head takes the noise to come from
EPOCH = 1_798_000_000.0
# A spot 10 cm out from the left ear, against what that ear hears: the noise, and the left and right speaker.
BESIDE_NOISE = cmath.rect(1.02, math.radians(6))
BESIDE_PATHS = (cmath.rect(1.15, math.radians(10)), cmath.rect(0.9, math.radians(-8)))


class Noise:
    """One steady tone whose level and pitch wander, taken from a recording when there is one."""

    def __init__(self, hz: float, level: float, rng: np.random.Generator, recording: Path | None = None,
                 wander_hz: float = 0.01) -> None:
        self.hz = hz
        if recording and recording.exists():
            values = _envelope(recording, hz)
            values *= level / np.mean(np.abs(values))
        else:
            steps = np.arange(240)
            offset = wander_hz * np.sin(2 * math.pi * (steps / 160.0 + rng.random()))
            phase = np.cumsum(offset) * ENVELOPE_SEC * 2 * math.pi
            values = level * (1.0 + 0.05 * np.sin(2 * math.pi * steps / 37.0)) * np.exp(1j * phase)
        # Forwards then backwards, adding up the turns, so that the loop has no jump.
        turns = np.angle(values[1:] * np.conj(values[:-1]))
        turns = np.concatenate([turns, turns[::-1]] * 4)
        sizes = np.concatenate([np.abs(values)[1:], np.abs(values)[1:][::-1]] * 4)
        self.phase = np.concatenate([[0.0], np.cumsum(turns)])
        self.size = np.concatenate([[sizes[0]], sizes])
        self.times = np.arange(self.size.size) * ENVELOPE_SEC

    def analytic(self, t: np.ndarray) -> np.ndarray:
        """The tone as a turning arrow: its real part is what a microphone hears."""
        size = np.interp(t, self.times, self.size)
        return size * np.exp(1j * (2 * math.pi * self.hz * t + np.interp(t, self.times, self.phase)))


def _envelope(path: Path, hz: float) -> np.ndarray:
    rate, sound = wavfile.read(path)
    sound = sound.astype(float) / (32768 if sound.dtype.kind == "i" else 1)
    step, width = int(ENVELOPE_SEC * rate), rate
    values = []
    for start in range(0, sound.size - width, step):
        n = np.arange(start, start + width)
        window = np.hanning(width)
        values.append(2 * np.sum(sound[n] * window * np.exp(-2j * math.pi * hz * n / rate)) / window.sum())
    return np.array(values)


def _polar(pair: tuple[float, float]) -> complex:
    return cmath.rect(pair[0], math.radians(pair[1]))


class World:
    def __init__(self, noises: list[Noise], *, seed: int = 1, ears: str = "tonight") -> None:
        self.noises = noises
        self.rng = np.random.default_rng(seed)
        self.ears = ears  # "tonight": as measured; "quarter": a set share of the MacBook microphone's
        self.samples = 0
        self.volume = 40
        self.delay_sec = measured.LOOP_DELAY_SEC
        self.phone_at = "desk"
        self.head = np.zeros(3)  # how far it is from the seat: right, towards the screen, up
        self.face_hidden = False  # from the camera
        self.gain = {"left": 1.0 + 0j, "right": 1.0 + 0j}  # changes to what an ear hears of the speakers
        self.noise_gain = {"left": 1.0 + 0j, "right": 1.0 + 0j}  # and of the noise
        self.left_override: tuple | None = None  # speaker paths the left ear has now instead
        self.unsteady = UNSTEADY
        self.played = np.zeros((RING, 2))
        self.phone = np.zeros(RING)  # what the phone's microphone heard, wherever it was
        self.callback = None
        self.stall_due = False
        self.stamps_off = 0.0
        self.listeners: list = []  # run after each block, such as the phone app
        self.energy = None  # per ear: [noise alone, with the speakers], while cancelling is measured
        self.scoring = False
        self._drawn = {side: (0.0 + 0j, -1) for side in measured.EAR_NOISE}

    @property
    def now(self) -> float:
        return self.samples / RATE

    def advance(self, seconds: float) -> None:
        end = self.samples + max(1, round(seconds * RATE))
        while self.samples < end:
            self._block()
            for listen in self.listeners:
                listen()

    def played_within(self, seconds: float) -> bool:
        """Whether the speakers made any sound in the last `seconds`."""
        count = min(round(seconds * RATE), self.samples)
        return bool(np.any(self.played[(self.samples - count + np.arange(count)) % RING]))

    def score(self, on: bool) -> None:
        self.scoring = on
        if on and self.energy is None:
            self.energy = {side: np.zeros(2) for side in measured.EAR_NOISE}

    def reductions(self) -> dict[str, float]:
        if not self.energy:
            return {}
        return {side: 10 * math.log10(alone / max(total, 1e-20))
                for side, (alone, total) in self.energy.items() if alone > 0}

    def paths(self, place: str) -> np.ndarray:
        """What `place` hears of the left and right speaker at the current volume, as command paths."""
        volume = float(np.clip(self.volume, 1, 100))
        if place == "mac":
            return _at_volume(measured.MAC_PATHS, volume)
        if place == "beside":
            return self.paths("left") * BESIDE_PATHS
        side = "left" if place == "desk" else place
        if self.ears == "quarter":
            turned = [_polar((measured.EAR_SHARE, angle)) for angle in measured.EAR_ANGLE[side]]
            paths = _at_volume(measured.MAC_PATHS, volume) * turned
        else:
            paths = _at_volume(measured.EARS_TONIGHT[side], volume)
        if side == "left" and self.left_override is not None:
            paths = np.array([_polar(p) for p in self.left_override])
        return paths * self.gain[side] * [self._moved(side, speaker) for speaker in Scene().speakers]

    def _moved(self, side: str, source) -> complex:
        """How a head away from the seat changes what an ear hears from `source`: only the distance, so the angle."""
        ear = Scene().head.ears()[0 if side == "left" else 1]
        further = np.linalg.norm(source - (ear + self.head)) - np.linalg.norm(source - ear)
        return cmath.exp(-2j * math.pi * measured.HUM_HZ * float(further) / SPEED_OF_SOUND)

    def noise_at(self, place: str, t: np.ndarray) -> np.ndarray:
        heard = sum(noise.analytic(t) for noise in self.noises)
        if place == "mac":
            return np.real(heard)
        if place == "beside":
            return np.real(heard * _polar(measured.EAR_NOISE["left"]) * BESIDE_NOISE)
        side = "left" if place == "desk" else place
        drawn, second = self._drawn[side]
        if int(t[0]) != second:
            drawn = complex(*self.rng.standard_normal(2)) * self.unsteady
            self._drawn[side] = drawn, int(t[0])
        return np.real(heard * _polar(measured.EAR_NOISE[side]) * self.noise_gain[side]
                       * self._moved(side, NOISE_FROM) * (1 + drawn))

    def speakers_at(self, place: str, start: int, count: int) -> np.ndarray:
        """Our speakers as `place` hears them: each delayed so that its angle at the hum's pitch is as measured."""
        n = np.arange(start, start + count)
        sound = np.zeros(count)
        period = 1.0 / measured.HUM_HZ
        for speaker, path in enumerate(self.paths(place)):
            transfer = 1j * path  # a command c plays as -jc, so the sound itself is turned a quarter
            extra = (-cmath.phase(transfer) / (2 * math.pi * measured.HUM_HZ) - measured.LOOP_DELAY_SEC) % period
            then = n - round((self.delay_sec + extra) * RATE)
            sound[then >= 0] += abs(path) * self.played[then[then >= 0] % RING, speaker]
        return sound

    def _block(self) -> None:
        start = self.samples
        n = np.arange(start, start + BLOCK)
        t = n / RATE
        indata = self.noise_at("mac", t) + self.speakers_at("mac", start, BLOCK)
        indata = (indata + MIC_HISS * self.rng.standard_normal(BLOCK)).astype(np.float32)[:, None]
        here = self.noise_at(self.phone_at, t) + self.speakers_at(self.phone_at, start, BLOCK)
        self.phone[n % RING] = here + MIC_HISS * self.rng.standard_normal(BLOCK)
        if self.scoring and np.any(self.played[(n - BLOCK) % RING]):
            for side, sums in self.energy.items():
                alone = self.noise_at(side, t)
                sums += (np.sum(alone**2), np.sum((alone + self.speakers_at(side, start, BLOCK)) ** 2))
        outdata = np.zeros((BLOCK, 2), dtype=np.float32)
        status = None
        if self.stall_due:  # the sound system drops audio: the delay changes for good and the stamps jump
            self.stall_due = False
            self.delay_sec += 2000 / RATE
            status = SimpleNamespace(input_overflow=True)
            self.stamps_off += 0.07
        stamp = start / RATE + 1.0 + self.stamps_off
        if self.callback:
            stamps = SimpleNamespace(inputBufferAdcTime=stamp, outputBufferDacTime=stamp + measured.LOOP_DELAY_SEC)
            self.callback(indata, outdata, BLOCK, stamps, status)
        self.played[n % RING] = outdata
        self.samples = start + BLOCK


def _at_volume(table: dict, volume: float) -> np.ndarray:
    """Between measured volumes in decibels and along the nearer angle; beyond them as the outer pair."""
    known = sorted(table)
    high = next((i for i, v in enumerate(known) if v >= volume), len(known) - 1)
    high = max(high, 1)
    a, b = known[high - 1], known[high]
    share = (volume - a) / (b - a)
    found = []
    for low, top in zip(table[a], table[b], strict=True):
        size = math.exp((1 - share) * math.log(low[0]) + share * math.log(top[0]))
        nearer = low if share < 0.5 else top
        found.append(_polar((size, nearer[1])))
    return np.array(found)
