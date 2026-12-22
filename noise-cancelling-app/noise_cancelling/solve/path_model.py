"""The anti speaker's path to the phone, measured once and reused for any tone.

The path is measured at a spread of frequencies with the player's oscillators referred
to one clock (`ToneSet.align`). A new tone's path is interpolated from those, so it
can be cancelled without probing. It holds only while neither the speaker nor the
phone moves, and while both audio streams keep running.
"""

from __future__ import annotations

import math

import numpy as np


def calibration_frequencies(low_hz: float = 70.0, high_hz: float = 650.0, step_hz: float = 10.0) -> list[float]:
    """An uneven grid, so that the delay in the path can be told apart from whole turns."""
    grid = np.arange(low_hz, high_hz + step_hz / 2, step_hz)
    return [float(f) for f in grid + np.random.default_rng(3).uniform(-3.0, 3.0, grid.size)]


class PathModel:
    def __init__(
        self,
        frequencies: list[float],
        paths: list[complex],
        times_sec: list[float],
        clock_drift: float,
        clock_id: str,
        max_delay_sec: float = 1.0,
    ) -> None:
        """`paths[i]` is microphone phasor per unit of command at `times_sec[i]`.

        `clock_drift` is how much faster the player runs than the phone, as a fraction.
        """
        order = np.argsort(frequencies)
        self.frequencies = np.asarray(frequencies, dtype=float)[order]
        self.drift = clock_drift
        self.clock_id = clock_id
        at_zero = np.asarray(paths)[order] * np.exp(
            -2j * math.pi * self.frequencies * clock_drift * np.asarray(times_sec)[order])
        # Take out the bulk delay; what is left changes slowly enough to interpolate.
        self.delay_sec, self.coherence = _bulk_delay(self.frequencies, at_zero, max_delay_sec)
        self.flat = at_zero * np.exp(2j * math.pi * self.frequencies * self.delay_sec)
        # A speaker delays low frequencies more than high ones, so phase is followed
        # from one measured frequency to the next.
        self.log_level = np.log(np.maximum(np.abs(self.flat), 1e-12))
        self.phase = np.unwrap(np.angle(self.flat))

    def path(self, frequency_hz: float, time_sec: float) -> complex | None:
        if not self.frequencies[0] <= frequency_hz <= self.frequencies[-1]:
            return None
        level = math.exp(np.interp(frequency_hz, self.frequencies, self.log_level))
        turn = float(np.interp(frequency_hz, self.frequencies, self.phase))
        turn += 2.0 * math.pi * frequency_hz * (self.drift * time_sec - self.delay_sec)
        return level * complex(math.cos(turn), math.sin(turn))

    def for_tone(self, nominal_hz: float):
        """The `known_path` of one controller, whose microphone phasors are at `nominal_hz`."""

        def known(time_sec: float, offset_rad_s: float, clock_id: str) -> complex | None:
            if clock_id != self.clock_id:
                return None
            path = self.path(nominal_hz + offset_rad_s / (2.0 * math.pi), time_sec)
            if path is None:
                return None
            turn = offset_rad_s * time_sec  # the anti-tone against the phone's nominal tone
            return path * complex(math.cos(turn), math.sin(turn))

        return known


def _bulk_delay(frequencies: np.ndarray, paths: np.ndarray, max_delay_sec: float) -> tuple[float, float]:
    """The single delay that best explains the phases, and how well it does (0 to 1)."""
    delays = np.arange(-max_delay_sec, max_delay_sec, 0.00005)
    unit = paths / np.maximum(np.abs(paths), 1e-12)
    fit = np.zeros(delays.size, dtype=complex)
    for f, value in zip(frequencies, unit, strict=False):
        fit += value * np.exp(2j * math.pi * f * delays)
    best = np.argmax(np.abs(fit))
    return float(delays[best]), float(np.abs(fit[best]) / len(frequencies))
