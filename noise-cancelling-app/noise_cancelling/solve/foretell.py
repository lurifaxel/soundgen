"""Where will each tone be when the anti-tone set now is heard? Start at `Foretell.ahead`.

A reading of a wandering or swelling tone is already old when the speakers answer it: half the reading's window, the
sound's round trip and half a step. How a tone's level and timing changed over the last seconds says something
about how they go on, so each tone gets its own linear predictor, fitted anew at every step on its readings so far.

What it foretells is used only while it has lately been nearer than the plain smoothed reading, so that where
nothing can be learnt (a steady tone, bare hiss, readings that are off) following goes on as without it.
"""

from __future__ import annotations

from collections import deque

import numpy as np

ORDER = 6  # readings the prediction is made from
PAST = 300  # steps it is fitted on: 30 s
SPARE = 10  # fits to have beyond the order before it is tried
RIDGE = 0.03  # of the readings' own size, holding the weights down
FORGET = 0.95  # of each step's miss, so the last 2 s or so decide


class Foretell:
    def __init__(self) -> None:
        self.readings: deque = deque(maxlen=PAST)  # one row per step, a column per tone
        self.times: deque = deque(maxlen=PAST)
        self.made: deque = deque(maxlen=PAST)  # at each step: the prediction, and the smoothed reading
        self.missed: np.ndarray | None = None  # 2 x tones: how far off each has lately been

    def turn(self, by: np.ndarray) -> None:
        """Each tone's readings are counted anew, as its pitch was trimmed."""
        self.readings = deque((row * by for row in self.readings), maxlen=PAST)
        self.made = deque(((guess * by, held * by) for guess, held in self.made), maxlen=PAST)

    def ahead(self, time_sec: float, reading: np.ndarray, held: np.ndarray, lead_sec: float) -> np.ndarray:
        """Each tone `lead_sec` after this `reading`, or `held` where that has been nearer."""
        self.readings.append(np.array(reading))
        self.times.append(time_sec)
        steps = 1
        if len(self.times) > 1:
            steps = max(1, round(lead_sec / max(float(np.median(np.diff(self.times))), 1e-3)))
        if len(self.made) >= steps:
            then = self.made[-steps]
            miss = np.array([np.abs(reading - then[0]) ** 2, np.abs(reading - then[1]) ** 2])
            self.missed = miss if self.missed is None else FORGET * self.missed + (1.0 - FORGET) * miss
        guess = self._fit(steps, held)
        self.made.append((guess, np.array(held)))
        if self.missed is None:
            return held
        return np.where(self.missed[0] < self.missed[1], guess, held)

    def _fit(self, steps: int, held: np.ndarray) -> np.ndarray:
        """By ridge least squares, the change from the latest reading over `steps`, from the readings before it."""
        rows = np.array(self.readings)
        if len(rows) < ORDER + steps + SPARE:
            return np.array(held)
        latest = np.arange(ORDER - 1, len(rows) - steps)
        guess = np.array(held)
        for tone in range(rows.shape[1]):
            v = rows[:, tone]
            past = np.stack([v[latest - back] - v[latest] for back in range(1, ORDER)] + [v[latest]], axis=1)
            gram = past.conj().T @ past
            size = float(np.real(np.trace(gram))) / ORDER
            if size <= 0.0:
                continue
            change = v[latest + steps] - v[latest]
            weights = np.linalg.solve(gram + RIDGE * size * np.eye(ORDER), past.conj().T @ change)
            now = np.array([v[-1 - back] - v[-1] for back in range(1, ORDER)] + [v[-1]])
            guess[tone] = v[-1] + now @ weights
        return guess
