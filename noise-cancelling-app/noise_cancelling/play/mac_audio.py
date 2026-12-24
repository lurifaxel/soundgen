"""The MacBook's speakers and microphone as one audio stream, so they share a clock."""

from __future__ import annotations

import collections
import threading
import time
from typing import Any

import numpy as np
import sounddevice as sd

from noise_cancelling.listen.levels import level_dbfs
from noise_cancelling.listen.readings import demodulate
from noise_cancelling.play.players import ToneSet

SAMPLE_RATE = 48_000
KEPT_SEC = 10


class MacAudio:
    """Plays a `ToneSet` and keeps the last seconds of what the microphone heard."""

    def __init__(self, player: ToneSet) -> None:
        self.player = player
        self.blocks: collections.deque = collections.deque()  # (first sample, samples)
        self.heard_samples = 0
        self.level_dbfs = (-120.0, -120.0, -120.0)  # microphone, left and right speaker, latest block
        self._lock = threading.Lock()

    def __call__(self, indata: np.ndarray, outdata: np.ndarray, frames: int, _time: Any, status: Any) -> None:
        self.player(outdata, frames, _time, status)
        self.level_dbfs = tuple(level_dbfs(signal) for signal in (indata[:, 0], outdata[:, 0], outdata[:, 1]))
        with self._lock:
            self.blocks.append((self.heard_samples, indata[:, 0].astype(float)))
            self.heard_samples += frames
            while self.blocks[0][0] < self.heard_samples - KEPT_SEC * SAMPLE_RATE:
                self.blocks.popleft()

    def open(self, input_device: int, output_device: int) -> sd.Stream:
        return sd.Stream(device=(input_device, output_device), channels=(1, 2), samplerate=SAMPLE_RATE,
                         dtype="float32", callback=self)

    def recent(self, seconds: float) -> tuple[np.ndarray, int]:
        """The latest samples, and the number of the first one on the stream's clock."""
        wanted = int(seconds * SAMPLE_RATE)
        deadline = time.monotonic() + seconds + 5.0
        while self.heard_samples < wanted:
            if time.monotonic() > deadline:
                raise RuntimeError("the MacBook microphone delivers no audio")
            time.sleep(0.05)
        with self._lock:
            samples = np.concatenate([block for _, block in self.blocks])[-wanted:]
            return samples, self.heard_samples - samples.size

    def tone(self, frequency_hz: float, seconds: float) -> tuple[complex, float]:
        """One tone's phasor over the latest `seconds`, and the middle of that window."""
        samples, start = self.recent(seconds)
        return demodulate(samples, SAMPLE_RATE, frequency_hz, start), (start + samples.size / 2) / SAMPLE_RATE
