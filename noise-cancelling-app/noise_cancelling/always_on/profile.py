"""What to play against a hum before anything is measured at the ears. Start at `predicted_knob`.

The setting is the per-model profile's (`solve/start_guess.py`). By itself, with nobody asked whether it is
quieter, always-on plays a guess only from `LOWEST_HZ` to `HIGHEST_HZ`, where it has made both ears quieter. A hum
anywhere from `TRY_LOWEST_HZ` to `TRY_HIGHEST_HZ` is played where a setting was kept for it (`saved.py`) or the
listener asks for it (`decide.AlwaysOn.asked`), and is then the judge. Below, the speakers are too weak; above, the
quiet spot is a few centimetres wide (docs/experiments/2026-12-27_10-00_how_high_can_a_tone_go.md).
"""

from __future__ import annotations

from noise_cancelling.solve.start_guess import start_guess

LOWEST_HZ, HIGHEST_HZ = 90.0, 160.0
TRY_LOWEST_HZ, TRY_HIGHEST_HZ = 50.0, 1000.0


def predicted_knob(model: str, hz: float) -> complex | None:
    """The anti-tone, as a factor on the command that would cancel `hz` at the MacBook microphone."""
    if not LOWEST_HZ <= hz <= HIGHEST_HZ:
        return None
    return start_guess(hz, model)
