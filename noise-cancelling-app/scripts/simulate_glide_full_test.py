"""Replay a full secondary speaker test with a scaled simulated microphone path.

Run with OPENBLAS_NUM_THREADS=1 python -m scripts.simulate_glide_full_test.
"""

import argparse
import cmath
import math
from unittest.mock import patch

import numpy as np

from noise_cancelling.always_on import made_up_mac, rehearse_live, speaker_test
from scripts.simulate_glide import RATE, WAYS, phase
from scripts.simulate_glide_secondary import PRIMARY, SECONDARY, WINDOWS

TARGET_PATH = 0.055


def scaled_ways() -> tuple:
    """Scale both speaker gains to the measured combined path magnitude."""
    path = sum(gain * cmath.exp(-2j * math.pi * 120 * late / RATE) for gain, late in WAYS)
    factor = TARGET_PATH / abs(path)
    return tuple((gain * factor, late) for gain, late in WAYS)


def primary_change(live, drift: float, start: int, end: int) -> float:
    """Project the simulated microphone output onto the primary phase."""
    samples = np.arange(start * RATE, end * RATE, 12)
    own = sum(gain * live.rig.played[samples - late, speaker]
              for speaker, gain, late in live.rig.ways())
    projection = 2 * np.mean(own * np.exp(-1j * phase(samples, drift, 0)))
    return float(20 * np.log10(abs(1 + projection / PRIMARY)))


def make_live(drift: float, secondary: bool, two_rounds: bool):
    """Set up the scaled path and restrict saved settings to the primary."""
    made_up_mac.WAYS = rehearse_live.WAYS = scaled_ways()
    live = rehearse_live.made_up({}, dead_hz=None)
    live.app.recall = lambda hz: (0.55, 0.55) if abs(hz - 120) <= 1 else None
    left, right = (live.rig.path(120) * part / 1.5 for part in (0.8, 0.7))
    both = left + right
    live.known = lambda hz: ((left / both, right / both), abs(both)) if abs(hz - 120) <= 1 else None

    def room(samples: np.ndarray) -> np.ndarray:
        t = samples / RATE
        wob = np.cos(2 * np.pi * 0.37 * t + 1) * np.cos(2 * np.pi * 120 * t + 2)
        extra = SECONDARY * np.minimum(1, np.maximum(0, t - (10 if two_rounds else 18))) if secondary else 0
        return PRIMARY * (np.cos(phase(samples, drift, 0)) + 0.02 * wob) + extra * np.cos(2 * np.pi * 93 * t)

    live.rig.other = room
    return live


def observe_tests(live) -> list:
    """Record the time and primary command around each blocking test."""
    intervals = []
    test_new = live._test_new

    def test_with_timing() -> None:
        start = live.rig.mac.heard_samples / RATE
        before = next((t for t in live.app.tones if 115 < t.hum.hz < 125), None)
        magnitude = abs(before.command) if before else 0
        test_new()
        end = live.rig.mac.heard_samples / RATE
        if end - start > 0.5:
            after = next((t for t in live.app.tones if 115 < t.hum.hz < 125), None)
            intervals.append((round(start, 2), round(end, 2), round(magnitude, 4),
                              round(abs(after.command), 4) if after else 0))

    live._test_new = test_with_timing
    return intervals


def run_live(live) -> None:
    """Advance the simulated controller to the time limit."""
    while live.rig.mac.heard_samples < 48 * RATE and not live.stopped:
        live.step()


def replay(drift: float, secondary: bool, two_rounds: bool = False) -> dict:
    """Observe test intervals and primary changes without modifying the controller."""
    live = make_live(drift, secondary, two_rounds)
    intervals = observe_tests(live)
    if two_rounds:
        with patch.object(speaker_test, "_judge_quickly", lambda *args: None):
            run_live(live)
    else:
        run_live(live)
    heard = live.rig.mac.heard_samples
    windows = {f"{a}-{b}": round(primary_change(live, drift, a, b), 2)
               for a, b in WINDOWS if b * RATE <= heard}
    tests = [(round(e["t"], 2), e["hz"], e.get("rounds")) for e in live.history if e["kind"] == "tested"]
    return {"change_db": windows, "stopped": live.stopped, "tests": tests, "intervals": intervals}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--two-rounds", action="store_true")
    args = parser.parse_args()
    for label, drift in (("steady", 0), ("nominal", 0.2)):
        for secondary in (False, True):
            print(label, "secondary", secondary, replay(drift, secondary, args.two_rounds), flush=True)


if __name__ == "__main__":
    main()
