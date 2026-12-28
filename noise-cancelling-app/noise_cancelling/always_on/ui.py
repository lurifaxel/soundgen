"""What a window over `scripts/always_on.py --ui` is told. Start at `Report.send`.

One line per change, "ui " and then JSON: `state` ("starting", "listening", "cancelling", "off" or "paused"),
`tones` ([{hz, db_quieter}], the second always null: nothing is measured at the ears), `place`, `ask` (true while a
yes or no to "is it quieter?" is wanted: `y` or `n`), `note`, `sliders` (null, or {title, text, at, id}: a new `id`
is a new slider) and `buttons` ([[label, line]] for the sliders). The window types back "t" (on/off), "y", "n",
"q", and for the sliders "f", "v 0.42", "w", "b" and "1" (`tune.py`).
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass

from noise_cancelling.always_on.decide import SAME_HZ
from noise_cancelling.always_on.live import Live
from noise_cancelling.always_on.tune import Tuning
from noise_cancelling.user_mode.run import SCREEN_LINE


@dataclass
class Report:
    live: Live | None
    tuning: Tuning | None
    place: str
    write: Callable[[str], object] = lambda line: print(line, flush=True)
    said: str = ""

    def send(self, off: bool = False, state: str = "") -> None:
        line = SCREEN_LINE + json.dumps(self._now(off, state))
        if line != self.said:
            self.said = line
            self.write(line)

    def _now(self, off: bool, state: str) -> dict:
        now = {"state": state or "listening", "tones": [], "place": self.place, "ask": False, "note": "",
               "sliders": None, "buttons": []}
        if state or self.live is None:
            return now
        app, screen = self.live.app, self.tuning.screen()
        playing = [t for t in app.tones if t.command]
        if screen["screen"] == "slide":
            now["sliders"] = {"title": screen["title"], "text": screen["text"], "at": screen["at"],
                              "id": screen["slider"]}
        now["buttons"] = screen["buttons"]
        # Never a figure: nothing here measures the ears, and the guess's own was far from a phone's reading.
        now["tones"] = [{"hz": round(t.played_hz), "db_quieter": None} for t in playing]
        now["state"] = self._state(off, playing)
        now["note"] = self.live.stopped or ("" if off else app.silent_because)
        now["ask"] = now["sliders"] is None and self._unanswered(playing)
        return now

    def _state(self, off: bool, playing: list) -> str:
        if off:
            return "off"
        if self.live.app.silent_because or self.live.stopped:
            return "paused"
        return "cancelling" if playing else "listening"

    def _unanswered(self, playing: list) -> bool:
        """A hum played in full that has no yes, and no setting of the listener's own."""
        return any(t.share >= 1.0 and not t.own and all(abs(t.hum.hz - hz) > SAME_HZ for hz in self.live.app.confirmed)
                   for t in playing)
