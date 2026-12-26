"""The phone's sound as it arrives, kept in memory for whoever is cancelling."""

from __future__ import annotations

import threading

import numpy as np

KEEP_SEC = 10.0


class AudioFeed:
    """Samples with their place on the phone's clock: `put` by the phone's door, `after` by the canceller."""

    def __init__(self) -> None:
        self.changed = threading.Condition()
        self.clock, self.rate = "", 8000.0
        self.start = 0  # phone sample number of samples[0]
        self.samples = np.zeros(0, dtype=np.float32)

    def put(self, clock: str, rate: float, start: int, body: bytes) -> None:
        new = np.frombuffer(body, dtype="<f4")
        with self.changed:
            if clock != self.clock or start != self.start + len(self.samples):  # a restart, or a lost block
                self.clock, self.rate, self.start, self.samples = clock, rate, start, new
            else:
                self.samples = np.concatenate([self.samples, new])
            spare = len(self.samples) - int(KEEP_SEC * rate)
            if spare > 0:
                self.start, self.samples = self.start + spare, self.samples[spare:]
            self.changed.notify_all()

    def after(self, clock: str, number: int, wait_sec: float) -> tuple[str, float, int, bytes]:
        """What came after sample `number`, waiting a little for it: clock, rate, first number, samples."""
        with self.changed:
            self.changed.wait_for(lambda: self.clock != clock or self.start + len(self.samples) > number, wait_sec)
            first = max(self.start, number if self.clock == clock else self.start)
            return self.clock, self.rate, first, self.samples[first - self.start :].tobytes()
