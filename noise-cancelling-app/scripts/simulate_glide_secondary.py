"""Compare steady and drifting primary tones with and without a later 93 Hz tone.

Run with OPENBLAS_NUM_THREADS=1 python -m scripts.simulate_glide_secondary.
The listening score uses the existing glide replay's modeled ear target.
"""

import numpy as np

from scripts.simulate_glide import RATE, phase
from scripts.simulate_glide_guard import make_live

PRIMARY = 0.0028
SECONDARY = 0.0002
WINDOWS = ((12, 16), (27, 31), (42, 46))


def primary_change(live, setting: complex, drift: float, start: int, end: int) -> float:
    """Measure the modeled listening-point change used by the glide replay."""
    samples = np.arange(start * RATE, end * RATE, 12)
    own = sum(gain * live.rig.played[samples - late, speaker]
              for speaker, gain, late in live.rig.ways())
    wanted = -np.real(setting * PRIMARY * np.exp(1j * phase(samples, drift, 0)))
    return float(10 * np.log10(np.mean((0.7 * own - wanted) ** 2) / np.mean(wanted**2)))


def replay(drift: float, secondary: bool) -> dict:
    """Run the same controller with a controlled secondary source."""
    live, setting = make_live(drift, 0)

    def room(samples: np.ndarray) -> np.ndarray:
        t = samples / RATE
        wob = np.cos(2 * np.pi * 0.37 * t + 1) * np.cos(2 * np.pi * 120 * t + 2)
        extra = SECONDARY * np.minimum(1, np.maximum(0, t - 18)) if secondary else 0
        return PRIMARY * (np.cos(phase(samples, drift, 0)) + 0.02 * wob) + extra * np.cos(2 * np.pi * 93 * t)

    live.rig.other = room
    while live.rig.mac.heard_samples < 48 * RATE and not live.stopped:
        live.step()
    heard = live.rig.mac.heard_samples
    windows = {f"{a}-{b}": round(primary_change(live, setting, drift, a, b), 2)
               for a, b in WINDOWS if b * RATE <= heard}
    events = [(round(e["t"], 1), e["kind"], round(e.get("hz", 0), 2))
              for e in live.history if e["kind"] in ("tested", "probe refused", "path", "spoiled")]
    updates = []
    for event in live.history:
        if event["kind"] != "second":
            continue
        for tone in event["tones"]:
            if 115 < tone["hz"] < 125:
                command = tone["command"]
                updates.append((round(event["t"], 1), round(tone["hz"], 3),
                                round(abs(command), 4), round(float(tone["level"]), 6),
                                round(float(np.angle(command)), 3)))
    return {"change_db": windows, "stopped": live.stopped, "events": events,
            "primary_updates_33_38": [u for u in updates if 33 <= u[0] <= 38]}


def main() -> None:
    for label, drift in (("steady", 0), ("nominal", 0.2)):
        for secondary in (False, True):
            print(label, "secondary", secondary, replay(drift, secondary), flush=True)


if __name__ == "__main__":
    main()
