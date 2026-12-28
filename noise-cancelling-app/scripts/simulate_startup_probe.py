"""Measure startup probe acceptance against a saved calibration without hardware.

Run with OPENBLAS_NUM_THREADS=1 python -m scripts.simulate_startup_probe.
The source is the existing glide WAV or a matched steady sine.
"""

import cmath
import json
import math
from pathlib import Path
from unittest.mock import patch

import numpy as np
from scipy.io import wavfile

from noise_cancelling.always_on import live as live_module
from noise_cancelling.always_on import rehearse_live
from noise_cancelling.play.mac_audio import SAMPLE_RATE

WAV = Path("sounds/glide-120-to-120.2Hz.wav")
CALIBRATION = Path("runs/two-mac-reuse/20261228-140436/settings.tested.json")
LEVEL = 0.00228
DELAY = 0.94


def calibration() -> dict:
    """Load the measured 120 Hz setting used in the failed comparison."""
    return json.loads(CALIBRATION.read_text())[0]


def pair(values: list) -> tuple[complex, complex]:
    """Decode two saved complex numbers."""
    return complex(*values[0]), complex(*values[1])


def speaker_ways(saved: dict, mismatch: float) -> list:
    """Construct delays and gains matching the saved split at 120 Hz."""
    split = pair(saved["split"])
    base_phase = cmath.exp(-1j * math.pi / 4)
    ways = []
    for speaker, share in enumerate(split):
        target = saved["size"] * share * base_phase * mismatch
        period = SAMPLE_RATE / 120
        remainder = ((-math.pi / 2 - cmath.phase(target)) % (2 * math.pi)) / (2 * math.pi) * period
        delay = round((DELAY * SAMPLE_RATE - remainder) / period) * period + remainder
        ways.append((speaker, abs(target), round(delay)))
    return ways


def source(glide: bool, offset: float, phase: float):
    """Shift the source in time and phase while preserving the WAV curve."""
    rate, sound = wavfile.read(WAV, mmap=True)
    peak = float(np.max(np.abs(sound[:rate].astype(float))))
    shift = offset + phase / (2 * np.pi * 120)

    def room(samples: np.ndarray) -> np.ndarray:
        t = samples / SAMPLE_RATE + shift
        if not glide:
            return LEVEL * np.sin(2 * np.pi * 120 * t)
        index = (t * rate) % len(sound)
        lower = index.astype(int)
        fraction = index - lower
        return LEVEL * ((1 - fraction) * sound[lower] + fraction * sound[(lower + 1) % len(sound)]) / peak

    return room


def replay(glide: bool, offset: float, phase: float, mismatch: float = 1.0) -> dict:
    """Run only through the saved probe and compare its path with the true path."""
    saved = calibration()
    live = rehearse_live.made_up({}, dead_hz=None)
    ways = speaker_ways(saved, mismatch)
    live.rig.ways = lambda: ways
    live.rig.other = source(glide, offset, phase)
    live.delay_sec = DELAY
    live.app.recall = lambda hz: pair(saved["speakers"]) if abs(hz - saved["hz"]) <= 1 else None
    live.known = lambda hz: (pair(saved["split"]), saved["size"]) if abs(hz - saved["hz"]) <= 1 else None
    attempts = []
    probe = live_module.probe
    done = False

    def observe(*args, **kwargs):
        read, doubt = probe(*args, **kwargs)
        hz = args[2]
        truth = live.rig.path(hz)
        attempts.append({"doubt": round(float(doubt), 3), "heard": round(abs(read) / saved["size"], 3),
                         "path_error": round(abs(read - truth) / abs(truth), 3)})
        return read, doubt

    def startup_only() -> None:
        nonlocal done
        tone = next((t for t in live.app.tones if not t.hum.lost and not t.wait_sec), None)
        if tone is not None:
            live._probed(tone.hum.hz, abs(tone.hum.z))
            done = True

    live._test_new = startup_only
    with patch.object(live_module, "probe", observe):
        while not done and live.rig.mac.heard_samples < 12 * SAMPLE_RATE and not live.stopped:
            live.step()
    accepted = any(e["kind"] == "tested" for e in live.history)
    return {"accepted": accepted, "attempts": attempts, "time": round(live.rig.mac.heard_samples / SAMPLE_RATE, 2)}


def main() -> None:
    for glide in (False, True):
        for offset in (6, 9, 12):
            for phase in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
                result = replay(glide, offset, phase)
                print("glide", glide, "offset", offset, "phase_deg", round(math.degrees(phase)), result, flush=True)
    print("path mismatch", replay(True, 9, 0, 1.2), flush=True)


if __name__ == "__main__":
    main()
