"""Does always-on start, and come back after the room or the Mac changes? Start at `main`.

The made-up Mac (`always_on/made_up_mac.py`) at the real Mac's delay, 0.94 s. The drop is at a spot where a kept setting
is exact, computed each second from what the speakers really put out, so it judges the app without trusting its own
estimate.

    python scripts/simulate_recovery.py start     # seconds to 6 and 9 dB
    python scripts/simulate_recovery.py change    # what happens after each change, made 30 s in
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
from scipy.signal import hilbert

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.always_on import made_up_mac, rehearse_live  # noqa: E402
from noise_cancelling.always_on.live import Live  # noqa: E402
from noise_cancelling.always_on.profile import predicted_knob  # noqa: E402

FS, LEVEL = 48000, 0.004
REAL_WAYS = ((0.8, int(os.environ.get("DELAY", "45120"))), (0.7, int(os.environ.get("DELAY", "45120")) + 60))
CHANGE_AT = 30 * FS
MOVED = {"moved small": (1.3, 60), "moved big": (1.8, 92), "turned": (1.0, 200)}
JUMPS = {"pitch+2": 2.0, "pitch+3": 3.0}
CASES = ("pitch+3", "moved small", "moved big", "turned", "stops", "louder", "softer", "pitch+2", "phase")


def main(what: list[str]) -> None:
    made_up_mac.WAYS = rehearse_live.WAYS = REAL_WAYS
    if "start" in what:
        for saved in (True, False):
            for hz in (100.0, 120.0):
                found = [start(run("none", saved, 40, hz, seed)[0]) for seed in range(3)]
                print(f"start {kind(saved):8}{hz:.0f} Hz, seconds to 6 and 9 dB: {found}", flush=True)
    if "change" in what:
        for case in CASES:
            for saved in (True, False):
                print(f"{case:12} {kind(saved):8}", after(*run(case, saved)), flush=True)


def kind(saved: bool) -> str:
    return "saved" if saved else "unsaved"


def source(case: str, hz: float):
    """The hum as this case has it."""

    def hum(s: np.ndarray) -> np.ndarray:
        later = s >= CHANGE_AT
        level = np.full(s.shape, LEVEL)
        if case == "stops":
            level[later & (s < CHANGE_AT + 20 * FS)] = 0.0
        if case in ("louder", "softer"):
            level[later] *= 2.0 if case == "louder" else 0.5
        turns = hz * s / FS + JUMPS.get(case, 0.0) * np.maximum(s - CHANGE_AT, 0) / FS
        phase = 2 * np.pi * turns
        if case == "phase":  # a compressor restarts at another timing
            phase[later] += 2.5
        return level * np.cos(phase)

    return hum


def run(case: str, saved: bool = True, secs: int = 90, hz: float = 100.0, seed: int = 0) -> tuple[list[float], Live]:
    """The drop each second, and the app as it ended."""
    live = rehearse_live.made_up({}, dead_hz=None)
    at = np.random.default_rng(seed).uniform(0, 6.28, 2)
    hum = source(case, hz)

    def wobble(s: np.ndarray) -> np.ndarray:
        return LEVEL * 0.014 * np.cos(2 * np.pi * s / FS * 0.37 + at[0]) * np.cos(2 * np.pi * hz * s / FS + at[1])

    live.rig.other = lambda s: hum(s) + wobble(s)
    left, right = (live.rig.path(hz) * part / 1.5 for part in (0.8, 0.7))
    knob = predicted_knob(rehearse_live.MODEL, hz) * rehearse_live.EARS_DIFFER
    if saved:
        both = left + right
        live.app.recall = lambda f: (knob, knob) if abs(f - hz) < 1.0 else None
        live.known = lambda f: ((left / both, right / both), abs(both)) if abs(f - hz) < 1.0 else None
    else:
        live.app.strength = 1.0
    moved = MOVED.get(case)
    while live.rig.mac.heard_samples < secs * FS and not live.stopped:
        if moved and live.rig.mac.heard_samples >= CHANGE_AT:
            live.rig.moved = moved
        live.step()
    return drops(live, hum, knob, moved), live


def drops(live: Live, hum, knob: complex, moved: tuple[float, int] | None) -> list[float]:
    """How much quieter each second is where the sound `-knob` times the hum, at the speakers, is exactly right."""
    count = live.rig.mac.heard_samples

    def played(way: tuple[float, int]) -> np.ndarray:
        live.rig.moved = way
        out = np.zeros(count)
        for speaker, gain, late in live.rig.ways():
            out[late:] += gain * live.rig.played[: count - late, speaker]
        return out

    own = played((1.0, 0))
    if moved:
        own[CHANGE_AT:] = played(moved)[CHANGE_AT:]
    full = hum(np.arange(count))
    need = -np.real(knob * hilbert(full))
    found = []
    for first in range(0, count - FS, FS):
        second = slice(first, first + FS)
        power = np.mean(full[second] ** 2) * abs(knob) ** 2
        reference = power if power > 1e-12 else (LEVEL * abs(knob)) ** 2 / 2
        found.append(float(-10 * np.log10(np.mean((own[second] - need[second]) ** 2) / reference + 1e-9)))
    return found


def start(drop: list[float]) -> tuple[int | None, int | None]:
    return tuple(next((i for i, d in enumerate(drop) if d >= target), None) for target in (6, 9))


def after(drop: list[float], live: Live, since: int = 30) -> str:
    late = drop[since:]
    back = next((i for i in range(len(late) - 2) if min(late[i : i + 3]) >= 6), None)
    return (f"worst {min(late):6.1f}  back after {back} s  last 10 s {np.median(drop[-10:]):6.1f}  "
            f"stopped={bool(live.stopped)}")


if __name__ == "__main__":
    main(sys.argv[1:] or ["start", "change"])
