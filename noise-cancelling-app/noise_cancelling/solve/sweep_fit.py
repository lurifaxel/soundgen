"""The sound around an ear, from readings of a phone moved slowly beside it. Start at `fit_sweep`.

Each reading has the place of the phone's microphone from the ear, as the camera saw it. The noise at
the phone (per unit of noise at the MacBook microphone) and each speaker's path to it are each taken to
change in a straight line in space, which holds over a hand's width for tones a metre and more long.

The camera can be centimetres off in the same way every time (the marker's size, where the microphone
sits, how deep the face is). So the first readings are taken with the phone at the ear, and where the
camera put it then is what counts as the ear.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize_scalar

from noise_cancelling.solve.ear_aim import EarResponse

SLOPE_PER_M = 3.0  # how fast a level can plausibly change, as a share of itself: holds slopes down
CLOCK_RAD_S = 0.3  # how fast the phone's clock can turn against the Mac's at these tones
# The head positions the fit is read at: either side, towards the screen, and further back, as one leans.
ENOUGH_M, ENOUGH_MISFIT, ENOUGH_CHANGE = (0.06, 0.1), 0.2, 0.12  # sideways and forward, unexplained, changed
PLACES_M = ((0, 0, 0), (-0.15, 0, 0), (0.15, 0, 0), (0, -0.15, 0), (0, 0.12, 0))


@dataclass(frozen=True)
class Swept:
    """One ear's readings, one row each."""

    times: np.ndarray  # seconds on the Mac
    heard: np.ndarray  # phone, readings by tones
    noise: np.ndarray  # MacBook microphone without the speakers, readings by tones
    commands: np.ndarray  # readings by tones by speakers
    places: np.ndarray  # microphone from the ear, readings by 3, metres
    at_ear: int  # the first so many were taken with the phone at the ear

    def ear(self) -> np.ndarray:
        """Where the camera puts the microphone when it is at the ear."""
        return np.median(self.places[: self.at_ear], axis=0)


def fit_sweep(swept: Swept, offset: np.ndarray) -> list[EarResponse]:
    """What the ear hears, for each tone, with the head `offset` metres from where it was.

    The straight line is read where asked, also inwards of where an ear was, where the phone could not go:
    `head_offsets` keeps what is asked near the sweep, and what blends these expects one straight line.
    """
    where = np.concatenate([[1.0], swept.ear() + offset])
    responses = []
    for tone in range(swept.heard.shape[1]):
        solved, misfit = _fit_tone(swept, tone)
        parts = solved.reshape(3, 4) @ where  # noise, left, right
        responses.append(EarResponse(complex(parts[0]), parts[1:], misfit, np.abs(swept.noise[:, tone])))
    return responses


def _fit_tone(swept: Swept, tone: int) -> tuple[np.ndarray, float]:
    sources = np.column_stack([swept.noise[:, tone], swept.commands[:, tone]])  # noise, left, right
    space = np.column_stack([np.ones(len(swept.times)), swept.places])
    columns = np.einsum("ns,nk->nsk", sources, space).reshape(len(swept.times), 12)
    heard = swept.heard[:, tone]

    def solve(rate: float, hold: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        turned = columns * np.exp(1j * rate * swept.times)[:, None]
        rows = np.vstack([turned, np.diag(hold)])
        solved = np.linalg.lstsq(rows, np.concatenate([heard, np.zeros(12)]), rcond=None)[0]
        return solved, heard - turned @ solved

    def left_over(rate: float, hold: np.ndarray) -> float:
        return float(np.linalg.norm(solve(rate, hold)[1]))

    flat = np.tile([0.0, 1e9, 1e9, 1e9], 3)  # first without slopes, to learn the sizes and the error
    grid = np.linspace(-CLOCK_RAD_S, CLOCK_RAD_S, 121)
    rough = min(grid, key=lambda rate: left_over(rate, flat))
    base, errors = solve(rough, flat)
    sizes = np.maximum(np.abs(base[::4]), 1e-3 * np.abs(base).max())
    spread = float(np.sqrt(np.mean(np.abs(errors) ** 2)))
    hold = np.concatenate([[0.0, *[spread / (SLOPE_PER_M * size)] * 3] for size in sizes])
    rate = minimize_scalar(left_over, bounds=(rough - 0.01, rough + 0.01), args=(hold,), method="bounded").x
    solved, errors = solve(float(rate), hold)
    added = np.linalg.norm(swept.commands[:, tone] @ solved[[4, 8]]) / np.sqrt(len(heard))
    return solved, float(np.linalg.norm(errors) / np.sqrt(len(heard)) / max(added, 1e-12))


def good_enough(swept: Swept, earlier: Swept) -> bool:
    """Whether the sweep can stop: it went far enough, fits, and the latest readings changed little.

    `earlier` is the same sweep without its latest readings.
    """
    moved = swept.places[swept.at_ear:]
    if np.any(np.ptp(moved, axis=0)[:2] < ENOUGH_M):
        return False
    for offset in head_offsets([swept]):
        for now, before in zip(fit_sweep(swept, offset), fit_sweep(earlier, offset), strict=True):
            old, new = (np.concatenate([[one.noise], one.paths]) for one in (before, now))
            # The phone's clock can put a common turn on all of it, which the aim does not mind.
            turn = np.vdot(old, new)
            change = np.linalg.norm(new - old * turn / max(abs(turn), 1e-24)) / max(np.linalg.norm(new), 1e-24)
            if now.misfit > ENOUGH_MISFIT or change > ENOUGH_CHANGE:
                return False
    return True


def head_offsets(sweeps: list[Swept]) -> list[np.ndarray]:
    """The head positions to read the fit at: as far as the phone went beside either ear."""
    reached = [sweep.places - sweep.ear() for sweep in sweeps]
    low = np.min([np.percentile(places, 5, axis=0) for places in reached], axis=0)
    high = np.max([np.percentile(places, 95, axis=0) for places in reached], axis=0)
    return [np.clip(np.array(place, dtype=float), np.minimum(low, 0.0), np.maximum(high, 0.0)) for place in PLACES_M]
