"""A made-up desk at the level of samples, with a third speaker on a clock of its own. Start at `DeskRig`.

The Mac's side is the real `Rig` and tone players; only the air, the phone and time are made up. The other
speaker plays `ExtraPlayer`'s own samples, `LATENCY_SEC` late, at a rate `ppm` off the Mac's, and can be made
to skip or be moved.
"""

from __future__ import annotations

import numpy as np

from noise_cancelling.ear_rig import Rig
from noise_cancelling.extra_speaker import ExtraPlayer
from noise_cancelling.listen.readings import demodulate
from noise_cancelling.play.mac_audio import SAMPLE_RATE
from noise_cancelling.play.players import ToneSet

R = SAMPLE_RATE
LATENCY_SEC = 0.18  # a Bluetooth speaker
STARTED_SEC = -2.7  # its stream started this long before the Mac's clock read zero
TONES = {150.0: 1.2e-3, 300.0: 6e-4}
PLACES = ("mac", "left", "right")
NOISE_DELAY = {"mac": 0.0030, "left": 0.0041, "right": 0.0047}
# gain and delay in seconds from each speaker (Mac left, Mac right, extra) to each place
PATHS = {"mac": ((0.20, 0.0009), (0.16, 0.0011), (0.03, 0.0029)),
         "left": ((0.10, 0.0017), (0.06, 0.0024), (0.03, 0.0031)),
         "right": ((0.06, 0.0025), (0.10, 0.0018), (0.20, 0.0009))}


class Mac:
    """The parts of `MacAudio` that a rig uses."""

    def __init__(self) -> None:
        self.player = ToneSet(R, len(TONES))
        self.heard = {place: np.zeros(0) for place in PLACES}
        self.slips = 0

    @property
    def heard_samples(self) -> int:
        return self.heard["mac"].size

    def recent(self, seconds: float) -> tuple[np.ndarray, int]:
        first = max(self.heard_samples - int(seconds * R), 0)
        return self.heard["mac"][first:], first

    def tone(self, frequency_hz: float, seconds: float, place: str = "mac") -> tuple[complex, float]:
        first = self.heard_samples - int(seconds * R)
        return (demodulate(self.heard[place][first:], R, frequency_hz, first),
                (first + self.heard_samples) / 2.0 / R)


class DeskRig(Rig):
    def __init__(self, ppm: float = 20.0) -> None:
        super().__init__(Mac(), phone=None)
        self.extra = ExtraPlayer()
        self.ppm = ppm
        self.skipped = 0.0  # seconds the other speaker has jumped
        self.gain = 1.0  # of the other speaker, as if moved
        self.side = "left"  # where the phone is held
        self.noise_only = {place: np.zeros(0) for place in PLACES}
        self._pending = np.zeros(int(LATENCY_SEC * R))  # rendered, not yet in the air
        self._tail = np.zeros((3, 1000))  # each speaker's latest samples, for the delays
        self._rng = np.random.default_rng(1)

    def sleep(self, seconds: float) -> None:
        size = int(round(seconds * R))
        start = self.mac.heard_samples
        mac = self.mac.player.render(size).T
        # What the other device renders now is heard LATENCY_SEC on.
        later = (start + np.arange(size)) / R
        n = ((later - STARTED_SEC) * (1.0 + self.ppm * 1e-6) + self.skipped) * R
        self.extra.sample_index = int(n[-1]) + 1
        self._pending = np.concatenate([self._pending, self.extra.wave(n)])
        third, self._pending = self._pending[:size], self._pending[size:]
        speakers = np.concatenate([self._tail, np.vstack([mac, third])], axis=1)
        self._tail = speakers[:, -1000:]
        times = (start + np.arange(size)) / R
        for place in PLACES:
            noise = sum(level * np.sin(2 * np.pi * hz * (times - NOISE_DELAY[place])) for hz, level in TONES.items())
            noise = noise + 2e-6 * self._rng.standard_normal(size)
            sound = noise.copy()
            for i, (gain, delay) in enumerate(PATHS[place]):
                shift = int(round(delay * R))
                sound += gain * (self.gain if i == 2 else 1.0) * speakers[i, 1000 - shift: 1000 - shift + size]
            self.mac.heard[place] = np.concatenate([self.mac.heard[place], sound])
            self.noise_only[place] = np.concatenate([self.noise_only[place], noise])

    def quieter_db(self, place: str, seconds: float = 5.0) -> float:
        """Of the noise's tones at an ear over the latest `seconds`: the pilots are not counted."""
        first = self.mac.heard_samples - int(seconds * R)
        power = [sum(abs(demodulate(one[place][first:], R, hz, first)) ** 2 for hz in TONES)
                 for one in (self.noise_only, self.mac.heard)]
        return float(10 * np.log10(power[0] / power[1]))

    def find_tones(self, listen_sec: float, max_tones: int) -> list[float]:
        self.sleep(listen_sec)
        self.frequencies = list(TONES)[:max_tones]
        return self.frequencies

    def watch(self) -> None:
        pass

    def spoiled(self) -> str:
        return ""

    def phone_tones(self) -> tuple[np.ndarray, float, float]:
        self.sleep(0.8 + 0.4)
        readings = [self.mac.tone(hz, 0.4, self.side) for hz in self.frequencies]
        return np.array([phasor for phasor, _ in readings]), readings[-1][1], 0.4

    def phone_latest(self) -> None:
        return None
