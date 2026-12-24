"""What to expect at each ear, and afterwards what limited it, said in plain sentences.

`expected_db` is what the calibration itself allows: the aim it chose, heard through the paths it
measured. It is a ceiling: errors in the readings and a head that moves only take away from it.
"""

from __future__ import annotations

import numpy as np

from noise_cancelling.solve.ear_aim import aim

MUCH = 20.0  # above this the calibration is not what limits an ear
GOAL_DB = 6.0


def expected_db(ears: list[list], noise: np.ndarray, limit: float) -> list[float]:
    """For each ear, how much quieter it gets if every reading was right, at most `MUCH`."""
    left = np.zeros(len(ears))
    before = np.zeros(len(ears))
    for tone, level in enumerate(noise):
        here = [ear[tone] for ear in ears]
        commands = aim(here, level, limit) * level
        for i, ear in enumerate(here):
            left[i] += abs(ear.noise * level + ear.paths @ commands) ** 2
            before[i] += abs(ear.noise * level) ** 2
    return [float(min(10.0 * np.log10(b / max(a, b * 1e-9)), MUCH)) for a, b in zip(left, before, strict=True)]


def outlook(expected: list[float]) -> str:
    said = ", ".join(f"{side} ear {_about(db)}" for side, db in zip(("left", "right"), expected, strict=True))
    text = f"If the readings are right, expect at most: {said}."
    if min(expected) < GOAL_DB:
        text += " The speakers are too weak against the noise at an ear to do better there."
    return text


def verdict(side: str, expected: float, measured: float) -> str:
    """Why the ear got what it got, as far as the run can tell."""
    if expected < GOAL_DB and measured > expected - GOAL_DB:
        return f"{side} ear: what limited it is the speakers, too weak against the noise at this ear."
    if measured > min(expected, MUCH) - GOAL_DB or measured >= 12.0:
        return f"{side} ear: about what the calibration allows."
    return (f"{side} ear: the speakers had room for {_about(expected)}, so something else limited it: rough "
            "readings at the ear, a head or phone that moved, or a noise that changed.")


def _about(db: float) -> str:
    return f"{MUCH:.0f} dB or more" if db >= MUCH else f"{db:.0f} dB"
