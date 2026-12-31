"""How much sound should the Mac keep in hand? Start at `Buffers`.

A small buffer is heard about 0.2 s after it is made and a large one 0.94 s. The real Mac dropped sound with the small
one when it was busy, never with the large one, and on recorded hums the short delay is worth next to nothing
(docs/experiments/2026-12-31_21-45_which_sound_buffer.md). So `scripts/always_on.py` takes the large one. Asked for
neither (`large` None), this starts small and reopens with the large one if the sound drops out
`STALLS_BEFORE_LARGE` times.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from noise_cancelling.always_on.live import Live
from noise_cancelling.play.mac_audio import MacAudio

LARGE_BLOCK, LARGE_LATENCY_SEC = 2048, 0.25
STALLS_BEFORE_LARGE = 2  # one may be chance


class Buffers:
    def __init__(self, mac: MacAudio, open_stream: Callable, large: bool | None) -> None:
        """`open_stream(*(block, latency))` opens it; `large` is None to start small and see."""
        self.mac, self._open, self.may_widen = mac, open_stream, large is None
        self.large = bool(large)
        self.stream = self._opened()

    def _opened(self):
        return self._open(*((LARGE_BLOCK, LARGE_LATENCY_SEC) if self.large else ()))

    def start(self) -> None:
        self.stream.start()

    @property
    def delay_sec(self) -> float:
        """Speakers to microphone, as the sound system says."""
        return float(np.sum(getattr(self.stream, "latency", 0.0)))

    def watch(self, live: Live) -> None:
        """Between steps: go over to the large buffer once the small one has dropped out too often."""
        if not self.may_widen or self.mac.slips < STALLS_BEFORE_LARGE:
            return
        self.may_widen, self.large = False, True
        live.say("the sound keeps dropping out: keeping more of it in hand. A few seconds of silence.")
        live.hush()
        self.close()
        self.mac.new_stream()
        self.stream = self._opened()
        self.start()
        live.rebuffered(self.delay_sec)

    def close(self) -> None:
        self.stream.stop()
        self.stream.close()
