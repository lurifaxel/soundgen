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
# how fast the tone turns; the last one, later on, pins it down. Each speaker plays twice, the
# second time a quarter turn on (1j): a bad window shows, and so does a microphone or speaker
# whose gain depends on the level, which would answer the two differently.
# The MacBook alone can switch quickly, so each of its test windows sits between two silent ones.


def only(speaker: int, speakers: int, command: complex = 1) -> tuple:
    """One speaker playing `command`, the others silent. A speaker of -1 is none."""
    return tuple(command if i == speaker else 0 for i in range(speakers))


def turns(speakers: int = 2) -> tuple:
    silent = only(-1, speakers)
    return (silent, silent, *(only(i, speakers, c) for c in (1, 1j) for i in range(speakers)), silent)


def reference_turns(speakers: int = 2) -> tuple:
    silent = only(-1, speakers)
    return tuple(turn for i in range(speakers) for turn in (silent, only(i, speakers))) * 3 + (silent,)


TURNS = turns()
REFERENCE_TURNS = reference_turns()
# An ear with less noise than this share of the louder ear's counts no more than one with this share.
QUIET_EAR = 0.3


@dataclass
class Readings:
    """Several windows heard by one microphone while the speakers took turns."""

    times: np.ndarray  # middle of each window, seconds on the Mac
    heard: np.ndarray  # what the microphone heard in each
    commands: np.ndarray  # one row per window: what the left and right speaker were told


@dataclass
class Reference:
    """The speakers as the MacBook microphone hears them, and how fast the tone turns there."""

    paths: np.ndarray  # left, right (, extra)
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
    levelling: float = 0.0  # share of a level change the phone's gain seems to undo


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


def clock_drift(phone: Readings, mac: np.ndarray, reference: Reference) -> float:
    """How fast the phone's clock turns against the Mac's at this tone, in rad/s."""
    return _drift(phone, reference.noise(mac, phone.commands))


def measure_ear(phone: Readings, mac: np.ndarray, reference: Reference, clocks: float | None = None) -> EarResponse:
    """Learn one ear. `mac` is what the MacBook microphone heard in the same windows.

    Give `clocks` to use a drift between the clocks that was found on a stronger tone.
    """
    each = reference.noise(mac, phone.commands)
    between = _between_silences(phone, each, reference.drift)
    fits = [_fit_ear(phone, noise, clocks) for noise in (each, between)]
    return min(fits, key=lambda fit: fit.misfit)


def _between_silences(phone: Readings, noise: np.ndarray, drift: float) -> np.ndarray:
    """The noise at the Mac read from the silent windows only, and carried across the others.

    Loud test tones leave more behind than they should when taken away, if the speakers' paths are a
    little off. Silent windows have nothing to take away, but miss what the noise did in between.
    """
    silent = ~np.any(phone.commands != 0, axis=1)
    turn = np.exp(1j * drift * phone.times)
    return np.interp(phone.times, phone.times[silent], (noise / turn)[silent]) * turn


def _fit_ear(phone: Readings, noise: np.ndarray, clocks: float | None) -> EarResponse:
    clocks = _drift(phone, noise) if clocks is None else clocks
    columns = np.column_stack([noise, phone.commands]) * np.exp(1j * clocks * phone.times)[:, None]
    solved = np.linalg.lstsq(columns, phone.heard, rcond=None)[0]
    silent = ~np.any(phone.commands != 0, axis=1)
    return EarResponse(solved[0], solved[1:], _misfit(phone, columns, solved), np.abs(noise[silent]),
                       _levelling(phone, columns, solved))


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


def _levelling(readings: Readings, columns: np.ndarray, solved: np.ndarray) -> float:
    """The share of each level change that the microphone's gain seems to undo, 0 for a fixed gain.

    A gain that falls as the level rises shrinks whatever a test tone adds along the noise, and not
    what it adds across it. To first order that puts a mirror image of each speaker's sound, turned
    by twice the noise's phase, next to it: `bend` times, with `bend` = -share / (2 - share).
    A quarter turn of the command turns the image the other way, which sets it apart from the path.
    """
    paths, bend = solved[1:], 0.0
    noise = columns[:, 0] * solved[0]
    twice = (noise / np.maximum(np.abs(noise), 1e-12)) ** 2
    for _ in range(3):  # the image depends on the paths it helps to find
        image = twice * np.conj(columns[:, 1:] @ paths)
        real = np.block([[columns.real, -columns.imag], [columns.imag, columns.real]])
        real = np.column_stack([real, np.concatenate([image.real, image.imag])])
        found = np.linalg.lstsq(real, np.concatenate([readings.heard.real, readings.heard.imag]), rcond=None)[0]
        count = columns.shape[1]  # real parts of the noise and each path, then imaginary parts, then `bend`
        paths, bend = found[1:count] + 1j * found[count + 1:2 * count], float(found[-1])
    return -2.0 * bend / (1.0 - bend) if bend < 0.5 else -2.0


def aim(ears: list[EarResponse], noise: complex, limit: float, caution: float = 0.0) -> np.ndarray:
    """What each speaker should play per unit of noise at the MacBook microphone.

    `noise` is its present level, which decides how close the speakers come to `limit`. Speakers held at
    it cannot quiet both ears fully; each ear then counts by how much quieter it gets, not by how loud its
    noise is, so that the quieter ear is not given up for the louder one. Without that limit this changes
    nothing.

    Two speakers can quiet two ears exactly only by playing hard against each other when both reach the ears
    much alike, as at low tones, and then a small error in a path is a large one at the ear. `caution` counts
    each speaker's output as noise left over: this share of the paths' own power.
    """
    paths = np.array([ear.paths for ear in ears])
    at_ears = np.array([ear.noise for ear in ears]) * noise
    weights = 1.0 / np.maximum(np.abs(at_ears), QUIET_EAR * np.abs(at_ears).max() + 1e-30)
    paths, at_ears = paths * weights[:, None], at_ears * weights
    if caution:
        power = float(np.mean(np.sum(np.abs(paths) ** 2, axis=0)))
        paths = np.vstack([paths, np.sqrt(caution * power) * np.eye(paths.shape[1])])
        at_ears = np.concatenate([at_ears, np.zeros(paths.shape[1])])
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
