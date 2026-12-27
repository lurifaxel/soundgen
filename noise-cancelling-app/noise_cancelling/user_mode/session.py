"""Ear mode as a user meets it: one screen at a time, in plain words. Start at `QuietSession`.

It is `live_ears.py` with its lines turned into screens for `window.py`. What differs:
the phone is only asked for when the ears must be measured (and can be left out), a failure ends the run
and says why instead of waiting for a key, and how much the user had to do is counted (`hassle`).
"""

from __future__ import annotations

import re
from collections.abc import Callable

from noise_cancelling.live_ears import ASKED, NOW, LiveEars, _Leave
from noise_cancelling.live_ears_saved import turn_saved
from noise_cancelling.play.keys import TOGGLE
from noise_cancelling.user_mode.fine_tune import FineTune

PHONE_WAIT_SEC = 600.0
MEASURE_AGAIN = ("Still hear it? Measure again", "m")
OFF_BUTTON, ON_BUTTON = ("Turn off", TOGGLE), ("Turn on", TOGGLE)
READY = ("It's there", "")
FINE_TUNE = ("Still hear it? Fine-tune", "f")
SLID = "v "  # a line that says where the slider stands
CONFIRM = ("That's the quietest", "y")
NO_PHONE = ("No phone? Do it by ear", "e")

# Further out or less still, and what is measured there is several dB worse (simulated at 450 Hz).
EAR_TEXT = "Within 2 cm of your ear, and still to 1 cm.\nMove the phone, not your head."
# Screens: name, title, text, buttons as (label, the line it types).
SCREENS = {
    "starting": ("Waking up", "One moment.", []),
    "which_ear": ("Which ear is up?", "Lie as you will sleep.\nOn your back, pick the ear nearer the Mac.",
                  [("Left ear", "l"), ("Right ear", "r")]),
    "how": ("How shall I tune it?", "By ear, you slide until it's quietest.\n"
            "With your phone, you hold it at each ear.", []),  # the buttons come from `run.py`
    "listening": ("Listening", "Stay as you are. I'm finding the hum.", []),
    "waiting": ("Waiting for a hum", "Switch on whatever hums. I'll start by myself.\n"
                "I can't help with rushing air, voices or music.", []),
    "found": ("Found your hum", "", []),
    "testing": ("A few test sounds", "Sit as you usually do.", []),
    "phone": ("Scan with your phone", "Point its camera here, then tap Start microphone.\n"
              "If it warns you, tap Advanced, then continue.", [NO_PHONE]),
    "left": ("Phone to your left ear", EAR_TEXT, []),
    "right": ("Now your right ear", EAR_TEXT, []),
    "ask": ("Is it quieter?", "Press the space bar to hear it without, and again to get it back.",
            [("Yes, leave it", CONFIRM[1]), ("No, let me tune it", "n")]),
    "slide": ("Slide until it's quietest", "", [CONFIRM]),
    "quiet": ("It's quiet now", "Nothing else to do.", [OFF_BUTTON, MEASURE_AGAIN]),
    "off": ("Quiet is off", "Turn it back on whenever you like.", [ON_BUTTON]),
    "paused": ("Paused", "Something got louder, so I stopped. I'll try again in a few minutes.", [OFF_BUTTON]),
    "hum_gone": ("The hum stopped", "I'll carry on when it comes back.", [OFF_BUTTON]),
}
NO_HUM = "I can't hear a steady hum any more."
# What ear mode's reasons for giving up mean to the user.
REASONS = (
    ("no phone", "Your phone never connected. Check it's on the same Wi-Fi as this Mac."),
    ("no steady tone", NO_HUM),
    ("could not be measured", "I couldn't make it quieter. Keep the hum on and the room quiet, and hold the "
                              "phone right at your ear."),
    ("microphone restarted", "Your phone's microphone restarted. Keep its page open and try again."),
    ("louder", "It was getting louder, so I switched off."),
    ("stalled", "Your Mac got too busy. Close some apps and try again."),
    ("distort", "This hum needs more than your speakers can play cleanly."),
)


def plain_reason(words: str) -> str:
    return next((plain for found, plain in REASONS if found in words), f"Something went wrong: {words}")


class QuietSession(LiveEars):
    offers_by_ear = True  # not in bed mode: by ear there are none of the night's limits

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
        self.measured_now = False  # the phone was used on this start, so it is in the user's hand
        self.noise_differs = False
        self.speaker_differs = False
        self.changed = ""  # why what was measured before no longer holds
        self.turned_off = False  # by the user
        self.fine: FineTune | None = None  # two slides on top of saved ears, once asked for
        self.by_ear = False  # the user would do without the phone (`by_ear_screens.py`)
        self.without_phone = None  # that way, once it has been gone (`run.py`)
        self.quiet_after: float | None = None  # seconds from the start until quiet was first on
        self.steps: list[tuple[float, str]] = []  # everything the user had to do
        self.retries = 0

    def put(self, screen: str, **changed: object) -> None:
        title, text, buttons = SCREENS[screen]
        self.screen = screen
        content = {"screen": screen, "title": title, "text": text, "buttons": buttons, **changed}
        if screen in ("left", "right") and self.offers_by_ear:  # the phone page may still be on from last time
            content["buttons"] = [*content["buttons"], NO_PHONE]
        self.show(content)

    def did(self, what: str) -> None:
        self.steps.append((round(self.clock() - self.began, 1), what))

    def heard_words(self, words: str) -> None:
        """A line `live_ears.py` would have printed."""
        print(words, flush=True)  # for the log
        if words.startswith(ASKED):
            self._asked(words)
        elif words.startswith((NOW, "the noise", "one speaker")):
            self._state(words)
        elif words.endswith("so they are measured again."):
            self.changed = ("This hum is new to me, so I'll measure your ears for it." if "another pitch" in words
                            else "Something has moved, so I'll measure your ears again.")
        elif words.startswith("Sit as you will sit"):
            self.put("testing")
        elif again := re.match(r"your (left|right) ear again", words):
            self.retries += 1
            self.put(again[1], title="Once more", text=f"Hold it at your {again[1]} ear, still to within 1 cm.")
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
        elif words.startswith("one speaker is "):  # corrected for, so quiet starts anyway
            self.speaker_differs = True

    def _can_fine_tune(self) -> bool:
        """On saved ears and one tone: turning one tone's timing would not suit another's."""
        saved = not self.measured_now and any(event["kind"] == "reused" for event in self.history)
        return saved and self.fine is None and len(self.rig.frequencies) == 1

    def _put_slide(self) -> None:
        slides = self.fine.slides
        self.put("slide", text=f"Step {slides.done + 1} of {len(slides.slides)}. Go slowly, all the way to both "
                 "ends, then back to the best spot.", slider=slides.shown)

    def _put_quiet(self) -> None:
        if self.fine and not self.fine.slides.over:
            self._put_slide()
        elif self._can_fine_tune():
            self.put("quiet", buttons=[OFF_BUTTON, FINE_TUNE])
        elif self.speaker_differs:
            self.put("quiet", text="Your speakers sound a little different. Measuring again may help.")
        elif self.noise_differs:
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
            self.fine = None
        elif at == "ears" and self._fine_tuning(line):
            return ""
        return super().command(line, at)

    def _fine_tuning(self, line: str) -> bool:
        """Whether `line` belonged to the two slides."""
        if line == FINE_TUNE[1] and self._can_fine_tune():
            self.fine = FineTune()
            self.did("fine-tune")
        elif not self.fine or self.fine.slides.over:
            return False
        elif line.startswith(SLID):
            self.fine.slid(float(line[len(SLID):]))
            return True
        elif line == CONFIRM[1]:
            self.fine.slides.confirm()
            if self.fine.slides.over:
                self._keep_fine_tuning()
        else:
            return False
        self._put_quiet()
        return True

    def _keep_fine_tuning(self) -> None:
        factor = complex(self.fine.slides.best[0])
        self.note("fine tuned", factor=factor)
        if self.store:
            turn_saved(self.store, self.rig.frequencies[0], factor)

    def _steer(self) -> Callable[[list], None]:
        steer = super()._steer()

        def tuned(followers: list) -> None:
            steer(followers)
            while self.fine and not self.fine.slides.over and (line := self.read()) is not None:
                if not self._fine_tuning(line):  # a moving slider says many lines between two readings
                    self.typed_ahead.append(line)
                    break
            if self.fine:
                self.fine.turn(followers)

        return tuned

    def off(self) -> str:
        """Off because the user asked waits for them. Off because it failed ends the run."""
        if not (self.turned_off or self.muted):
            self.why = self.why or "I lost the hum, so I switched off."
            return "q"
        to = super().off()
        self.turned_off = False
        return to

    def leave_if_asked(self, line: str) -> None:
        """Also where the phone is asked for: the user would do without it."""
        if line == NO_PHONE[1] and self.offers_by_ear:
            self.by_ear = True
            self.did("no phone")
            raise _Leave("q")
        super().leave_if_asked(line)

    def sit_sec(self) -> float:
        return 0.0  # the screen says to sit; a pause on top is only waiting

    def _find_tones(self) -> list[float]:
        """The camera opens while the MacBook listens, and is waited for: opening it can stall the sound, which
        must not happen once the speaker test has started to measure the delay."""
        found = super()._find_tones()
        self.open_camera()
        getattr(self.rig, "watch", lambda: None)()  # a stall until here has spoiled nothing
        return found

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
