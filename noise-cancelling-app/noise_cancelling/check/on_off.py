"""Prove the reduction: record with the anti-tones on, off and on again."""

from __future__ import annotations

import time

from noise_cancelling.check.levels import analyse
from noise_cancelling.track.anti_tones import AntiTones


def record_on_off_on(phone, anti_tones: AntiTones, capture_sec: float) -> dict:
    """Hold the current anti-tones still, muting them for the middle recording."""
    frequencies = anti_tones.frequencies
    held = list(anti_tones.player.tones)[: len(frequencies)]
    checks = {}
    for label, on in (("on_1", True), ("off", False), ("on_2", True)):
        for i, (f, a, p) in enumerate(held):
            anti_tones.player.set(i, f, a if on else 0.0, p)
        time.sleep(3)
        checks[label] = analyse(*phone.record(label, capture_sec), frequencies)
    for label in ("on_1", "on_2"):
        print_reduction(label, checks["off"], checks[label], frequencies)
    return checks


def print_reduction(label: str, off: dict, on: dict, frequencies: list[float]) -> None:
    drops = [o - c for o, c in zip(off["tone_dbfs"], on["tone_dbfs"], strict=False)]
    print(f"{label}: " + ", ".join(f"{f:.0f} Hz {d:.1f} dB" for f, d in zip(frequencies, drops, strict=False))
          + f" | 50-2000 Hz {off['band_dbfs'] - on['band_dbfs']:.1f} dB")
