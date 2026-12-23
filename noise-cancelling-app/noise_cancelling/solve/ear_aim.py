"""Aim the anti-tone at the ears, from a measurement taken at each ear once.

The MacBook's own microphone listens all the time. It does not move and shares a clock with
the speakers, so it tells what the noise is doing at any moment. The phone visits each ear:
it hears the noise (twice), then each speaker too, twice over, then the noise again.
That shows how the noise and each speaker sound at that ear. From then on the MacBook
microphone alone is enough, for a noise that stays where it is.

All levels and phases are complex numbers at one tone. Commands and the MacBook microphone
are on the Mac's clock. The phone's clock turns slowly against it.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from noise_cancelling.room.speaker import best_commands

# Which speakers play in each window of a measurement. Two silent windows side by side show
# how fast the tone turns; the last one, later on, pins it down.
TURNS = ((0, 0), (0, 0), (1, 0), (0, 1), (1, 0), (0, 1), (0, 0))  # each speaker twice, so a bad window shows
# The MacBook alone can switch quickly, so each of its test windows sits between two silent ones.
REFERENCE_TURNS = ((0, 0), (1, 0), (0, 0), (0, 1)) * 3 + ((0, 0),)


@dataclass
class Readings:
    """Several windows heard by one microphone while the speakers took turns."""

    times: np.ndarray  # middle of each window, seconds on the Mac
    heard: np.ndarray  # what the microphone heard in each
    commands: np.ndarray  # one row per window: what the left and right speaker were told


@dataclass
class Reference:
    """The speakers as the MacBook microphone hears them, and how fast the tone turns there."""

    paths: np.ndarray  # left, right
    drift: float  # rad/s

    def noise(self, heard: np.ndarray, commands: np.ndarray) -> np.ndarray:
        """The noise alone: what was heard, less our own speakers."""
        return heard - commands @ self.paths


@dataclass
class EarResponse:
    noise: complex  # noise at the ear, per unit of noise at the MacBook microphone
    paths: np.ndarray  # left and right speaker to the ear
    misfit: float = 0.0  # what the readings leave unexplained, as a share of what the test tones added
    at_mac: np.ndarray = field(default_factory=lambda: np.ones(1))  # the noise's level there, speakers silent


def measure_reference(readings: Readings) -> Reference:
    """Learn the speakers at the MacBook microphone, while the noise plays on.

    The noise under each test tone is read off the silent windows just before and after it,
    so a noise whose pitch wanders does little harm.
    """
    drift = _drift(readings, np.ones(len(readings.times)))
    silent = ~np.any(readings.commands != 0, axis=1)
    turn = np.exp(1j * drift * readings.times)
    noise = np.interp(readings.times, readings.times[silent], (readings.heard / turn)[silent]) * turn
    played = readings.heard - noise
    paths = np.linalg.lstsq(readings.commands[~silent], played[~silent], rcond=None)[0]
    return Reference(paths, drift)


def measure_ear(phone: Readings, mac: np.ndarray, reference: Reference) -> EarResponse:
    """Learn one ear. `mac` is what the MacBook microphone heard in the same windows."""
    noise = reference.noise(mac, phone.commands)
    clocks = _drift(phone, noise)
    columns = np.column_stack([noise, phone.commands]) * np.exp(1j * clocks * phone.times)[:, None]
    solved = np.linalg.lstsq(columns, phone.heard, rcond=None)[0]
    silent = ~np.any(phone.commands != 0, axis=1)
    return EarResponse(solved[0], solved[1:], _misfit(phone, columns, solved), np.abs(noise[silent]))


def level_spread(ears: list[EarResponse]) -> float:
    """How much the noise at the MacBook microphone rose and fell while one tone was calibrated.

    One steady source keeps its level. A second source of the same tone, at its own pitch,
    adds to it and takes from it in turn.
    """
    levels = np.concatenate([ear.at_mac for ear in ears])
    return float((levels.max() - levels.min()) / max(levels.mean(), 1e-12))


def _misfit(readings: Readings, columns: np.ndarray, solved: np.ndarray) -> float:
    """A bumped or noisy reading does not agree with the others, and this shows how much."""
    spare = len(readings.times) - columns.shape[1] - 1  # one more unknown: the drift between clocks
    left = np.linalg.norm(readings.heard - columns @ solved) / np.sqrt(max(spare, 1))
    played = np.any(readings.commands != 0, axis=1)
    added = np.linalg.norm(readings.commands[played] @ solved[1:]) / np.sqrt(max(int(played.sum()), 1))
    return float(left / max(added, 1e-12))


def aim(ears: list[EarResponse], noise: complex, limit: float) -> np.ndarray:
    """What each speaker should play per unit of noise at the MacBook microphone.

    `noise` is its present level, which decides how close the speakers come to `limit`.
    """
    paths = np.array([ear.paths for ear in ears])
    at_ears = np.array([ear.noise for ear in ears]) * noise
    return best_commands(paths, at_ears, limit) / noise


def _drift(readings: Readings, expected: np.ndarray) -> float:
    """How fast what is heard turns against what is expected, from the windows with our speakers silent."""
    silent = ~np.any(readings.commands != 0, axis=1)
    if silent.sum() < 2:
        raise ValueError("needs at least two windows with both speakers silent")
    times = readings.times[silent]
    turned = readings.heard[silent] / expected[silent]
    # The closest pair gives a rough rate without losing whole turns. The rest refine it.
    first = int(np.argmin(np.diff(times)))
    rough = np.angle(turned[first + 1] / turned[first]) / (times[first + 1] - times[first])
    left = np.unwrap(np.angle(turned * np.exp(-1j * rough * times)))
    return float(rough + np.polyfit(times, left, 1)[0])
