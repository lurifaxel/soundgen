"""The listener's own sliders on top of what plays, without stopping it. Start at `Tuning.line`.

The sliders are the ones for quieting by ear (`solve/by_ear_slide.py`), for the loudest hum playing. They open at
the setting that plays: timing all the way round, strength 12 dB to either side ("w": the whole way). From 175 Hz
the two ears can need opposite settings, so then each speaker can be set alone ("1"). "b" goes back to the setting
from before, and again returns. What was found is kept per pitch, place and Mac, and used at the next start. It is
never used at another pitch: that made things louder in simulation.

A setting is, for each speaker, so many times what would cancel at the Mac, which holds through a new start.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from noise_cancelling.always_on.decide import SAME_HZ, AlwaysOn, Tone
from noise_cancelling.always_on.profile import predicted_knob
from noise_cancelling.solve.by_ear_slide import Slides
from noise_cancelling.user_mode.by_ear_screens import EACH, EACH_TURNS, EARS_DIFFER_HZ, WIDER
from noise_cancelling.user_mode.session import CONFIRM, SLID

SAVED_HZ = 2.0
SLIDES = (("timing", 3.141592653589793), ("strength", 4.0))
OPEN, BACK = ("Fine-tune", "f"), ("Back to before", "b")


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


@dataclass
class Tuning:
    app: AlwaysOn
    store: Store | None = None
    hz: float = 0.0  # the hum being set
    slides: Slides | None = None  # while sliders are up
    side: int | None = None  # whose, when one speaker at a time
    turns: tuple[int, ...] = ()
    before: tuple[float, tuple[complex, complex] | None] | None = None  # pitch and setting, for "back"
    shown: int = 0

    def __post_init__(self) -> None:
        if self.store:
            self.app.recall = self.store.get

    def line(self, line: str) -> bool:
        """What the window or a key said. False if it was not about the sliders."""
        tone = self._tone()
        if line == OPEN[1]:
            self._open()
        elif line == BACK[1]:
            self._back()
        elif self.slides is None:
            if line != EACH[1] or tone is None or tone.own is None or tone.hum.hz < EARS_DIFFER_HZ:
                return False
            self.turns = EACH_TURNS
            self._next_speaker(tone)
        elif tone is None:
            self.slides = None
        elif line.startswith(SLID):
            self.slides.position = min(1.0, max(0.0, float(line[len(SLID):])))
            self._apply(tone)
        elif line == CONFIRM[1]:
            self.slides.confirm()
            self._apply(tone)
            if self.slides.over:
                self._done(tone)
        elif line == WIDER[1] and not self.slides.wide:
            self.slides.widen()
        else:
            return False
        return True

    def screen(self) -> dict:
        """The sliders as they should now be shown, or what can be pressed to get them."""
        tone = self._tone()
        return self._rest(tone) if self.slides is None or tone is None else self._sliding(tone)

    def _sliding(self, tone: Tone) -> dict:
        side = "" if self.side is None else f"{('Left', 'Right')[self.side]} speaker. "
        what = self.slides.slides[self.slides.done][0]
        hint = " The middle is what was playing." if what == "timing" else ""
        return {"screen": "slide", "title": "Slide until it's quietest",
                "text": f"{side}{tone.hum.hz:.0f} Hz, the {what}.{hint}",
                "buttons": [CONFIRM, *([] if self.slides.wide else [WIDER]), BACK],
                "slider": self.slides.shown + self.shown, "at": self.slides.position, "mark": True}

    def _rest(self, tone: Tone | None) -> dict:
        names = ", ".join(f"{t.hum.hz:.0f} Hz" for t in self.app.tones if t.command)
        buttons = [OPEN] if names else []
        if names and tone is not None and tone.own is not None and tone.hum.hz >= EARS_DIFFER_HZ:
            buttons.append(EACH)
        buttons += [BACK] if self.before else []
        return {"screen": "quiet", "buttons": buttons}

    def _tone(self) -> Tone | None:
        """The hum being set, or else the loudest one playing."""
        same = next((t for t in self.app.tones if abs(t.played_hz - self.hz) <= SAME_HZ and t.command), None)
        playing = [t for t in self.app.tones if t.command]
        return same or (None if self.slides else max(playing, key=lambda t: abs(t.hum.z), default=None))

    def _largest(self, tone: Tone) -> float:
        """The most times what cancels at the Mac that the speakers may play."""
        return self.app.largest * abs(self.app.path(tone.hum.hz)) / max(abs(tone.hum.z), 1e-12)

    def _open(self) -> None:
        if (tone := self._tone()) is None:
            return
        self.hz, self.side, self.turns = tone.hum.hz, None, ()
        self.before = (self.hz, tone.own)
        self._slider(tone, tone.times[0])

    def _slider(self, tone: Tone, start: complex) -> None:
        if self.slides:
            self.shown += self.slides.shown
        self.shown += 1  # each new slider is new to the window
        self.slides = Slides(1.0, self._largest(tone), first=start or 1.0)
        self.slides.slides = list(SLIDES)
        self.slides.position = self.slides.start_position

    def _next_speaker(self, tone: Tone) -> None:
        self.side, self.turns = self.turns[0], self.turns[1:]
        self.hz, self.before = tone.hum.hz, self.before or (tone.hum.hz, tone.own)
        self._slider(tone, (tone.own or tone.times)[self.side])

    def _apply(self, tone: Tone) -> None:
        setting = complex((self.slides.best if self.slides.over else self.slides.candidate())[0])
        both = list(tone.own or tone.times)
        for i in (0, 1) if self.side is None else (self.side,):
            both[i] = setting
        tone.own = (both[0], both[1])

    def _done(self, tone: Tone) -> None:
        if self.turns:
            self._next_speaker(tone)
            return
        self.slides = None
        if self.store:
            self.store.put(tone.hum.hz, tone.own)

    def _back(self) -> None:
        if self.before is None:
            return
        hz, setting = self.before
        tone = next((t for t in self.app.tones if abs(t.hum.hz - hz) <= SAME_HZ), None)
        if tone is None:
            return
        self.before, self.slides = (hz, tone.own), None
        tone.own = setting or self._guess(tone)
        if self.store:
            self.store.put(hz, setting)

    def _guess(self, tone: Tone) -> tuple[complex, complex]:
        knob = predicted_knob(self.app.model, tone.hum.hz) or 1.0
        return (complex(knob),) * 2
