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
MAX_ROUNDS = 5000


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
    free = -np.linalg.lstsq(paths, noise, rcond=None)[0]
    if np.abs(free).max() <= limit:
        return free
    # Improve one speaker at a time with the others held. Each step is exact and each
    # speaker has its own limit, so this ends at the best there is.
    overlap = (paths.conj().T @ paths).tolist()
    wanted = (-paths.conj().T @ noise).tolist()
    commands = [0j] * len(wanted)
    for _ in range(MAX_ROUNDS):
        before = list(commands)
        for i, row in enumerate(overlap):
            others = sum(row[j] * c for j, c in enumerate(commands) if j != i)
            command = (wanted[i] - others) / row[i].real
            commands[i] = command * min(1.0, limit / max(abs(command), 1e-12))
        if max(abs(c - b) for c, b in zip(commands, before, strict=True)) < 1e-7 * limit:
            break
    return np.array(commands)
