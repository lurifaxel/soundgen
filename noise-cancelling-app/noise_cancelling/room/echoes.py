"""Echoes from the walls of a box-shaped room, as mirror images of each source.

An echo arrives as if from a copy of the source behind the wall, weaker by what the wall
absorbs. Walls absorb the same at every frequency here, which real walls do not. Echoes after `max_bounces`
are left out. That shifts single results, but not the averages over many rooms.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from noise_cancelling.room.head import Head, pressure


@dataclass(frozen=True)
class Room:
    size: tuple[float, float, float] = (4.0, 3.5, 2.5)  # metres; one corner is at 0, 0, 0
    echo_time_sec: float = 0.4  # time for an echo to fade by 60 dB; 0 for no echoes
    max_bounces: int = 14

    def reflection(self) -> float:
        """Fraction of a wave's height each wall sends back (Sabine's formula)."""
        if self.echo_time_sec <= 0.0:
            return 0.0
        x, y, z = self.size
        absorbed = 0.161 * x * y * z / (self.echo_time_sec * 2.0 * (x * y + y * z + z * x))
        if absorbed > 1.0:
            raise ValueError("this room cannot be that dead: use echo_time_sec=0")
        return math.sqrt(1.0 - absorbed)


def sound_at(sources: np.ndarray, points: np.ndarray, head: Head, room: Room, frequency_hz: float) -> np.ndarray:
    """Sound at each point (rows) from each source (columns), echoes included."""
    columns = []
    for source in np.atleast_2d(sources):
        images, strengths = mirror_images(source, room)
        heard = pressure(images[:1], points, head, frequency_hz) @ strengths[:1]
        if len(images) > 1:  # on their own, as distant sources are quicker to work out
            heard = heard + pressure(images[1:], points, head, frequency_hz) @ strengths[1:]
        columns.append(heard)
    return np.stack(columns, axis=1)


def mirror_images(source: np.ndarray, room: Room) -> tuple[np.ndarray, np.ndarray]:
    """Where the copies of a source are, and how strong each is. The source itself is first."""
    reflection = room.reflection()
    if reflection == 0.0:
        return np.asarray(source, dtype=float)[None, :], np.ones(1)
    reach = np.arange(-room.max_bounces, room.max_bounces + 1)
    # Along one wall pair, copy m sits in the m-th mirrored room and has bounced |m| times.
    axes = [np.where(reach % 2 == 0, reach * size + x, (reach + 1) * size - x)
            for x, size in zip(source, room.size, strict=True)]
    grid = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1).reshape(-1, 3)
    bounces = np.abs(np.stack(np.meshgrid(reach, reach, reach, indexing="ij"), axis=-1)).sum(axis=-1).ravel()
    order = np.argsort(bounces, kind="stable")
    order = order[bounces[order] <= room.max_bounces]
    return grid[order], reflection ** bounces[order]
