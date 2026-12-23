"""How loud each MacBook speaker can play, relative to the noise.

The shape over frequency comes from the rig on 2026-12-22 (`runs/quiet/20261222-204901` and
`20261222-185851`): about even from 130 Hz up, and 9 dB less at 100 Hz, where the loud hum
found the limit. Below 100 Hz only the response to a quiet tone was measured, so the limit
there is a guess: that response, less the 6 dB that 100 Hz lost when played loud.
"""

from __future__ import annotations

import numpy as np

LIMIT_HZ = (67.0, 80.0, 100.0, 130.0)
LIMIT_DB = (-24.0, -14.0, -9.0, 0.0)


def loudest_command(frequency_hz: float, headroom_db: float) -> float:
    """The largest command for one speaker.

    Commands are scaled so that 1 on both speakers is as loud as the noise at the head,
    in an open space. `headroom_db` is how much louder than that they can go above 130 Hz.
    """
    bass_loss = float(np.interp(np.log(frequency_hz), np.log(LIMIT_HZ), LIMIT_DB))
    return 10.0 ** ((headroom_db + bass_loss) / 20.0)


def best_commands(paths: np.ndarray, noise: np.ndarray, limit: float) -> np.ndarray:
    """What each speaker should play to leave the least noise, within its limit.

    `paths` has a row per place to be quiet and a column per speaker.
    """
    commands = _least_squares(paths, noise, 0.0)
    if np.abs(commands).max() <= limit:
        return commands
    # Asking for less output leaves more noise, so find the least restraint that fits.
    low, high = 0.0, np.linalg.norm(paths) ** 2
    while np.abs(_least_squares(paths, noise, high)).max() > limit:
        high *= 4.0
    for _ in range(40):
        middle = (low + high) / 2.0
        too_loud = np.abs(_least_squares(paths, noise, middle)).max() > limit
        low, high = (middle, high) if too_loud else (low, middle)
    return _least_squares(paths, noise, high)


def _least_squares(paths: np.ndarray, noise: np.ndarray, restraint: float) -> np.ndarray:
    if restraint == 0.0:
        return -np.linalg.lstsq(paths, noise, rcond=None)[0]
    turned = paths.conj().T
    return -np.linalg.solve(turned @ paths + restraint * np.eye(paths.shape[1]), turned @ noise)
