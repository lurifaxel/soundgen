"""Bound a local 93 Hz secondary surrogate around the full speaker test.

This never opens an audio device or contacts Steep. It compares a primary-only control
with the same drifting primary plus a measured-scale secondary, then stops at 48 seconds.
Run with ``OPENBLAS_NUM_THREADS=1 python -m scripts.simulate_local_secondary_validation``.
"""

import argparse
from unittest.mock import patch

import numpy as np

from noise_cancelling.always_on import speaker_test
from scripts.simulate_glide import RATE, phase
from scripts.simulate_glide_full_test import (
    make_live,
    observe_tests,
    primary_change,
)

PRIMARY_PEAK = 0.0028
SECONDARY_PEAK = 0.000175
SECONDARY_ONSET = 13.0
SECONDARY_RAMP = 1.0
LIMIT_SEC = 48.0
WINDOWS = ((12, 16), (29, 42), (42, 46))


def secondary_envelope(t: np.ndarray) -> np.ndarray:
    """Fade the auxiliary in over one second without a click."""
    progress = np.clip((t - SECONDARY_ONSET) / SECONDARY_RAMP, 0, 1)
    return 0.5 - 0.5 * np.cos(np.pi * progress)


def replay(drift: float, with_secondary: bool, secondary_hz: float) -> dict:
    """Run one bounded controller replay and return timing and window evidence."""
    live = make_live(drift, with_secondary, True)
    intervals = observe_tests(live)

    def room(samples: np.ndarray) -> np.ndarray:
        t = samples / RATE
        primary = PRIMARY_PEAK * np.cos(phase(samples, drift, 0))
        extra = 0.0
        if with_secondary:
            extra = SECONDARY_PEAK * secondary_envelope(t) * np.cos(2 * np.pi * secondary_hz * t)
        return primary + extra

    live.rig.other = room
    with patch.object(speaker_test, "_judge_quickly", lambda *args: None):
        # A controller step advances about one second. Stop before the guard so the
        # final step cannot cross the 48-second limit.
        while live.rig.mac.heard_samples / RATE < LIMIT_SEC - 1.5 and not live.stopped:
            live.step()
    heard = live.rig.mac.heard_samples / RATE
    if heard > LIMIT_SEC or live.stopped:
        raise RuntimeError(f"unsafe stop state: heard={heard:.2f}, stopped={live.stopped}")
    changes = {
        f"{start}-{end}": round(primary_change(live, drift, start, end), 2)
        for start, end in WINDOWS
    }
    return {
        "secondary": with_secondary,
        "ratio": round(SECONDARY_PEAK / PRIMARY_PEAK, 6),
        "intervals": intervals,
        "change_db": changes,
        "stopped": bool(live.stopped),
        "heard_sec": round(heard, 2),
    }


def main() -> None:
    """Print the control and local-secondary replay evidence."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--secondary-hz", type=float, choices=(93, 107), default=93)
    args = parser.parse_args()
    print(
        f"secondary={args.secondary_hz:.0f}Hz peak={SECONDARY_PEAK:.6f}FS "
        f"ratio={SECONDARY_PEAK / PRIMARY_PEAK:.6f} onset={SECONDARY_ONSET:.1f}s "
        f"limit={LIMIT_SEC:.1f}s",
        flush=True,
    )
    for label, drift, with_secondary in (
        ("steady-control", 0.0, False),
        ("glide-control", 0.2, False),
        ("glide-secondary", 0.2, True),
    ):
        print(label, replay(drift, with_secondary, args.secondary_hz), flush=True)


if __name__ == "__main__":
    main()
