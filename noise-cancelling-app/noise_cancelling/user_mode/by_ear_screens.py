"""The way with no phone, as a user meets it: slide until it is quietest, twice. See `QuietByEar`.

It is `by_ear.py` with its yes/no questions turned into a slider (`solve/by_ear_slide.py`). What the slider says
arrives as lines "v 0.42", and "y" confirms where it stands. After the slides it stays there, and offers two more.
"""

from __future__ import annotations

from collections.abc import Callable

from noise_cancelling.by_ear import ByEar, _Stop
from noise_cancelling.play.keys import TOGGLE
from noise_cancelling.solve.by_ear_slide import Slides
from noise_cancelling.user_mode.session import CONFIRM, MEASURE_AGAIN, OFF_BUTTON, SCREENS, SLID

ASK_MORE = ("Still hear it? Fine-tune", MEASURE_AGAIN[1])
WIDER = ("Not in here? Search wider", "w")
MOST_LINES = 200  # taken between two readings: a moving slider says many


class QuietByEar(ByEar):
    def __init__(self, rig, args, *, show: Callable[[dict], object], **how) -> None:
        how.setdefault("say", lambda words: print(words, flush=True))  # for the log
        super().__init__(rig, args, tones=1, **how)
        self.show = show
        self.why = ""  # why it turned itself off
        self.since = 0.0  # when the slider now up was put up

    def run(self) -> None:
        self._screen("testing", *SCREENS["testing"])
        super().run()
        if any(event["kind"] == "lost" for event in self.history):
            self.why = "Your Mac got too busy, or something near it moved. Try again."

    def _screen(self, name: str, title: str, text: str, buttons: list, **more: object) -> None:
        self.show({"screen": name, "title": title, "text": text, "buttons": list(buttons), **more})

    def _put_slide(self) -> None:
        slides = self.searches[0]
        self.since = self.clock()
        self._screen("slide", "Slide until it's quietest",
                     f"Step {slides.done + 1} of {len(slides.slides)}. It starts where it is likely quietest.",
                     [CONFIRM] if slides.wide else [CONFIRM, WIDER], slider=slides.shown)

    def _put_rest(self) -> None:
        if self.off:
            self._screen("off", *SCREENS["off"])
        else:
            self._screen("quiet", "That's the quietest you found", "Still hear it? You can fine-tune it.",
                         [OFF_BUTTON, ASK_MORE])

    def _begin(self, tone: int) -> Slides | None:
        """The sliders, once the MacBook has heard how loud the tone is."""
        if (found := self._starting_point(tone)) is None:
            return None
        at_mac, largest, first = found
        self.searches[tone] = Slides(at_mac, largest, first)
        self.note("slides", at_mac=at_mac, noise_at_mac=self.followers[tone].heard_level,
                  start=self.searches[tone].best, kept_from_before=first is not None)
        self._put_slide()
        return self.searches[tone]

    def _steer(self, followers: list) -> None:
        slides = self.searches[0] or self._begin(0)
        if slides is None:
            return
        for _ in range(MOST_LINES):
            if (line := self.read()) is None:
                break
            self._take(line, slides)
        self._aim()

    def _take(self, key: str, slides: Slides) -> None:
        if key == "q":
            raise _Stop
        if key.startswith(SLID) and not slides.over:
            slides.position = min(1.0, max(0.0, float(key[len(SLID):])))
            self.note("slid", step=slides.done + 1, position=slides.position)
        elif key == CONFIRM[1] and not slides.over:
            step, position = slides.done + 1, slides.position
            slides.confirm()
            self.note("answer", step=step, position=position, knob=slides.best, seconds=self.clock() - self.since)
            if slides.over:
                self._put_rest()
            else:
                self._put_slide()
        elif key == WIDER[1] and not slides.over and not slides.wide:
            slides.widen()
            self.note("wider", step=slides.done + 1)
            self._put_slide()
        elif key == TOGGLE and slides.over:
            self.off = not self.off
            self.note("off" if self.off else "on")
            self._put_rest()
        elif key == ASK_MORE[1] and slides.over and not self.off:
            slides.ask_more()
            self._put_slide()
