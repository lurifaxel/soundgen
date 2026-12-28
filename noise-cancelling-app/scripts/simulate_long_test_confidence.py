"""Compare confidence updates after a long simulated speaker test.

Run with `OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m scripts.simulate_long_test_confidence`.
No hardware is opened.
"""

from contextlib import nullcontext
from unittest.mock import patch

import numpy as np

from noise_cancelling.always_on import made_up_mac, rehearse_live, speaker_test
from noise_cancelling.always_on.follow import PITCH_STEP, Hum
from noise_cancelling.always_on.live import Live
from noise_cancelling.always_on.profile import predicted_knob
from scripts.simulate_glide_follow_tests import frozen_measure

RATE = made_up_mac.SAMPLE_RATE
WAYS = ((0.0328, 45_120), (0.0288, 45_180))


def rejected(hum, heard, seconds):
    """Whether the phase gate rejects a reading."""
    return not hum.z or not heard or abs(np.angle(heard / hum.z)) > 2 * np.pi * PITCH_STEP * seconds


def legacy_follow(hum, heard, others, seconds, middle, most):
    """Reproduce the former prediction-before-gate behavior."""
    hum._predict(seconds)
    if rejected(hum, heard, seconds):
        return
    before, level = hum.hz, abs(hum.z)
    hum._correct(heard, others, most)
    if abs(hum.z):
        hum.z *= level / abs(hum.z)
    hum.z *= np.exp(2j * np.pi * (before - hum.hz) * middle)


def observed_follow(original, fault, updates):
    """Record the confidence change and optionally inject a phase error."""
    def observe(hum, heard, others, seconds, middle, most):
        if fault:
            heard *= np.exp(0.25j)
        angle = float(np.degrees(np.angle(heard / hum.z))) if hum.z else 0.0
        before = float(np.sqrt(hum.variance) / max(abs(hum.z), 1e-12))
        is_rejected = bool(rejected(hum, heard, seconds))
        original(hum, heard, others, seconds, middle, most)
        after = float(np.sqrt(hum.variance) / max(abs(hum.z), 1e-12))
        updates.append((round(angle, 1), is_rejected, round(before, 2), round(after, 2)))

    return observe


def room(samples):
    """A steady source and a second tone that triggers a full test."""
    t = samples / RATE
    wobble = np.cos(2 * np.pi * 0.37 * t + 1) * np.cos(2 * np.pi * 120 * t + 2)
    return (0.0028 * np.cos(2 * np.pi * 120 * t) + 0.000056 * wobble
            + 0.00015 * (t > 7) * np.cos(2 * np.pi * 107.106 * t))


def make_live():
    """Build the simulated controller with the measured delay and path size."""
    made_up_mac.WAYS = rehearse_live.WAYS = WAYS
    live = rehearse_live.made_up({}, dead_hz=None)
    live.rig.other = room
    left, right = (live.rig.path(120.0) * part / 1.5 for part in (0.8, 0.7))
    both = left + right
    setting = predicted_knob(rehearse_live.MODEL, 120.0) * rehearse_live.EARS_DIFFER
    live.app.recall = lambda hz: (setting, setting)
    live.known = lambda hz: ((left / both, right / both), abs(both)) if abs(hz - 120) < 1 else None
    return live


def three_rounds(original):
    """Wait for the third round before accepting the speaker test."""
    def judge(tried, found, rounds, largest):
        if rounds >= 3:
            original(tried, found, rounds, largest)

    return judge


def commands_after_test(live):
    """Return the established tone's command and lost state after the test."""
    history = []
    for entry in live.history:
        if entry["kind"] != "second" or not 40 <= entry["t"] <= 48:
            continue
        tone = next((t for t in entry["tones"] if 118 < t["hz"] < 122), None)
        if tone:
            history.append((round(entry["t"], 1), round(abs(tone["command"]), 4),
                            round(float(tone["level"]), 5), tone["lost"]))
    return history


def replay(mode: str, fault: bool = False) -> dict:
    """Return post-test commands and confidence for the selected controller."""
    live = make_live()
    updates = []
    follow = legacy_follow if mode == "legacy" else Hum.follow_phase
    tracking = patch.object(Live, "_measure_following", frozen_measure) if mode == "frozen" else nullcontext()
    with (tracking, patch.object(Hum, "follow_phase", observed_follow(follow, fault, updates)),
          patch.object(speaker_test, "_judge", three_rounds(speaker_test._judge)),
          patch.object(speaker_test, "_judge_quickly", lambda *args: None),
          patch.object(speaker_test, "ROUNDS_MOST", 3)):
        while live.rig.mac.heard_samples < 49 * RATE and not live.stopped:
            live.step()
    tests = [(round(e["t"], 1), round(e["hz"], 2), e["rounds"])
             for e in live.history if e["kind"] == "tested"]
    return {"tests": tests, "updates": updates, "commands": commands_after_test(live), "stopped": bool(live.stopped)}


def main():
    for fault in (False, True):
        for mode in ("frozen", "legacy", "production"):
            result = replay(mode, fault)
            print("fault", fault, mode, result, flush=True)


if __name__ == "__main__":
    main()
