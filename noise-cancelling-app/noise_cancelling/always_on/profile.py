"""What to play against a hum before anything is measured at the ears. Start at `predicted_knob`.

The setting is the per-model profile's (`solve/start_guess.py`). Above `HIGHEST_HZ` nothing is played: always on,
with nobody asked whether it is quieter, a guess has to be surer than for the by-ear way. Up to
`MEASURED_HZ` a hum is played only where a setting measured beside the head was kept for it (`saved.py`).
"""

from __future__ import annotations

from noise_cancelling.solve.start_guess import start_guess

LOWEST_HZ, HIGHEST_HZ = 90.0, 160.0
MEASURED_HZ = 300.0  # above this one measurement holds for under 13 cm of head movement (docs/experiments/lessons.md)


def predicted_knob(model: str, hz: float) -> complex | None:
    """The anti-tone, as a factor on the command that would cancel `hz` at the MacBook microphone."""
    if not LOWEST_HZ <= hz <= HIGHEST_HZ:
        return None
    return start_guess(hz, model)
