"""The way with no phone, as a user meets it: listen to two settings and say which is quieter. See `QuietByEar`.

It is `by_ear.py` with its keys turned into two buttons. The two settings take turns by themselves: 1 is the best
so far (silence at first), 2 the new one. After `ROUND` answers it stays on the best, and offers more.
"""

from __future__ import annotations

from collections.abc import Callable

from noise_cancelling.by_ear import ByEar
from noise_cancelling.play.keys import TOGGLE
from noise_cancelling.solve.by_ear_search import KnobSearch
from noise_cancelling.user_mode.session import MEASURE_AGAIN, OFF_BUTTON, SCREENS

HEAR_SEC = 3.0  # each of the two plays this long, in turn
HEARD_SHARE = 0.3  # of that: an answer counts once 2 has played this long
ROUND, MORE = 10, 5  # answers at first, and each time more are asked for
ANSWERS = (("1 was quieter", "n"), ("2 was quieter", "y"))
ASK_MORE = ("Still hear it? Ask me more", MEASURE_AGAIN[1])


class QuietByEar(ByEar):
    def __init__(self, rig, args, *, show: Callable[[dict], object], **how) -> None:
        how.setdefault("say", lambda words: print(words, flush=True))  # for the log
        super().__init__(rig, args, tones=1, **how)
        self.show = show
        self.asking, self.until = True, ROUND  # answers after which it stops asking
        self.since = 0.0  # when the setting now playing started
        self.heard_both = False
        self.why = ""  # why it turned itself off

    def run(self) -> None:
        self._screen("testing", *SCREENS["testing"])
        super().run()
        if any(event["kind"] == "lost" for event in self.history):
            self.why = "Your Mac got too busy, or something near it moved. Try again."

    def _screen(self, name: str, title: str, text: str, buttons: list) -> None:
        self.show({"screen": name, "title": title, "text": text, "buttons": list(buttons)})

    def _put_question(self) -> None:
        answered = self.searches[0].answers
        self._screen("ask", "Which is quieter?", f"Playing {2 if self.new else 1}\n\nQuestion {answered + 1} of "
                     f"{self.until}. Listen to both, then answer.", ANSWERS)

    def _put_rest(self) -> None:
        if self.off:
            self._screen("off", *SCREENS["off"])
        else:
            self._screen("quiet", "That's the quietest I found", "Still hear it? I can ask you more.",
                         [OFF_BUTTON, ASK_MORE])

    def _ask(self) -> None:
        """Play 1, then 2, and so on until answered."""
        self.new, self.heard_both, self.since = False, False, self.clock()
        self._put_question()

    def _begin(self, tone: int) -> KnobSearch | None:
        if (search := super()._begin(tone)) is not None:
            self._ask()
        return search

    def _steer(self, followers: list) -> None:
        search = self.searches[0] or self._begin(0)
        if search is None:
            return
        if (key := self.read()) is not None:
            self._take(key, search)
        if self.asking and not self.off and self.clock() - self.since >= HEAR_SEC:
            self.heard_both = self.heard_both or self.new
            self.new, self.since = not self.new, self.clock()
            self._put_question()
        self._aim()

    def _take(self, key: str, search: KnobSearch) -> None:
        if key == "q":
            super()._take(key, search)
        elif key in ("y", "n") and self.asking and (
                self.heard_both or (self.new and self.clock() - self.since >= HEARD_SHARE * HEAR_SEC)):
            super()._take(key, search)
            if search.answers < self.until:
                self._ask()
            else:
                self.asking, self.new = False, False
                self._put_rest()
        elif key == TOGGLE and not self.asking:
            self.off = not self.off
            self.note("off" if self.off else "on")
            self._put_rest()
        elif key == ASK_MORE[1] and not self.asking and not self.off:
            self.asking, self.until = True, search.answers + MORE
            self._ask()
