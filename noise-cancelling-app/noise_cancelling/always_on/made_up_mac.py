"""A made-up Mac for `live.Live`, in made-up time. See `MadeUpRig`.

The real `Rig`, `MacAudio` and player run; only waiting is replaced by rendering the sound. Each speaker reaches
the microphone later and quieter. A dead spot is a second way to the microphone that cancels the first at one
pitch. Other sound (music, talk) is whatever `other` gives.
"""

from __future__ import annotations

import cmath
from collections.abc import Callable
from types import SimpleNamespace

import numpy as np

from noise_cancelling.ear_rig import STALLED, Rig
from noise_cancelling.play.mac_audio import SAMPLE_RATE, MacAudio
from noise_cancelling.play.players import ToneSet

BLOCK = 1200
WAYS = ((0.8, 7200), (0.7, 7260))  # each speaker to the microphone: gain, samples late


class MadeUpRig(Rig):
    def __init__(self, hums: dict[float, float], *, slots: int, dead_hz: float | None = None, seed: int = 0,
                 seconds: int = 900) -> None:
        super().__init__(MacAudio(ToneSet(SAMPLE_RATE, slots)), None)
        self.hums, self.dead_hz = dict(hums), dead_hz
        self.other: Callable[[np.ndarray], np.ndarray] = lambda samples: np.zeros(samples.size)
        self.moved = (1.0, 0)  # louder and later than tested: the Mac has been moved
        self.rng = np.random.default_rng(seed)
        self.played = np.zeros((seconds * SAMPLE_RATE, 2))
        self.trouble = ""
        self.early = False  # as the real Mac with large blocks: one in every 12 stamped two blocks early
        self.stalled_sec = 0.0  # how much later than the samples say the stream is, after stalls
        self._seen_slips = 0

    def watch(self) -> None:
        self.trouble, self._seen_slips = "", self.mac.slips

    def spoiled(self) -> str:
        return self.trouble or (STALLED if self.mac.slips > self._seen_slips else "")

    def stall(self, sec: float) -> None:
        """The sound system falls behind, as the real Mac's does: the speakers are later, and both stamps say it."""
        self.stalled_sec += sec
        self.moved = (self.moved[0], self.moved[1] + round(sec * SAMPLE_RATE))

    def stamps(self, start: int) -> SimpleNamespace:
        early = 2 * BLOCK if self.early and start // BLOCK % 12 == 0 else 0
        at = 100.0 + (start - early) / SAMPLE_RATE + self.stalled_sec
        return SimpleNamespace(inputBufferAdcTime=at, outputBufferDacTime=at + 0.2)

    def ways(self) -> list[tuple[int, float, int]]:
        """(speaker, gain, samples late) of every way to the microphone."""
        found = [(i, gain, late) for i, (gain, late) in enumerate(WAYS)]
        if self.dead_hz:
            half = round(SAMPLE_RATE / (2 * self.dead_hz))
            found += [(i, 0.97 * gain, late + half) for i, (gain, late) in enumerate(WAYS)]
        gain, late = self.moved
        return [(speaker, gain * one, samples + late) for speaker, one, samples in found]

    def path(self, hz: float) -> complex:
        """Both speakers together to the microphone: what a perfect speaker test would find."""
        turn = -2j * cmath.pi * hz / SAMPLE_RATE
        return sum(gain * cmath.exp(turn * late) for _, gain, late in self.ways()) * -1j

    def sleep(self, seconds: float) -> None:
        for _ in range(round(seconds * SAMPLE_RATE / BLOCK)):
            self._step()

    def _step(self) -> None:
        start = self.mac.heard_samples
        samples = start + np.arange(BLOCK)
        sound = 1e-5 * self.rng.standard_normal(BLOCK) + self.other(samples)
        for hz, level in self.hums.items():
            sound += level * np.cos(2 * np.pi * hz * samples / SAMPLE_RATE)
        for speaker, gain, late in self.ways():
            then = samples - late
            sound[then >= 0] += gain * self.played[then[then >= 0], speaker]
        out = np.zeros((BLOCK, 2))
        self.mac(sound[:, None], out, BLOCK, self.stamps(start), None)
        self.played[start : start + BLOCK] = out
