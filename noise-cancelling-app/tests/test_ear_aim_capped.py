"""With the speakers at their limit, the quieter ear still gets its share."""

from __future__ import annotations

import numpy as np

from noise_cancelling.solve.ear_aim import EarResponse, aim

PATHS = (np.array([1.0, 0.8], dtype=complex), np.array([0.8, 1.0], dtype=complex))


def _left_over(limit: float) -> np.ndarray:
    """What is left of the noise at each ear, as a share of it."""
    ears = [EarResponse(noise=1.0, paths=PATHS[0]), EarResponse(noise=-0.35, paths=PATHS[1])]
    commands = aim(ears, 1.0, limit)
    return np.array([abs(ear.noise + ear.paths @ commands) / abs(ear.noise) for ear in ears])


def test_capped_speakers_do_not_give_up_the_quieter_ear() -> None:
    assert _left_over(limit=100.0).max() < 1e-6
    # Weighing the ears by how loud their noise is would leave the right ear 2 dB louder here.
    left, right = _left_over(limit=1.0)
    assert left < 1.0 and right < 0.5
