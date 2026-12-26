"""The speaker map on made-up speakers: it finds their delay, their roll-off, and where the phone's copy starts."""

from __future__ import annotations

import json
import threading

import numpy as np
from scipy import signal

from noise_cancelling import speaker_map as sm


class Desk:
    """Speakers that roll off below 200 Hz, a microphone 12 ms away, a phone that starts 0.3 s early."""

    def __init__(self) -> None:
        self.rng = np.random.default_rng(1)
        self.played = threading.Event()
        self.out = np.zeros((1, 2))

    def hear(self, gain: float, delay: int) -> np.ndarray:
        sos = signal.butter(2, 200, "highpass", fs=sm.RATE, output="sos")
        sound = gain * signal.sosfilt(sos, self.out.sum(axis=1))
        sound = np.concatenate([np.zeros(delay), sound])
        return sound + 1e-6 * self.rng.standard_normal(sound.size)

    def playrec(self, out: np.ndarray) -> np.ndarray:
        self.out = out.astype(float)
        self.played.set()
        return self.hear(0.1, int(0.012 * sm.RATE))[: out.shape[0]]

    def record(self, label: str, seconds: float) -> tuple[np.ndarray, int]:
        assert self.played.wait(10)
        self.played.clear()
        heard = self.hear(0.02, int(0.3 * sm.RATE))
        return np.pad(heard, (0, max(0, int(seconds * sm.RATE) - heard.size))), sm.RATE


def test_the_map_of_made_up_speakers(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(sm, "TONES_HZ", (100, 200, 800))
    desk = Desk()
    saved = sm.main(["--out", str(tmp_path)], playrec=desk.playrec, phone=desk)
    found = json.loads(saved.read_text())
    assert all(11.0 < ms < 16.0 for ms in found["delay_ms"].values()), found["delay_ms"]
    for row in found["tones"]:
        assert row["mac"]["clean_up_to"] == 0.06, row
        assert abs(row["phone"]["per_unit"] / row["mac"]["per_unit"] - 0.2) < 0.01, row
    low, mid, high = sm.rolloff(saved, np.array([100.0, 200.0, 800.0]))
    assert abs(high - 1.0) < 0.01 and abs(mid - 0.71) < 0.03 and abs(low - 0.243) < 0.02
    impulses = np.load(saved.with_suffix(".npz"))
    assert impulses["phone_left"].size == int(sm.IR_SEC * sm.RATE)
