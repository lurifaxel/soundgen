"""Replay a gliding hum through the always-on controller without hardware.

Run with `python scripts/simulate_glide.py`. The gain is measured against the
saved setting at the simulated ears, using the same model as the glide test.
"""

import numpy as np

from noise_cancelling.always_on import made_up_mac, rehearse_live
from noise_cancelling.always_on.profile import predicted_knob

RATE = made_up_mac.SAMPLE_RATE
WAYS = ((0.8, 45_120), (0.7, 45_180))
SECONDS = 45


def phase(samples: np.ndarray, drift: float, swing: float) -> np.ndarray:
    """Phase in radians for a 120 Hz hum, with drift in Hz per minute."""
    t = samples / RATE
    base = 2 * np.pi * (120 * t + (t + 6) ** 2 * drift / 120)
    return base + np.radians(swing) * np.sin(2 * np.pi * t / 10)


def replay(drift: float, swing: float) -> tuple[float, float, int, bool]:
    """Return median and worst four-second changes after 14 seconds."""
    made_up_mac.WAYS = rehearse_live.WAYS = WAYS
    live = rehearse_live.made_up({}, dead_hz=None)

    def room(samples: np.ndarray) -> np.ndarray:
        wob = np.cos(2 * np.pi * 0.37 * samples / RATE + 1) * np.cos(2 * np.pi * 120 * samples / RATE + 2)
        return 0.0028 * (np.cos(phase(samples, drift, swing)) + 0.02 * wob)

    live.rig.other = room
    left, right = (live.rig.path(120.0) * part / 1.5 for part in (0.8, 0.7))
    both = left + right
    setting = predicted_knob(rehearse_live.MODEL, 120.0) * rehearse_live.EARS_DIFFER
    live.app.recall = lambda hz: (setting, setting)
    live.known = lambda hz: ((left / both, right / both), abs(both))
    while live.rig.mac.heard_samples < SECONDS * RATE and not live.stopped:
        live.step()

    heard = live.rig.mac.heard_samples
    changes = []
    for end in range(18, SECONDS + 1, 4):
        start = (end - 4) * RATE
        if end * RATE > heard:
            break
        samples = np.arange(start, end * RATE)
        own = sum(gain * live.rig.played[samples - late, speaker] for speaker, gain, late in live.rig.ways())
        wanted = -np.real(setting * 0.0028 * np.exp(1j * phase(samples, drift, swing)))
        ratio = np.mean((0.7 * own - wanted) ** 2) / np.mean(wanted ** 2)
        changes.append(10 * np.log10(ratio))
    paths = sum(e["kind"] == "path" for e in live.history)
    return float(np.median(changes)), float(np.max(changes)), paths, bool(live.stopped)


def main() -> None:
    for label, drift, swing in (("nominal", 0.2, 0), ("fast", 0.6, 0), ("swing", 0.2, 90)):
        median, worst, paths, stopped = replay(drift, swing)
        print(f"{label}: median {median:.1f} dB, worst {worst:.1f} dB, "
              f"path updates {paths}, stopped {stopped}", flush=True)


if __name__ == "__main__":
    main()
