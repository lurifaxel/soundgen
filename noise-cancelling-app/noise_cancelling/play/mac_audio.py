"""The MacBook's speakers and microphone as one audio stream, so they share a clock."""

from __future__ import annotations

import collections
import sys
import threading
import time
from collections.abc import Callable
from typing import Any

import numpy as np
import sounddevice as sd

from noise_cancelling.listen.levels import level_dbfs
from noise_cancelling.listen.readings import demodulate
from noise_cancelling.play.players import ToneSet

SAMPLE_RATE = 48_000
KEPT_SEC = 10
# A stall leaves the delay from speakers to microphone permanently different. It shows as audio the
# sound system says it dropped, or as a gap in its timestamps.
SLIP_SEC = 0.01
# Much sound kept in hand against stalls: heard about 0.94 s after it is made, against 0.19 s.
LARGE_BLOCK, LARGE_LATENCY_SEC = 2048, 0.25
# From speakers to microphone, where the sound system's stamps cannot say: axel's Mac took 0.17 to 0.19 s.
DELAY_SEC = 0.19
DELAYS_BELIEVED = (0.005, 1.5)  # what the stamps may say and be believed
START_SEC = 1.0  # a stream may stumble while it starts, before anything is measured
SWITCH_SEC = 0.0005  # how long another thread may keep the sound's callback waiting for Python: 5 ms otherwise
DROPPED = ("input_underflow", "input_overflow", "output_underflow", "output_overflow")
STAMPS = ("inputBufferAdcTime", "outputBufferDacTime")
# A stall shifts the timestamps for good. With a large block size the real Mac stamps a single block two blocks
# early now and then, so only a shift that several blocks in a row agree on is one.
SHIFTED_BLOCKS = 4
# Both stamps moving by the same says by how much the speakers have fallen behind the microphone, though their
# difference stays: seen in the real Mac's path readings on 28 December, to within 1 ms.
SAME_SHIFT_SEC = 0.001
SHOWN_BLOCKS = 8  # before a stall, logged with it
TIMED_BLOCKS = 100  # the first blocks' timing is kept, to see how a Mac really delivers them


def open_duplex(input_device: int, output_device: int, sample_rate: int, callback: Callable,
                blocksize: int = 0, latency: float | None = None) -> sd.Stream:
    """One stream of microphone and two speakers whose callback is Python, set up not to stall.

    No low latency is asked for: with the low ones the sound system keeps too little in hand to wait for Python,
    and stalls again and again (docs/experiments/lessons.md). Every stall spoils what was measured. An app to
    which delay does not matter may ask for more than the default.
    """
    sys.setswitchinterval(SWITCH_SEC)
    return sd.Stream(device=(input_device, output_device), channels=(1, 2), samplerate=sample_rate,
                     blocksize=blocksize, dtype="float32", callback=callback,
                     **({} if latency is None else {"latency": latency}))


class MacAudio:
    """Plays a `ToneSet` and keeps the last seconds of what the microphone heard."""

    def __init__(self, player: ToneSet) -> None:
        self.player = player
        self.blocks: collections.deque = collections.deque()  # (first sample, samples)
        self.heard_samples = 0
        self.level_dbfs = (-120.0, -120.0, -120.0)  # microphone, left and right speaker, latest block
        self.slips = 0  # stalls since the stream started
        self.hushed = False
        self.late_sec = 0.0  # how much later the speakers are now heard, summed over the stalls that told
        self.unmeasured = 0  # stalls that did not
        self.last_slip: dict = {}  # what the latest stall looked like, to tell its causes apart
        self._called = 0.0
        self._shift: list[float | None] = [None for _ in STAMPS]  # each stamp less its samples' time, when steady
        self._away = [0 for _ in STAMPS]  # blocks in a row away from that
        self._stamped: collections.deque = collections.deque(maxlen=SHOWN_BLOCKS)  # the latest of them all
        self.timings: list[tuple] = []  # (ms since the last block, block, each stamp less the samples' time, s)
        self._lock = threading.Lock()

    def __call__(self, indata: np.ndarray, outdata: np.ndarray, frames: int, _time: Any, status: Any) -> None:
        began = time.monotonic()
        self.player(outdata, frames, _time, status)
        if self.hushed:
            outdata.fill(0)
        gap, self._called = began - self._called if self._called else 0.0, began
        if len(self.timings) < TIMED_BLOCKS:
            self.timings.append((round(1000 * gap, 1), frames, *(
                round(getattr(_time, name, 0.0) - self.heard_samples / SAMPLE_RATE, 4) for name in STAMPS)))
        if self._slipped(_time, status):
            self.slips += 1
            self.last_slip = {"dropped": [name for name in DROPPED if getattr(status, name, False)],
                              "since_last_ms": round(1000 * gap, 1), "block_ms": round(1000 * frames / SAMPLE_RATE, 1),
                              "render_ms": round(1000 * (time.monotonic() - began), 1),
                              "stamps_late_ms": [[round(1000 * (one - self._shift[i])) for i, one in enumerate(late)
                                                  if self._shift[i] is not None] for late in self._stamped]}
        self.level_dbfs = tuple(level_dbfs(signal) for signal in (indata[:, 0], outdata[:, 0], outdata[:, 1]))
        with self._lock:
            self.blocks.append((self.heard_samples, indata[:, 0].astype(float)))
            self.heard_samples += frames
            while self.blocks[0][0] < self.heard_samples - KEPT_SEC * SAMPLE_RATE:
                self.blocks.popleft()

    def new_stream(self) -> None:
        """Before another stream calls in: its clocks and pace have nothing to do with the last one's."""
        self._called, self._shift, self._away = 0.0, [None for _ in STAMPS], [0 for _ in STAMPS]
        self._stamped.clear()

    def _slipped(self, stamps: Any, status: Any) -> bool:
        jumps = []
        late = []
        for i, name in enumerate(STAMPS):
            at = getattr(stamps, name, 0.0)
            if not at:  # unknown
                self._shift[i], self._away[i] = None, 0
                continue
            late.append(at - self.heard_samples / SAMPLE_RATE)
            if self._shift[i] is None or abs(late[-1] - self._shift[i]) <= SLIP_SEC:
                self._shift[i], self._away[i] = late[-1], 0  # follows the slow drift of the two clocks
                continue
            self._away[i] += 1
            if self._away[i] >= SHIFTED_BLOCKS:
                jumps.append(late[-1] - self._shift[i])
                self._shift[i], self._away[i] = late[-1], 0
        self._stamped.append(late)
        dropped = any(getattr(status, name, False) for name in DROPPED)
        if self.heard_samples < START_SEC * SAMPLE_RATE or not (jumps or dropped):
            return False
        if len(jumps) == len(STAMPS) and abs(jumps[0] - jumps[1]) <= SAME_SHIFT_SEC and not dropped:
            self.late_sec += sum(jumps) / len(jumps)
        else:
            self.unmeasured += 1
        return True

    def hush(self) -> None:
        """Silence from the next block on, for good: the run is ending."""
        self.hushed = True

    def open(self, input_device: int, output_device: int, blocksize: int = 0,
             latency: float | None = None) -> sd.Stream:
        return open_duplex(input_device, output_device, SAMPLE_RATE, self, blocksize, latency)

    def loop_delay_sec(self) -> float | None:
        """From a sample handed to the speakers to the microphone hearing it, as the sound system stamps them."""
        heard, played = self._shift
        if heard is None or played is None or not DELAYS_BELIEVED[0] <= played - heard <= DELAYS_BELIEVED[1]:
            return None
        return played - heard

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
