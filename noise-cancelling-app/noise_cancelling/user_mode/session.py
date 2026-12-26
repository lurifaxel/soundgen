"""Ear mode as a user meets it: one screen at a time, in plain words. Start at `QuietSession`.

It is `live_ears.py` with its lines turned into screens for `window.py`. What differs:
the phone is only asked for when the ears must be measured, a failure ends the run and says why
instead of waiting for a key, and how much the user had to do is counted (`hassle`).
"""

from __future__ import annotations

import re
from collections.abc import Callable

from noise_cancelling.live_ears import ASKED, NOW, LiveEars
from noise_cancelling.play.keys import TOGGLE

PHONE_WAIT_SEC = 600.0
MEASURE_AGAIN = ("Still hear it? Measure again", "m")
OFF_BUTTON, ON_BUTTON = ("Turn off", TOGGLE), ("Turn on", TOGGLE)
READY = ("I'm ready", "")

# Screens: name, title, text, buttons as (label, the line it types).
SCREENS = {
    "testing": ("Sit as you usually do", "Keep still for a few seconds. You will hear short test tones.", []),
    "phone": ("Get your phone", "Scan this with its camera. It is on the same Wi-Fi as the Mac and has nothing to "
              "install.\nIf the phone warns about the certificate: Advanced, then continue.\nThen tap Start the "
              "microphone.", []),
    "left": ("Hold the phone at your LEFT ear", "Keep still until the screen says the next thing.", []),
    "right": ("Hold the phone at your RIGHT ear", "Keep still until the screen says the next thing.", []),
    "putdown": ("Put the phone down", "Sit as before. It goes quiet by itself.", []),
    "quiet": ("Quiet is on", "You can leave the phone where it is.", [OFF_BUTTON, MEASURE_AGAIN]),
    "off": ("Quiet is off", "", [ON_BUTTON]),
    "hum_gone": ("Waiting for the hum", "The hum has stopped, so nothing plays. It comes back with the hum.",
                 [OFF_BUTTON]),
}
# What ear mode's reasons for giving up mean to the user.
REASONS = (
    ("no phone", "The phone never connected. Is it on the same Wi-Fi as the Mac?"),
    ("no steady tone", "I can't hear a steady hum any more."),
    ("could not be measured", "I couldn't get it quieter at your ears. Check that the hum is on and the room is "
                              "quiet, and hold the phone right at your ear."),
    ("microphone restarted", "The phone's microphone restarted. Keep its page open and try again."),
    ("louder", "It was getting louder instead of quieter, so I turned it off."),
    ("stalled", "The Mac is too busy to keep the sound steady. Close other programs and try again."),
    ("distort", "The speakers distort at the level this hum needs."),
)


def plain_reason(words: str) -> str:
    return next((plain for found, plain in REASONS if found in words), f"Something went wrong: {words}")


class QuietSession(LiveEars):
    def __init__(self, *args, show: Callable[[dict], object], phone_ready: Callable[[], bool],
                 address: Callable[[], str], began: float | None = None, **how) -> None:
        how.setdefault("start", "ears")
        how.setdefault("tell", self.heard_words)
        super().__init__(*args, **how)
        self.show, self.phone_ready, self.address = show, phone_ready, address
        self.began = self.clock() if began is None else began
        self.screen = ""
        self.why = ""  # why it turned itself off, in plain words
        self.changed = ""  # why what was measured before no longer holds
        self.turned_off = False  # by the user
        self.quiet_after: float | None = None  # seconds from the start until quiet was first on
        self.steps: list[tuple[float, str]] = []  # everything the user had to do
        self.retries = 0

    def put(self, screen: str, **changed: object) -> None:
        title, text, buttons = SCREENS[screen]
        self.screen = screen
        self.show({"screen": screen, "title": title, "text": text, "buttons": buttons, **changed})

    def did(self, what: str) -> None:
        self.steps.append((round(self.clock() - self.began, 1), what))

    def heard_words(self, words: str) -> None:
        """A line `live_ears.py` would have printed."""
        print(words, flush=True)  # for the log
        if words.startswith(ASKED):
            self._asked(words)
        elif words.endswith("so they are measured again."):
            self.changed = ("This hum is new, so your ears are measured for it." if "another pitch" in words else
                            "Something has changed since last time, so your ears are measured again.")
        elif words.startswith("Sit as you will sit"):
            self.put("testing")
        elif words.startswith(NOW + "at the ears"):
            if self.quiet_after is None:
                self.quiet_after = round(self.clock() - self.began, 1)
            self.put("quiet")
        elif words.startswith(NOW + "off") and (self.turned_off or self.muted):
            self.put("off")
        elif words.startswith("the noise has stopped"):
            self.put("hum_gone")
        elif words == "the noise is back":
            self.put("quiet")
        elif again := re.match(r"your (left|right) ear again", words):
            self.retries += 1
            self.put(again[1], text="Once more. Hold still.")
        elif words.startswith("still waiting"):
            self._offer_button()
        else:
            self._failed(words)

    def _offer_button(self) -> None:
        title, text, _ = SCREENS.get(self.screen, SCREENS["putdown"])
        self.show({"screen": self.screen, "title": title, "buttons": [READY],
                   "text": f"{text}\nThe camera can't see the phone, so press the button when you are."})

    def _asked(self, words: str) -> None:
        ear = re.search(r"at your (LEFT|RIGHT) ear", words)
        screen = ear[1].lower() if ear else "putdown"
        self.did(f"phone: {screen}")
        buttons = [READY] if words.endswith("Press Enter.") else []  # no camera to see when
        self.put(screen, buttons=buttons)

    def _failed(self, words: str) -> None:
        if words.startswith("could not cancel at the ears: "):
            self.why = plain_reason(words.partition(": ")[2])
        elif "Type e to measure your ears again" in words:
            self.why = plain_reason("louder")

    def command(self, line: str, at: str) -> str:
        if line == "" and at == "ears":
            return ""  # "I'm ready", pressed once more than was asked for
        if line == TOGGLE:
            self.turned_off = at == "ears"
            self.did("turn off" if at == "ears" else "turn on")
        elif line == "m":
            self.did("measure again")
        return super().command(line, at)

    def off(self) -> str:
        """Off because the user asked waits for them. Off because it failed ends the run."""
        if not (self.turned_off or self.muted):
            self.why = self.why or "I lost track of the hum, so I turned off."
            return "q"
        to = super().off()
        self.turned_off = False
        return to

    def sit_sec(self) -> float:
        """No pause on a start that expects to use what is saved: nothing is asked of the person then."""
        return 0.0 if self.use_saved and self.store and self.store.is_file() else super().sit_sec()

    def need_phone(self) -> None:
        if not self.phone_ready():
            self.did("scan the code and start the microphone")
            text = SCREENS["phone"][1]
            self.put("phone", qr=self.address(), text=f"{self.changed}\n{text}" if self.changed else text)
            deadline = self.clock() + PHONE_WAIT_SEC
            while not self.phone_ready():
                if (line := self.read()) is not None:
                    self.leave_if_asked(line)
                if self.clock() > deadline:
                    raise RuntimeError("no phone")
                self.sleep(0.5)
            self.phone.prepare()
        self.rig.phone_clock = ""

    def hassle(self) -> dict:
        return {"seconds_to_quiet": self.quiet_after, "steps": self.steps, "retries": self.retries,
                "reused_saved_ears": any(e["kind"] == "reused" for e in self.history),
                "turned_itself_off": self.why, "seconds": round(self.clock() - self.began, 1)}
