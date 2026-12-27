"""The Mac's sound for `predict_ears.py`: one stream that plays a test sound or cancels, in small blocks.

The stream runs at the sound system's rate and everything else at `predict.RATE`; the two resampling filters are
part of every measured path. The stream stays open from the calibration on, so the round trip stays as measured.
"""

from __future__ import annotations

import numpy as np
import sounddevice as sd
from scipy import signal

from noise_cancelling.solve import predict

SOUND_RATE = 48_000
STEP = SOUND_RATE // predict.RATE
BLOCK = 240  # 5 ms. Smaller blocks have dropped out on the MacBook under Python
KEPT_SEC = 20
STALL_SEC = 0.01
START_SEC = 1.0  # a stream may stumble while it starts
LOWPASS = signal.firwin(121, 1800, fs=SOUND_RATE)


class PredictStream:
    """The callback. `play` records a test sound; `canceller.switch` turns the anti-noise on."""

    def __init__(self, canceller: predict.Canceller) -> None:
        self.canceller = canceller
        self.noise = np.zeros(KEPT_SEC * predict.RATE)  # what the microphone heard without us, latest last
        self.count = 0  # samples at `predict.RATE` since the start
        self.stalls = 0
        self.quiet_since = 0  # the count at which the latest test sound ended
        self._sound: np.ndarray | None = None
        self._at = 0
        self._recorded: list[np.ndarray] = []
        self._down = np.zeros(LOWPASS.size - 1)
        self._up = np.zeros((LOWPASS.size - 1, 2))
        self._due = 0.0

    def __call__(self, indata, outdata, frames: int, times, status) -> None:
        self._watch(frames, times, status)
        outdata[:] = self.process(indata[:, 0].astype(float))

    def process(self, mic: np.ndarray) -> np.ndarray:
        """A block of the microphone at `SOUND_RATE` in, the block for the two speakers out."""
        low, self._down = signal.lfilter(LOWPASS, 1.0, mic, zi=self._down)
        low = low[::STEP]
        if self._sound is not None:
            out = np.zeros((low.size, 2))
            piece = self._sound[self._at : self._at + low.size]
            out[: len(piece)] = piece
            self._recorded.append(low)
            self._at += low.size
            if self._at >= len(self._sound):
                self._sound, self.quiet_since = None, self.count + low.size
        else:
            out, noise = self.canceller.step(low)
            self.noise = np.concatenate([self.noise[noise.size :], noise])
        self.count += low.size
        wide = np.zeros((mic.size, 2))
        wide[::STEP] = out * STEP
        wide, self._up = signal.lfilter(LOWPASS, 1.0, wide, axis=0, zi=self._up)
        return np.clip(wide, -predict.PEAK, predict.PEAK)

    def play(self, sound: np.ndarray) -> None:
        self._recorded, self._at = [], 0
        self._sound = sound

    @property
    def playing(self) -> bool:
        return self._sound is not None

    def recorded(self, size: int) -> np.ndarray:
        """What the microphone heard from the start of the latest `play`."""
        return np.concatenate(self._recorded)[:size]

    def _watch(self, frames: int, times, status) -> None:
        now = float(getattr(times, "outputBufferDacTime", 0.0))
        jumped = self._due and now and abs(now - self._due) > STALL_SEC
        self._due = now + frames / SOUND_RATE if now else 0.0
        dropped = any(getattr(status, name, False) for name in
                      ("input_underflow", "input_overflow", "output_underflow", "output_overflow"))
        if (jumped or dropped) and self.count >= START_SEC * predict.RATE:
            self.stalls += 1
            self.canceller.tripped = "the sound stalled, so the measured paths no longer hold"

    def open(self, input_device: int, output_device: int) -> sd.Stream:
        return sd.Stream(device=(input_device, output_device), channels=(1, 2), samplerate=SOUND_RATE,
                         blocksize=BLOCK, latency=0.0, dtype="float32", callback=self)
