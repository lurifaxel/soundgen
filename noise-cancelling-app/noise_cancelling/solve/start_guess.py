"""The setting to try before anything is known about the ears: how loud and how late, per pitch. See `start_guess`.

`start_guess(frequency_hz, model)` gives the factor to multiply the setting that cancels at the MacBook microphone
with, to get the likely best setting at the ears of someone sitting at it. It depends on where the speakers and the
microphone sit, so it is kept per Mac model in `mac_profiles.json`, with a general entry for any other. A profile is
points of [Hz, dB, degrees]; between them both are interpolated over log pitch, and outside them the nearest holds.

The entry for MacBookPro18,3 is from one such Mac at one desk, and is the general one too. `how_sure` says how far to
believe it at a pitch (`docs/experiments/2026-12-27_18-10_start_guess_by_pitch_and_model.md`).
"""

from __future__ import annotations

import cmath
import json
import math
import subprocess
import sys
from functools import cache
from pathlib import Path

import numpy as np

PROFILES = Path(__file__).with_name("mac_profiles.json")
GENERAL = "general"
GOOD_UP_TO_HZ, ROUGH_UP_TO_HZ = 160.0, 260.0


@cache
def mac_model() -> str:
    """This Mac's model identifier, such as "Mac14,7", or "" elsewhere."""
    if sys.platform != "darwin":
        return ""
    try:
        return subprocess.run(["sysctl", "-n", "hw.model"], capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


@cache
def _profiles() -> dict:
    return json.loads(PROFILES.read_text(encoding="utf-8"))


def profile(model: str | None = None) -> str:
    """The name of the entry used for this model."""
    model = mac_model() if model is None else model
    return model if model in _profiles() else GENERAL


def start_guess(frequency_hz: float, model: str | None = None) -> complex:
    """Against the setting that cancels at the MacBook microphone."""
    hz, db, deg = np.array(sorted(_profiles()[profile(model)]), dtype=float).T
    at = math.log(frequency_hz)
    level, turn = np.interp(at, np.log(hz), db), np.interp(at, np.log(hz), deg)
    return cmath.rect(10.0 ** (float(level) / 20.0), math.radians(float(turn)))


def how_sure(frequency_hz: float) -> str:
    """"good": made both ears quieter in nine of ten saved measurements. "rough": only five, which disagree on the
    timing by 45 degrees at 200 Hz. "none": the best setting differs from place to place by half a turn."""
    if frequency_hz <= GOOD_UP_TO_HZ:
        return "good"
    return "rough" if frequency_hz <= ROUGH_UP_TO_HZ else "none"
