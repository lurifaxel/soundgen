"""Always-on in the window: what `scripts/always_on.py --ui` says, as a screen. Start at `screen_of`.

The script prints the state it is in, one line per change. It is shown here in plain words, with its own
sliders, a button for on and off, and one that goes on to tune with the phone.
"""

from __future__ import annotations

import sys

from noise_cancelling.paths import APP_ROOT
from noise_cancelling.play.keys import TOGGLE
from noise_cancelling.user_mode.beside import BESIDE

IMPROVE = ("Phone at your ears, and more", "improve")  # the window's own: it stops always-on and asks how (`run.py`)
SLIDERS = ("Improve with sliders", "f")  # the script's: they are set while it goes on cancelling
YES, NO = ("Yes, it's quieter", "y"), ("No", "n")
FOR_MINUTES = 60 * 24 * 365  # always on: until the window closes
TITLES = {"starting": "Waking up", "listening": "Listening", "cancelling": "Cancelling", "off": "Quiet is off",
          "paused": "Paused"}
SCREEN_NAMES = {"cancelling": "quiet", "off": "off"}  # the others keep their state's name
LISTENING = "I quiet low, steady hums. A new one takes about 20 seconds."


def command(options: list[str]) -> list[str]:
    camera = ["--no-camera"] if "--no-camera" in options else []
    return [sys.executable, str(APP_ROOT / "scripts" / "always_on.py"), "--ui", "--minutes", str(FOR_MINUTES),
            *camera]


def screen_of(said: dict) -> dict:
    """The window's screen for one line of the script's."""
    state = said.get("state", "starting")
    slider = said.get("sliders")
    theirs = [tuple(button) for button in said.get("buttons") or []]
    screen = {"screen": SCREEN_NAMES.get(state, state), "title": TITLES.get(state, state), "text": _words(said)}
    if slider:
        return {**screen, "screen": "slide", "title": slider["title"], "text": slider["text"], "buttons": theirs,
                "slider": slider["id"], "at": slider["at"], "mark": False}
    switch = ("Turn on" if state == "off" else "Turn off", TOGGLE)
    theirs = [SLIDERS if button[1] == SLIDERS[1] else button for button in theirs]
    if said.get("ask"):  # one question at a time, and they all fit
        return {**screen, "buttons": [YES, NO, switch, BESIDE, IMPROVE]}
    return {**screen, "buttons": [BESIDE, *theirs, switch, IMPROVE]}  # the strongest way first


def _words(said: dict) -> str:
    lines = [_tone(tone) for tone in said.get("tones") or []]
    if said.get("place"):
        lines.append(f"Place: {said['place']}")
    if said.get("note"):
        lines.append(said["note"])
    elif said.get("state") == "listening":
        lines.append(LISTENING)
    if said.get("ask"):
        lines.append("Is it quieter?")
    return "\n".join(lines)


def _tone(tone: dict) -> str:
    quieter = tone.get("db_quieter")
    words = f"{tone['hz']:.0f} Hz hum"
    return words if quieter is None else f"{words}: about {quieter:.0f} dB quieter (estimated)"
