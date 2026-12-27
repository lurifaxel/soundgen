"""The sound side ends for certain: hushed at once when the window goes, and never stuck on a closed pipe."""

from __future__ import annotations

import io
import signal
import time

import numpy as np
import pytest

from noise_cancelling.play.mac_audio import SAMPLE_RATE, MacAudio
from noise_cancelling.play.players import ToneSet
from noise_cancelling.user_mode import leaving


def test_a_window_that_has_gone_hushes_and_interrupts_the_run() -> None:
    parents, hushed = iter([100]), []
    done = leaving.watch(lambda: hushed.append(True), parent=lambda: next(parents, 1), leave=lambda _: None)
    try:
        with pytest.raises(KeyboardInterrupt):
            for _ in range(100):
                time.sleep(0.05)
    finally:
        done()
    assert hushed


def test_a_second_ctrl_c_does_not_cut_off_the_saving() -> None:
    done = leaving.watch(lambda: None, leave=lambda _: None)
    try:
        with pytest.raises(KeyboardInterrupt):
            signal.raise_signal(signal.SIGINT)
        signal.raise_signal(signal.SIGINT)
    finally:
        done()


def test_a_hushed_stream_plays_nothing() -> None:
    player = ToneSet(SAMPLE_RATE, 1)
    player.set(0, 200.0, 0.1)
    mac, out = MacAudio(player), np.zeros((512, 2), dtype="float32")
    mac(np.zeros((512, 1)), out, 512, None, None)
    assert np.abs(out).max() > 0
    mac.hush()
    mac(np.zeros((512, 1)), out, 512, None, None)
    assert np.abs(out).max() == 0


def test_printing_to_a_window_that_has_gone_is_not_an_error() -> None:
    class Gone(io.StringIO):
        def write(self, words: str) -> int:
            raise BrokenPipeError

        def flush(self) -> None:
            raise BrokenPipeError

    out = leaving.Unbroken(Gone())
    print("anyone there?", file=out, flush=True)
