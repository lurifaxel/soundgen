"""Sound around a listener's head, taken as a hard ball with an ear on each side.

`pressure` gives the sound of small speakers at any point on or outside the ball. It is
the textbook series for a rigid sphere: the sound without the head, plus what bounces off.
Levels and phases are complex numbers for a wave turning as exp(+i w t).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.special import eval_legendre, spherical_jn, spherical_yn

SPEED_OF_SOUND = 343.0  # m/s
HEAD_RADIUS = 0.0875  # m


@dataclass(frozen=True)
class Head:
    """Axes: x to the listener's right, y towards the screen, z up. Metres."""

    center: tuple[float, float, float]
    turn_deg: float = 0.0  # positive turns the nose to the left

    def ears(self) -> np.ndarray:
        """Left ear, then right ear."""
        turn = math.radians(self.turn_deg)
        right = HEAD_RADIUS * np.array([math.cos(turn), math.sin(turn), 0.0])
        return np.array([-right, right]) + np.asarray(self.center)


def pressure(sources: np.ndarray, points: np.ndarray, head: Head, frequency_hz: float) -> np.ndarray:
    """Sound at each point (rows) from each unit-strength source (columns)."""
    k = 2.0 * math.pi * frequency_hz / SPEED_OF_SOUND
    from_head = np.atleast_2d(sources) - np.asarray(head.center)
    to_point = np.atleast_2d(points) - np.asarray(head.center)
    return _direct(from_head, to_point, k) + _bounced(from_head, to_point, k)


def _direct(sources: np.ndarray, points: np.ndarray, k: float) -> np.ndarray:
    distance = np.linalg.norm(points[:, None, :] - sources[None, :, :], axis=2)
    return np.exp(-1j * k * distance) / (4.0 * math.pi * distance)


def _bounced(sources: np.ndarray, points: np.ndarray, k: float) -> np.ndarray:
    source_range = np.linalg.norm(sources, axis=1)
    point_range = np.linalg.norm(points, axis=1)
    if min(source_range.min(), point_range.min()) < HEAD_RADIUS * (1.0 - 1e-9):
        raise ValueError("a speaker or microphone is inside the head")
    cosine = np.clip((points @ sources.T) / np.outer(point_range, source_range), -1.0, 1.0)
    total = np.zeros(cosine.shape, dtype=complex)
    for n in range(_terms_needed(k, source_range.min() * point_range.min())):
        strength = spherical_jn(n, k * HEAD_RADIUS, True) / _outgoing(n, k * HEAD_RADIUS, True)
        spread = np.outer(_outgoing(n, k * point_range), _outgoing(n, k * source_range))
        total += (2 * n + 1) * strength * spread * eval_legendre(n, cosine)
    return 1j * k / (4.0 * math.pi) * total


def _terms_needed(k: float, nearness: float) -> int:
    """Terms shrink by a fixed ratio, slowly when both speaker and microphone touch the head."""
    ratio = min(HEAD_RADIUS**2 / nearness, 0.75)
    return 4 + int(2.0 * k * HEAD_RADIUS) + math.ceil(math.log(1e-6) / math.log(ratio))


def _outgoing(n: int, x, derivative: bool = False):
    return spherical_jn(n, x, derivative) - 1j * spherical_yn(n, x, derivative)
