import cmath
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import hold_test  # noqa: E402


def test_follower_carries_a_turning_noise_forward_past_half_a_turn():
    follower = hold_test.Follower()
    for i in range(400):
        follower.add(i * 0.4, 0.001 * cmath.exp(1j * (1.0 + 0.1 * i * 0.4)))
    assert math.isclose(follower.turn(161.0), 0.1 * 161.0, abs_tol=1e-6)


def test_referring_to_the_clock_leaves_the_sound_as_it_was():
    def tone():
        anti = hold_test.ToneSet(48_000, 1)
        anti.set(0, 150.0, 0.1, 0.3)
        anti.render(1000)
        anti.set(0, 150.2, 0.1, 0.3)
        anti.render(777)
        return anti

    changed, same = tone(), tone()
    hold_test.refer_to_clock(changed, 150.2, 0.1, 0.3)
    assert np.allclose(changed.render(500), same.render(500))


def test_hold_follows_a_drifting_noise_past_a_loud_anti_tone(monkeypatch):
    now, sounding = [0.0], [(0.0, 0j)]
    path, drift = 0.4 * cmath.exp(0.7j), 2 * math.pi * 0.01  # the path is measured 8% and 0.1 rad wrong
    noise = 0.001 * cmath.exp(2.0j)

    def noise_at(t):
        return noise * cmath.exp(1j * drift * t)

    aim = -noise / path  # the anti-tone that cancels at the phone, which is taken to hear as the Mac does

    class Anti:
        def set(self, _index, _frequency, amplitude, phase):
            sounding.append((now[0], amplitude * cmath.exp(1j * phase)))

    class Mac:
        slips = 0

        @property
        def heard_samples(self):
            return int(now[0] * 48_000)

        def tone(self, _frequency, seconds):
            middle = now[0] - seconds / 2
            anti = hold_test.as_heard([(t + 0.05, c) for t, c in sounding], now[0] - seconds + 0.05, now[0] + 0.05)
            return noise_at(middle) + path * anti, middle

    class Phone:
        def tone_bank(self):
            left = abs(noise_at(now[0]) + path * sounding[-1][1])
            return {"window_start_sample": now[0], "tones": [{"magnitude_dbfs": 20 * math.log10(left + 1e-9)}]}

    fake = type("T", (), {"monotonic": staticmethod(lambda: now[0]),
                          "sleep": staticmethod(lambda s: now.__setitem__(0, now[0] + s))})
    monkeypatch.setattr(hold_test, "time", fake)
    anti = Anti()
    anti.set(0, 150.0, abs(aim), cmath.phase(aim))
    result = hold_test.hold(Mac(), anti, Phone(), path * 1.08 * cmath.exp(0.1j),
                            (150.0, abs(aim), cmath.phase(aim)), lambda line: None)
    assert [m["followed_db"] > 15 for m in result["marks"]] == [True] * 4
    assert min(m["frozen_db"] for m in result["marks"]) < 3  # which mark depends on where the turning is then
