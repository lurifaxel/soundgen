"""The phone lying beside the head, as a user meets it. See `BesideSession` (sound side) and `placing` (window).

It is `live_ears_beside.py` with its lines turned into screens. The window asks for the phone to be put down while
always-on still plays, and only then stops it and starts this, so that the cancelling pauses for the measuring alone.
"""

from __future__ import annotations

from noise_cancelling.live_ears import NOW
from noise_cancelling.live_ears_beside import PUT_DOWN, QUIET, BesideEars
from noise_cancelling.play.keys import TOGGLE
from noise_cancelling.user_mode.session import OFF_BUTTON, ON_BUTTON, QuietSession

BESIDE = ("Put the phone beside your head", "beside")  # on always-on's screen
PLACED = ("It's there", "placed")
BACK = ("Back", "back")
AUTOMATIC = ("Back to automatic", "automatic")  # on this mode's screens
PLACE = ("About 20 cm from your head, microphone up, and leave it there.\n"
         "Then stay still and quiet for half a minute: the cancelling pauses while I measure.")
SCAN = "First scan this with your phone and tap Start microphone. The cancelling goes on meanwhile."


class BesideSession(QuietSession, BesideEars):
    offers_by_ear = False

    def ask(self, prompt: str) -> str:
        return "" if prompt == PUT_DOWN else super().ask(prompt)  # the window has asked already

    def _wait_for_a_tone(self) -> None:
        """No listening of its own first: always-on was just cancelling a hum, and every second here is one without.
        With no hum after all, the calibration says so, and `run.py` waits for one."""

    def heard_words(self, words: str) -> None:
        if words == QUIET or words.startswith(NOW + "cancelling beside your head"):  # QUIET: after listening
            print(words, flush=True)
            self._put_beside()
        elif words.startswith(NOW + "waiting for a steady tone"):
            print(words, flush=True)
            self.put("waiting")
        elif words.startswith(NOW + "listening"):
            print(words, flush=True)
            self.put("listening", title="Listening", text="Keep it quiet for ten seconds or so.")
        else:
            super().heard_words(words)

    def _put_beside(self) -> None:
        if self.quiet_after is None:
            self.quiet_after = round(self.clock() - self.began, 1)
        if self.switched_off:
            self.put("off", buttons=[ON_BUTTON, AUTOMATIC])
        else:
            self.put("quiet", text="Tuned where your phone lies. Leave it there.", buttons=[OFF_BUTTON, AUTOMATIC])

    def command(self, line: str, at: str) -> str:
        to = super().command(line, at)
        if line == TOGGLE and at == "ears":
            self._put_beside()
        return to

    def _failed(self, words: str) -> None:
        super()._failed(words)
        if "could not be measured" in words:  # the plain words for it speak of the ear
            self.why = "I couldn't make it quieter where the phone lies. Keep the hum on and the room quiet."


def placing(ready: bool, address: str) -> dict:
    """The window's screen while the phone is put in place."""
    if ready:
        return {"screen": "beside", "title": "Put the phone beside your head", "text": PLACE, "buttons": [PLACED, BACK]}
    return {"screen": "phone", "title": "Scan with your phone", "text": SCAN, "qr": address, "buttons": [BACK]}
