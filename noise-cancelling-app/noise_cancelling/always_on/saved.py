"""Settings kept per pitch, place and Mac, for the next start. See `Store`.

The sliders (`tune.py`) and the phone beside the head (`live_ears_beside.py`) write them; `decide.py` recalls them. A
setting is, for each speaker, so many times what would cancel at the Mac, which holds through a new start. It is never
used further than `SAVED_HZ` from its pitch: 2 Hz off made things louder far more often in simulation.
"""

from __future__ import annotations

import json
from pathlib import Path

SAVED_HZ = 1.0


class Store:
    """Saved settings: a list of {hz, place, model, speakers}, newest first."""

    def __init__(self, path: Path, place: str, model: str) -> None:
        self.path, self.place, self.model = path, place, model

    def _all(self) -> list[dict]:
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.is_file() else []

    def _mine(self, one: dict, hz: float) -> bool:
        return (one["place"], one["model"]) == (self.place, self.model) and abs(one["hz"] - hz) <= SAVED_HZ

    def get(self, hz: float) -> tuple[complex, complex] | None:
        found = next((one for one in self._all() if self._mine(one, hz)), None)
        return None if found is None else tuple(complex(*pair) for pair in found["speakers"])

    def put(self, hz: float, speakers: tuple[complex, complex] | None) -> None:
        """None forgets it."""
        kept = [one for one in self._all() if not self._mine(one, hz)]
        if speakers is not None:
            kept.insert(0, {"hz": hz, "place": self.place, "model": self.model,
                            "speakers": [[one.real, one.imag] for one in speakers]})
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(kept), encoding="utf-8")
