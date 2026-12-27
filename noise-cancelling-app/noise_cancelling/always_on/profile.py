"""What to play against a hum before anything is measured at the ears. Start at `predicted_knob`.

A stand-in until the per-model profiles of "Minimize the calibration users need" exist: the one setting that
has been good at axel's desk, 5 dB stronger and 40 degrees later than what cancels at the MacBook microphone
(`solve/by_ear_slide.py`). Above `HIGHEST_HZ` there is no prediction, so nothing is played.
"""

from __future__ import annotations

import cmath
import math

from noise_cancelling.solve.by_ear_slide import START_DB, START_DEG

LOWEST_HZ, HIGHEST_HZ = 90.0, 160.0


def predicted_knob(model: str, hz: float) -> complex | None:
    """The anti-tone, as a factor on the command that would cancel `hz` at the MacBook microphone."""
    if not LOWEST_HZ <= hz <= HIGHEST_HZ:
        return None
    return cmath.rect(10.0 ** (START_DB / 20.0), math.radians(START_DEG))
