"""Look for the quietest setting of a knob from one answer at a time: "is this quieter than before?"

A knob is one complex number: the anti-tone's level and timing against the noise. What is left of the noise at
a setting `c` grows with how far `c` is from the best setting, so every answer says on which side of a line the
best one more likely lies. `KnobSearch` keeps how likely each place is to be it, and offers next the setting
whose answer would tell the most.

Places are counted in `scale`, the size of setting that would cancel at the MacBook microphone. At the ears
several times that is usually needed (made-up rooms, and axel's measured ears).
"""

from __future__ import annotations

import numpy as np

SIZES = np.exp(np.linspace(np.log(0.1), np.log(30.0), 48))  # of the places looked at, in `scale`
TURNS = np.linspace(0.0, 2.0 * np.pi, 72, endpoint=False)
TYPICAL_LOG, SPREAD_LOG = 1.1, 1.0  # before any answer: how large the best setting is likely to be
LEFT_OVER = 0.25  # share of the noise assumed left at the best setting: one anti-tone cannot suit both ears fully
JUDGE_DB, SLIP = 1.5, 0.03  # how far off a comparison is assumed to be, and the share answered by mistake
FORGET = 0.001  # per answer: the noise creeps, so old answers count a little less
WORTH_KEEPING = 5  # answers before what was found is saved
DRAWN = 48  # likely places offered as candidates
NEAR = (0.3, -0.3, 0.3j, -0.3j, 1.0, -1.0, 1j, -1j)  # and steps from the best setting, in its own size
SHORTLIST = 200  # most likely places among which the best setting is chosen


class KnobSearch:
    def __init__(self, scale: float, largest: float, first: complex | None = None, seed: int = 0) -> None:
        """`first`, a setting that was good before, is offered first."""
        self.scale, self.largest = scale, largest  # no knob is turned further than `largest`
        self.rng = np.random.default_rng(seed)
        self.places = (SIZES[:, None] * np.exp(1j * TURNS)).ravel()
        prior = np.exp(-0.5 * ((np.log(np.abs(self.places)) - TYPICAL_LOG) / SPREAD_LOG) ** 2)
        self.prior = prior / prior.sum()
        self.chance = self.prior.copy()
        self.answers = 0
        self._best = 0j  # in `scale`, as everything inside
        self._tried = self._choose() if first is None else self._held(np.array(first / scale))[()]

    @property
    def worth_keeping(self) -> bool:
        return self.answers >= WORTH_KEEPING

    @property
    def best(self) -> np.ndarray:
        return np.array([self._best * self.scale])

    def candidate(self) -> np.ndarray:
        return np.array([self._tried * self.scale])

    def answer(self, quieter: bool) -> None:
        """Whether `candidate()` sounded quieter than `best`."""
        said = self._quieter_chance(self._best, self._tried)
        chance = self.chance * (said if quieter else 1.0 - said)
        self.chance = (1.0 - FORGET) * chance / chance.sum() + FORGET * self.prior
        self.answers += 1
        self._best = self._expected_quietest(self._tried if quieter else self._best)
        self._tried = self._choose()

    def _held(self, settings: np.ndarray) -> np.ndarray:
        return settings / np.maximum(1.0, np.abs(settings) * self.scale / self.largest)

    def _left_db(self, setting) -> np.ndarray:
        """What is left at `setting`, for each place that might be the best one (last axis)."""
        return 10.0 * np.log10(np.abs(setting - self.places) ** 2 / np.abs(self.places) ** 2 + LEFT_OVER**2)

    def _quieter_chance(self, old, new) -> np.ndarray:
        gain = (self._left_db(old) - self._left_db(new)) / JUDGE_DB
        return SLIP + (1.0 - 2.0 * SLIP) / (1.0 + np.exp(-1.7 * gain))

    def _choose(self) -> complex:
        """The candidate whose answer is least foreseeable overall, and most foreseeable once the place is known."""
        drawn = self.places[self.rng.choice(len(self.places), DRAWN, p=self.chance)]
        near = self._best + np.array(NEAR) * max(abs(self._best), 0.5)
        candidates = self._held(np.concatenate([drawn, near]))
        said = self._quieter_chance(self._best, candidates[:, None])
        told = _doubt(said @ self.chance) - _doubt(said) @ self.chance
        return complex(candidates[int(np.argmax(told))])

    def _expected_quietest(self, accepted: complex) -> complex:
        likely = self.places[np.argsort(self.chance)[::-1][:SHORTLIST]]
        settings = self._held(np.concatenate([[accepted], likely]))
        return complex(settings[int(np.argmin(self._left_db(settings[:, None]) @ self.chance))])


def _doubt(chance: np.ndarray) -> np.ndarray:
    """The entropy of a yes or no with this chance of yes."""
    return -(chance * np.log(chance + 1e-12) + (1.0 - chance) * np.log(1.0 - chance + 1e-12))
