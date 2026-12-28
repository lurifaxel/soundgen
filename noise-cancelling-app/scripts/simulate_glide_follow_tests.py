"""Compare frozen and production tracking during simulated speaker tests.

Run with `OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m scripts.simulate_glide_follow_tests`.
No hardware is opened.
"""

from contextlib import nullcontext
from unittest.mock import patch

import numpy as np

from noise_cancelling.always_on import live as live_module
from noise_cancelling.always_on import made_up_mac, rehearse_live, speaker_test
from noise_cancelling.always_on.live import Live
from noise_cancelling.always_on.profile import predicted_knob
from scripts.simulate_glide import RATE, WAYS, phase


def frozen_measure(live, hums, playing):
    """Keep the original commands throughout the full test."""
    return live_module.measure(live._play_each, live.rig, hums, playing, live.args.max_anti_amplitude,
                               settle=max(speaker_test.SETTLE_SEC, live.delay_sec + live_module.SETTLE_SPARE_SEC))


def score(live, setting, drift: float, swing: float) -> tuple[list[float], list[float]]:
    """Score the 120 Hz band and full output in four-second windows."""
    band_db, full_db = [], []
    for end in (16, 31, 46):
        samples = np.arange((end - 4) * RATE, end * RATE)
        own = sum(gain * live.rig.played[samples - late, speaker] for speaker, gain, late in live.rig.ways())
        wanted = -np.real(setting * 0.0028 * np.exp(1j * phase(samples, drift, swing)))
        residual = 0.7 * own - wanted
        full_db.append(round(float(10 * np.log10(np.mean(residual ** 2) / np.mean(wanted ** 2))), 2))
        frequencies = np.fft.rfftfreq(samples.size, 1 / RATE)
        band = (frequencies >= 110) & (frequencies <= 130)
        power = np.sum(abs(np.fft.rfft(residual)[band]) ** 2)
        reference = np.sum(abs(np.fft.rfft(wanted)[band]) ** 2)
        band_db.append(round(float(10 * np.log10(power / reference)), 2))
    return band_db, full_db


def replay(drift: float, swing: float, frozen: bool) -> dict:
    """Run the same two-tone scene with either tracking path."""
    made_up_mac.WAYS = rehearse_live.WAYS = WAYS
    live = rehearse_live.made_up({}, dead_hz=None)

    def room(samples):
        t = samples / RATE
        extra = 0.00015 * (t > 9) * np.cos(2 * np.pi * 93 * t)
        return 0.0028 * np.cos(phase(samples, drift, swing)) + extra

    live.rig.other = room
    left, right = (live.rig.path(120.0) * part / 1.5 for part in (0.8, 0.7))
    both = left + right
    setting = predicted_knob(rehearse_live.MODEL, 120.0) * rehearse_live.EARS_DIFFER
    live.app.recall = lambda hz: (setting, setting)
    live.known = lambda hz: ((left / both, right / both), abs(both)) if abs(hz - 120) < 1 else None
    original = live_module.measure
    tests = []

    def record(play, rig, hums, playing, largest, **kwargs):
        began = rig.mac.heard_samples
        found = original(play, rig, hums, playing, largest, **kwargs)
        tests.append((round(began / RATE, 2), round(rig.mac.heard_samples / RATE, 2),
                      [item.rounds for item in found]))
        return found

    tracking = patch.object(Live, "_measure_following", frozen_measure) if frozen else nullcontext()
    with (tracking, patch.object(live_module, "measure", record),
          patch.object(speaker_test, "_judge_quickly", lambda *args: None),
          patch.object(speaker_test, "ROUNDS_MOST", 2)):
        while live.rig.mac.heard_samples < 50 * RATE and not live.stopped:
            live.step()
    if live.stopped:
        return {"stopped": True, "tests": tests}
    band, full = score(live, setting, drift, swing)
    return {"band_db": band, "full_db": full, "tests": tests, "stopped": False}


def main():
    for label, drift, swing in (("steady", 0, 0), ("glide", 0.2, 0), ("swing", 0.2, 90)):
        for frozen in (True, False):
            print(label, "control" if frozen else "production", replay(drift, swing, frozen), flush=True)


if __name__ == "__main__":
    main()
