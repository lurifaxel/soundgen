"""Measure an ear from the phone's raw sound, with the speakers taking short turns. Start at `solve_hold`.

The speakers play at the noise's own pitch, switched silent three times, left, right in turns of a third of a
second. What the phone hears is then the noise, plus each speaker's path while its turn lasts. How long after
the Mac switched the phone hears it is not known, so it is found: the delay at which the readings fit best.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

TURN_SEC = 0.33
# Silent three turns and playing two: where both speakers reach the ear alike, as many of each could be read
# the other way round, with the speakers' turns taken for the silent ones (the real Macs, 2026-12-26).
TURNS = ((0, 0), (0, 0), (0, 0), (1, 0), (0, 1))
ROUND_SEC = TURN_SEC * len(TURNS)
DELAYS = np.arange(-4.0, 1.0, 0.01)  # from the Mac switching to the recording's clock, which starts when asked for
BLOCK_PERIODS = 3  # one reading of the tone: 20 ms at 150 Hz
SETTLE_SEC, BEFORE_SEC = 0.18, 0.01  # left out after a switch, while the room's echo builds or fades, and just before
APART_SEC = 0.25  # delays further apart than this are another reading of the turns, not the same one
LEVEL_WITHIN = (0.75, 1.33)  # of the noise's size, as heard with the speakers silent
DRIFTS_RAD_S = np.linspace(-0.4, 0.4, 41)  # how fast the noise can turn against the pitch played


@dataclass(frozen=True)
class Hold:
    noise: complex  # at the phone
    paths: np.ndarray  # from each speaker to the phone, per unit of command
    delay_sec: float  # from the schedule's clock to the recording's
    misfit: float  # what is unexplained, as a share of what the speakers added
    used: int  # readings
    rival: float = np.inf  # how much worse the next best reading of the turns fits, as a ratio


def demodulate(audio: np.ndarray, rate: int, frequency_hz: float) -> tuple[np.ndarray, np.ndarray]:
    """The tone's size and angle block by block: the middle of each block in seconds, and its phasor."""
    size = round(rate * BLOCK_PERIODS / frequency_hz)
    count = len(audio) // size
    times = np.arange(count * size) / rate
    turned = np.asarray(audio[: count * size], dtype=float) * np.exp(-2j * np.pi * frequency_hz * times)
    return times.reshape(count, size).mean(axis=1), 2.0 * turned.reshape(count, size).mean(axis=1)


def solve_hold(times: np.ndarray, heard: np.ndarray, switches: np.ndarray, commands: np.ndarray,
               delays: np.ndarray, level: float | None = None) -> Hold | None:
    """Fit noise and paths to blocks of the recording.

    `switches` are the moments the Mac set `commands` (a row each: left, right). Each of `delays` is tried.
    `level` is the noise's size at the phone as heard before, with the speakers silent: a reading of the turns
    that says otherwise has taken a speaker's turns for silent ones. None if no delay leaves readings with each
    speaker playing and with neither, and the noise at its level.
    """
    best, scores = None, []
    for delay in delays:
        then = times - delay
        at = np.searchsorted(switches, then, side="right") - 1
        inside = (at >= 0) & (then - switches[np.maximum(at, 0)] >= SETTLE_SEC)
        following = np.minimum(at + 1, len(switches) - 1)
        inside &= (following == at) | (switches[following] - then >= BEFORE_SEC)
        played = commands[np.maximum(at, 0)][inside]
        if not (np.any(np.abs(played[:, 0]) > 0) and np.any(np.abs(played[:, 1]) > 0)
                and np.any(~np.any(played != 0, axis=1))):
            continue
        columns = np.column_stack([np.ones(len(played)), played])
        turns = np.exp(1j * np.outer(times[inside], DRIFTS_RAD_S))  # readings by drifts
        still = heard[inside][:, None] / turns  # heard with each drift taken out
        solved = np.linalg.lstsq(columns, still, rcond=None)[0]
        left = np.linalg.norm(still - columns @ solved, axis=0)
        k = int(np.argmin(left))
        if level and not LEVEL_WITHIN[0] < abs(solved[0, k]) / level < LEVEL_WITHIN[1]:
            continue
        score = float(left[k]) / np.sqrt(len(played))
        scores.append((float(delay), score))
        if best is None or score < best[0]:
            added = np.linalg.norm(played @ solved[1:, k]) / np.sqrt(len(played))
            best = (score, Hold(complex(solved[0, k]), solved[1:, k], float(delay), score / max(added, 1e-12),
                                len(played)))
    if best is None:
        return None
    half = ROUND_SEC / 2.0
    others = [score for delay, score in scores
              if abs((delay - best[1].delay_sec + half) % ROUND_SEC - half) > APART_SEC]
    return replace(best[1], rival=min(others) / max(best[0], 1e-18) if others else np.inf)


def predicted_db(part: Hold, whole: Hold, limit: float) -> float:
    """How much quieter the ear gets if aimed by `part`, going by `whole`."""
    aim = np.linalg.lstsq(part.paths[None, :], np.array([-part.noise]), rcond=None)[0]
    aim *= min(1.0, limit / max(float(np.abs(aim).max()), 1e-12))
    left = abs(whole.noise + whole.paths @ aim)  # a turn common to noise and paths leaves the aim as it is
    return float(20.0 * np.log10(abs(whole.noise) / max(left, 1e-9)))
