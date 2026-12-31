"""A phone that is just a microphone of the Mac, such as an iPhone through Continuity. See `MacMicPhone`.

It answers what a session asks of `phone/client.Phone`, with no phone server, page or certificate: the level and
phase of the tones, raw recordings and the running sound, all counted in the microphone's own samples. macOS
brings an iPhone's sound over on the iPhone's clock, so it drifts against the Mac's as a phone's page does.
"""

from __future__ import annotations

import cmath
import collections
import math
import threading
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np

from noise_cancelling.listen.readings import demodulate
from noise_cancelling.phone.client import STEADY_MIC, Phone, PhoneGone

RATE = 48_000
KEPT_SEC = 30.0
WINDOW_SEC = 0.4  # of each tone reading, as long as the phone page's
REPORT_SEC = 0.1  # a new reading this often
GONE_SEC = 1.0  # without sound for this long, the microphone counts as not there
START_SEC = 15.0  # an iPhone takes a few seconds to start

# Takes what to call with each block (samples, whether some were lost before it) and gives a started stream.
OpenInput = Callable[[Callable[[np.ndarray, bool], None]], object]


def device_input(name: str) -> OpenInput:
    """The Mac's input device with `name` in its name."""
    def open_input(heard: Callable[[np.ndarray, bool], None]):
        import sounddevice as sd

        from noise_cancelling.play.devices import resolve_input_device

        stream = sd.InputStream(device=resolve_input_device(name), channels=1, samplerate=RATE, dtype="float32",
                                callback=lambda data, frames, when, status: heard(data[:, 0], status.input_overflow))
        stream.start()
        return stream

    return open_input


class MacMicPhone:
    def __init__(self, open_input: OpenInput, rate: int = RATE, clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        self.rate, self.clock, self.sleep = rate, clock, sleep
        self.frequencies: list[float] = []
        self.lost = 0  # times sound was lost, each starting a new sample clock
        self.total = 0  # samples so far
        self.arrived = -math.inf  # when sound last came. All zeros is a paused or refused microphone
        self.blocks: collections.deque = collections.deque()  # (first sample, samples, when it came)
        self._lock = threading.Lock()
        self._stream = open_input(self._heard)

    def close(self) -> None:
        for end in ("stop", "close"):
            getattr(self._stream, end, lambda: None)()

    def _heard(self, samples: np.ndarray, lost: bool) -> None:
        now = self.clock()
        with self._lock:
            self.lost += bool(lost)
            self.blocks.append((self.total, np.array(samples, dtype=np.float32), now))
            self.total += len(samples)
            while self.blocks[0][0] + len(self.blocks[0][1]) < self.total - KEPT_SEC * self.rate:
                self.blocks.popleft()
            if np.any(samples):
                self.arrived = now

    @property
    def streaming(self) -> bool:
        return self.clock() - self.arrived < GONE_SEC

    @property
    def clock_id(self) -> str:
        return f"mac-mic-{self.lost}"

    def since(self, first: int) -> tuple[int, np.ndarray]:
        """The kept samples from number `first` on, and the number of the first one given."""
        with self._lock:
            parts = [(at, block) for at, block, _ in self.blocks if at + len(block) > first]
        if not parts:
            return self.total, np.zeros(0, dtype=np.float32)
        start = max(first, parts[0][0])
        return start, np.concatenate([block for _, block in parts])[start - parts[0][0]:]

    def prepare(self) -> None:
        """Wait until sound comes."""
        deadline = self.clock() + START_SEC
        while not self.streaming:
            if self.clock() > deadline:
                raise PhoneGone("no sound from the microphone. Is the iPhone near, locked and on the same Apple "
                                "Account, and may the Terminal use the microphone?")
            self.sleep(0.1)

    def listen_for(self, frequencies: list[float]) -> None:
        self.frequencies = frequencies

    def tone_bank(self) -> dict | None:
        """The latest reading of the tones, or None with no tones or no sound."""
        step, size = int(REPORT_SEC * self.rate), int(WINDOW_SEC * self.rate)
        end = self.total // step * step
        if not self.frequencies or not self.streaming or end < size:
            return None
        start, samples = self.since(end - size)
        samples = samples[: end - start]
        tones = []
        for hz in self.frequencies:
            phasor = demodulate(samples, self.rate, hz, start)
            tones.append({"target_frequency_hz": hz, "magnitude_dbfs": 20 * math.log10(abs(phasor) + 1e-12),
                          "reference_phase_deg": math.degrees(cmath.phase(phasor))})
        return {"sample_clock_id": self.clock_id, "window_start_sample": start, "window_sample_rate_hz": self.rate,
                "window_sec": len(samples) / self.rate, "tones": tones}

    def mic_meter(self) -> dict:
        _, samples = self.since(self.total - int(0.1 * self.rate))
        rms = float(np.sqrt(np.mean(np.square(samples)))) if len(samples) else 0.0
        return {"ok": self.streaming, "is_streaming": self.streaming, "updated_at_ms": max(self.arrived, 0.0) * 1000,
                "rms_dbfs": 20 * math.log10(rms + 1e-12)}

    def stream(self, clock: str, after: int) -> tuple[str, float, int, np.ndarray]:
        """As `Phone.stream`: the sound that came after sample `after`, waiting a little for it."""
        same = clock == self.clock_id
        wanted = after if same else max(0, self.total - int(0.5 * self.rate))
        deadline = self.clock() + 0.2
        while self.total <= wanted and self.clock() < deadline:
            self.sleep(0.01)
        start, samples = self.since(wanted)
        return self.clock_id, float(self.rate), start, samples.astype(float)

    def record(self, label: str, seconds: float) -> tuple[np.ndarray, int]:
        """The next `seconds` of sound."""
        first, count = self.total, int(seconds * self.rate)
        deadline = self.clock() + seconds + START_SEC
        while self.total < first + count:
            if self.clock() > deadline:
                raise PhoneGone(f"the microphone stopped during recording {label}")
            self.sleep(0.05)
        start, samples = self.since(first)
        if start != first or not np.any(samples[:count]):
            raise PhoneGone(f"recording {label} is lost or silent")
        return samples[:count].astype(float), self.rate


def open_phone(microphone: str, server_url: str, server_root: Path) -> Phone | MacMicPhone:
    """The Mac's input named `microphone` as the phone, or with none named the phone behind the server."""
    if microphone:
        return MacMicPhone(device_input(microphone))
    return Phone(server_url, server_root, STEADY_MIC)
