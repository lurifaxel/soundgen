"""Settings kept per pitch, place and Mac, for the next start. See `Store`.

The sliders (`tune.py`) and the phone beside the head (`live_ears_beside.py`) write them; `decide.py` recalls them. A
setting is, for each speaker, so many times what would cancel at the Mac, which holds through a new start. It is never
used further than `SAVED_HZ` from its pitch: 2 Hz off made things louder far more often in simulation.

With it go each speaker's share of what the Mac hears of the two, and how much that is. Both hold through a new start
too (within 10% on the real Mac), so the next start need only find the timing: one test turn instead of
several, and no long listening first.

A kept setting that plays more than `MOST_TIMES` what would cancel at the Mac is not used again by itself. On the real
Mac one of 4.6 times, found with the phone beside, made the hum 13 dB louder at the Mac once the phone was gone, and
so fine a balance that the runaway stop fired
(docs/experiments/2026-12-31_22-40_the_kept_setting_that_tripped_the_stop.md).
"""

from __future__ import annotations

import json
from pathlib import Path

SAVED_HZ = 1.0
MOST_TIMES = 2.5  # the guess is up to 1.8


class Store:
    """Saved settings: a list of {hz, place, model, speakers, split, size}, newest first."""

    def __init__(self, path: Path, place: str, model: str) -> None:
        self.path, self.place, self.model = path, place, model

    def _all(self) -> list[dict]:
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.is_file() else []

    def _mine(self, one: dict, hz: float) -> bool:
        return (one["place"], one["model"]) == (self.place, self.model) and abs(one["hz"] - hz) <= SAVED_HZ

    def _found(self, hz: float) -> dict:
        return next((one for one in self._all() if self._mine(one, hz)), {})

    def get(self, hz: float) -> tuple[complex, complex] | None:
        found = self._found(hz)
        if not found:
            return None
        pair = _pair(found["speakers"])
        shares = _pair(found["split"]) if "split" in found else (0.5, 0.5)
        return pair if abs(shares[0] * pair[0] + shares[1] * pair[1]) <= MOST_TIMES else None

    def speakers_at(self, hz: float) -> tuple[tuple[complex, complex], float] | None:
        """Each speaker's share of what the microphone hears of both, and how much that is per unit of command."""
        found = self._found(hz)
        return (_pair(found["split"]), found["size"]) if "split" in found else None

    def put(self, hz: float, speakers: tuple[complex, complex] | None, split: tuple[complex, complex] | None = None,
            size: float = 0.0) -> None:
        """None forgets it."""
        kept = [one for one in self._all() if not self._mine(one, hz)]
        if speakers is not None:
            more = {} if split is None else {"split": _plain(split), "size": size}
            kept.insert(0, {"hz": hz, "place": self.place, "model": self.model, "speakers": _plain(speakers), **more})
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(kept), encoding="utf-8")


def _plain(pair: tuple[complex, complex]) -> list[list[float]]:
    return [[float(one.real), float(one.imag)] for one in pair]


def _pair(plain: list[list[float]]) -> tuple[complex, complex]:
    return complex(*plain[0]), complex(*plain[1])
