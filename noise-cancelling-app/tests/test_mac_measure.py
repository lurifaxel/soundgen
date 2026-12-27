"""The profile measurement on a made-up Mac: a delay, two gains, and nothing played before it is confirmed."""

from __future__ import annotations

import math

import numpy as np
import pytest

from noise_cancelling.solve import mac_measure


def made_up_mac(delay: int, gains: tuple[float, float]) -> np.ndarray:
    out, _ = mac_measure.signal()
    heard = out[:, 0] * gains[0] + out[:, 1] * gains[1]
    noise = np.random.default_rng(1).normal(0.0, 1e-5, heard.size)
    return np.concatenate([np.zeros(delay), heard])[: heard.size] + noise


def test_delay_level_and_phase_come_back() -> None:
    found = mac_measure.analyse(made_up_mac(960, (0.1, -0.02)))
    for name, gain in (("left", 0.1), ("right", -0.02)):
        one = found[name]
        assert one["delay_ms"] == pytest.approx(20.0, abs=0.1)
        assert one["level_db"] == pytest.approx([20 * math.log10(abs(gain))] * 6, abs=0.3)
        assert np.cos(np.radians(one["phase_deg"])) == pytest.approx([np.sign(gain)] * 6, abs=0.01)
        assert one["at_limit_off_db"] == pytest.approx([0.0] * 6, abs=0.5) and max(one["distortion"]) < 0.02
    assert max(found["noise_dbfs"]) < -90


def test_it_is_under_a_minute_and_never_louder_than_an_anti_tone() -> None:
    out, marks = mac_measure.signal()
    assert len(out) / mac_measure.RATE < 60 and np.abs(out).max() <= 0.06 + 1e-6
    assert len(marks) == 2 + 4 + 12


def test_two_macs_compare() -> None:
    a = mac_measure.analyse(made_up_mac(480, (0.1, 0.1)))
    b = mac_measure.analyse(made_up_mac(960, (0.2, 0.1)))
    lines = mac_measure.compare(a, b)
    assert "+6.0" in lines[2] and lines[0].startswith("left speaker: delay 10.0 and 20.0")
