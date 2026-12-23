"""Work out the noise at the ears from microphones somewhere else.

Each function returns a table: a row per ear and a column per microphone. Multiply it with
what the microphones hear, and out comes an estimate of what the ears hear.
"""

from __future__ import annotations

import numpy as np


def from_this_noise(at_microphones: np.ndarray, at_ears: np.ndarray) -> np.ndarray:
    """Learn from one earlier measurement, at the microphones and at the ears, of the same noise."""
    return np.outer(at_ears, at_microphones.conj()) / np.sum(np.abs(at_microphones) ** 2)


def from_many_noises(at_microphones: np.ndarray, at_ears: np.ndarray, doubt: float = 0.05) -> np.ndarray:
    """The table that is right on average over many example noises (one per column).

    `doubt` is the share of what the microphones hear that is treated as unreliable. It
    keeps two microphones that hear nearly the same from being played against each other.
    """
    together = at_microphones @ at_microphones.conj().T
    unsure = doubt**2 * np.trace(together).real / len(together) * np.eye(len(together))
    return at_ears @ at_microphones.conj().T @ np.linalg.inv(together + unsure)
