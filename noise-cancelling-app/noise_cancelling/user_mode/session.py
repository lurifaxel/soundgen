"""Ear mode as a user meets it: one screen at a time, in plain words. Start at `QuietSession`.

It is `live_ears.py` with its lines turned into screens for `window.py`. What differs:
the phone is only asked for when the ears must be measured, a failure ends the run and says why
instead of waiting for a key, and how much the user had to do is counted (`hassle`).
"""

from __future__ import annotations

import re
from collections.abc import Callable

from noise_cancelling.live_ears import ASKED, NOW, LiveEars
from noise_cancelling.live_ears_saved import has_saved
from noise_cancelling.play.keys import TOGGLE
from noise_cancelling.solve.ear_aim import REFERENCE_TURNS

PHONE_WAIT_SEC = 600.0
MEASURE_AGAIN = ("Still hear it? Measure again", "m")
OFF_BUTTON, ON_BUTTON = ("Turn off", TOGGLE), ("Turn on", TOGGLE)
READY = ("It's there", "")

# Screens: name, title, text, buttons as (label, the line it types).
SCREENS = {
    "starting": ("Waking up", "One moment.", []),
    "listening": ("Listening", "Stay as you are. I'm finding the hum.", []),
    "waiting": ("Waiting for a hum", "Switch on whatever hums. I'll start by myself.\n"
                "I can't help with rushing air, voices or music.", []),
    "found": ("Found your hum", "", []),
    "testing": ("A few test sounds", "Sit as you usually do.", []),
    "phone": ("Scan with your phone", "Point its camera here, then tap Start the microphone.\n"
              "If it warns you, tap Advanced, then continue.", []),
    "left": ("Phone to your left ear", "Hold it there.", []),
    "right": ("Now your right ear", "Hold it there.", []),
    "quiet": ("It's quiet now", "Nothing else to do.", [OFF_BUTTON, MEASURE_AGAIN]),
    "off": ("Quiet is off", "", [ON_BUTTON]),
    "hum_gone": ("The hum stopped", "I'll carry on when it comes back.", [OFF_BUTTON]),
}
NO_HUM = "I can't hear a steady hum any more."
SHORT_TURNS = REFERENCE_TURNS[:8] + REFERENCE_TURNS[-1:]  # two rounds in place of three
# What ear mode's reasons for giving up mean to the user.
REASONS = (
    ("no phone", "The phone never connected. Is it on the same Wi-Fi as the Mac?"),
    ("no steady tone", NO_HUM),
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
                 address: Callable[[], str], began: float | None = None,
                 camera: Callable[[], object] | None = None, **how) -> None:
        how.setdefault("start", "ears")
        how.setdefault("tell", self.heard_words)
        super().__init__(*args, **how)
        self.show, self.phone_ready, self.address = show, phone_ready, address
        self.began = self.clock() if began is None else began
        self.screen = ""
        self.why = ""  # why it turned itself off, in plain words
        self.camera = camera  # gives the head once the camera, which starts alongside, is open
        self.first_test = False
        self.measured_now = False  # the phone was used on this start, so it is in the user's hand
        self.noise_differs = False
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
        elif words.startswith((NOW, "the noise")):
            self._state(words)
        elif words.endswith("so they are measured again."):
            self.changed = ("This hum is new to me, so I'll measure your ears for it." if "another pitch" in words
                            else "Something has moved, so I'll measure your ears again.")
        elif words.startswith("Sit as you will sit"):
            self.put("testing")
        elif again := re.match(r"your (left|right) ear again", words):
            self.retries += 1
            self.put(again[1], title="Once more", text=f"Hold it at your {again[1]} ear, very still.")
        elif words.startswith("still waiting"):
            self._offer_button()
        else:
            self._failed(words)

    def _state(self, words: str) -> None:
        """Quiet, off, or the noise gone and back."""
        if words.startswith(NOW + "at the ears") or words == "the noise is back":
            if self.quiet_after is None:
                self.quiet_after = round(self.clock() - self.began, 1)
            self._put_quiet()
        elif words.startswith(NOW + "off") and (self.turned_off or self.muted):
            self.put("off")
        elif words.startswith("the noise has stopped"):
            self.put("hum_gone")
        elif words.startswith("the noise is "):  # louder or quieter than when measured
            self.noise_differs = True

    def _put_quiet(self) -> None:
        if self.noise_differs:
            self.put("quiet", text="The hum sounds different from last time.")
        elif self.measured_now:
            self.put("quiet", text="You can put the phone down.")
        else:
            self.put("quiet")

    def _offer_button(self) -> None:
        self.put(self.screen if self.screen in ("left", "right") else "left", buttons=[READY],
                 text="I can't see the phone. Hold it there and press the button.")

    def _asked(self, words: str) -> None:
        ear = re.search(r"at your (LEFT|RIGHT) ear", words)
        if not ear:
            return
        side = ear[1].lower()
        self.did(f"phone: {side}")
        if words.endswith("Press Enter."):  # no camera to see when
            self.put(side, buttons=[READY], text="Hold it there, then press the button.")
        else:
            self.put(side)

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
        return 0.0  # the screen says to sit; a pause on top is only waiting

    def calibrate(self) -> None:
        self.first_test = True
        super().calibrate()

    def _test_speakers(self) -> list:
        """A shorter test where a measurement of this pitch is saved. If it disagrees, ear mode tests again, in full."""
        short = self.first_test and self.use_saved and has_saved(self.store, self.rig.frequencies[0])
        self.first_test = False
        self.args.reference_turns = SHORT_TURNS if short else REFERENCE_TURNS
        try:
            return super()._test_speakers()
        finally:
            self.args.reference_turns = REFERENCE_TURNS
            self.open_camera()

    def open_camera(self) -> None:
        if self.camera:
            self.head, self.camera = self.camera(), None

    def phone_down(self) -> None:
        """Quiet starts at once: the phone can be put down while it plays."""
        self.measured_now = True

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
