"""What the window shows, worked out from the run's events. Start at `State.take`.

The run already writes each prompt and message to `events.jsonl`, so the window reads that and
answers by typing, as a person would in the terminal. Nothing here touches the run or Tk.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

SIDES = ("left", "right")
EAR_RESULT = re.compile(r"^(left|right) ear: (-?[\d.]+) dB quieter")
HOLD = re.compile(r"at your (LEFT|RIGHT) ear")
TONES = "the MacBook hears "


@dataclass
class Choice:
    """A button, and the line it types."""

    label: str
    line: str


@dataclass
class State:
    title: str = "Starting"
    detail: str = "Getting ready."
    choices: list[Choice] = field(default_factory=list)  # empty while there is nothing to press
    asks_text: bool = False  # the choice takes what is typed in the box
    ear: str = ""  # the ear to hold the phone at, while asked to
    reductions: dict[str, float] = field(default_factory=dict)
    cancelling: bool | None = None  # None until the on and off switch is there
    messages: list[str] = field(default_factory=list)
    finished: bool = False
    by_hand: bool | None = None  # how the switch was last set, once it is there
    spot: str = ""  # where live mode with ears keeps quiet: "at the phone", "at the ears, …" or "off"

    def take(self, event: dict) -> None:
        kind = event.get("kind")
        if kind == "prompt":
            self._prompt(event["words"])
        elif kind == "answer":
            self._answered(event["prompt"])
        elif kind == "say":
            self.say(event["words"])
        elif kind == "key_poll" and self.cancelling is None and self.by_hand is not None:
            self._switched(self.by_hand)  # playing again after a question, such as about the volume

    def say(self, words: str) -> None:
        if words.startswith("warning:") and words in self.messages:
            return  # printed, and also an event
        self.messages.append(words)
        result = EAR_RESULT.match(words)
        if result:
            self.reductions[result[1]] = float(result[2])
        elif words in ("anti-tones ON", "anti-tones OFF"):
            self._switched(words.endswith("ON"))
        elif words.startswith(TONES):
            self.detail = words[0].upper() + words[1:] + "."

    def live_line(self, line: str) -> None:
        """A line `scripts/live_cancel.py` printed. It has no events, so this is all there is."""
        if line.startswith(("now: ", "asked: ")):
            self._ears_line(line)
            return
        if self.spot and line.startswith("cancelling "):
            self.cancelling = not line.startswith("cancelling OFF")
            self.title = f"Quiet {self.spot}" if self.cancelling else "Cancelling is OFF"
        elif line.startswith("cancelling "):
            on = line != "cancelling OFF"
            self.cancelling = on
            self.title = "Cancelling is ON" if on else "Cancelling is OFF"
            self.detail = "Keep the phone by your ear: the quiet spot is at the phone."
            self.choices = [Choice("Turn cancelling off" if on else "Turn cancelling on", ""), Choice("Finish", "q")]
        if not line.startswith(("what the system", "saved ")):
            self.messages.append(line)

    def _ears_line(self, line: str) -> None:
        """Live mode with `--ears`: where it is quiet now, or what it asks for. See `live_ears.py`."""
        if line.startswith("asked: "):
            self.title, self.cancelling = "Your turn", None
            self.detail = re.sub(r",? (and |then )?press Enter(?=[:.,])", "", line.removeprefix("asked: "))
            self.choices = [Choice("Ready", ""), Choice("Back to the phone", "p"), Choice("Finish", "q")]
            return
        self.spot = line.removeprefix("now: ")
        self.cancelling = self.spot != "off"
        self.title = f"Quiet {self.spot}" if self.cancelling else "Cancelling is OFF"
        at_ears = self.spot.startswith("at the ears")
        self.detail = ("The camera moves the aim with your head." if at_ears else
                       "The quiet spot is at the phone.")
        self.choices = [Choice("Turn off" if self.cancelling else "Turn on", ""),
                        Choice("To the phone", "p") if at_ears else Choice("To my ears", "e"),
                        Choice("Both ears", "b"), Choice("Left", "l"), Choice("Right", "r"),
                        *([Choice("Check ears", "c"), Choice("Aim again", "a")] if at_ears else []),
                        Choice("Finish", "q")]

    def end(self, stopped: str) -> None:
        """The run is over. `stopped` says why, "" if it ran to the end."""
        self.title = "Stopped" if stopped else "Done"
        self.detail = f"The sound is off. {stopped}".strip() if stopped else "The run is finished and the sound is off."
        self.choices, self.ear, self.asks_text = [], "", False
        self.cancelling, self.finished = None, True

    def _switched(self, on: bool) -> None:
        self.cancelling = self.by_hand = on
        self.title = "Cancelling is ON" if on else "Cancelling is OFF"
        self.detail = "Sit and listen. Switch it off and on to hear the difference."
        self.choices = [Choice("Turn cancelling off" if on else "Turn cancelling on", ""),
                        Choice("Finish", "q")]

    def _answered(self, prompt: str) -> None:
        self.choices, self.ear, self.asks_text = [], "", False
        self.title, self.detail = "Working", "Keep still."
        if prompt.startswith("Now listen"):
            self.detail = "Starting the anti-tones."

    def _prompt(self, words: str) -> None:
        self.detail, self.ear, self.asks_text, self.cancelling = words, "", False, None
        if words.startswith("Problem"):
            self.title, self.choices = "That did not work", _problem_choices(words)
        elif "(Enter to skip)" in words:
            self.title, self.asks_text = "About this run", True
            self.detail = words.replace(" (Enter to skip)", "")
            self.choices = [Choice("Continue", "")]
        else:
            held = HOLD.search(words)
            self.ear = held[1].lower() if held else ""
            self.title = f"Hold the phone at your {held[1]} ear" if held else "Your turn"
            # The terminal's words for the key are the button's here.
            self.detail = re.sub(r",? (and |then )?press Enter(?=[:.,])", "", words)
            self.choices = [Choice("Ready", "")]
            if "q to stop" in words:
                self.choices.append(Choice("Stop", "q"))


def _problem_choices(words: str) -> list[Choice]:
    if "press Enter to stop" in words:
        return [Choice("Go on anyway", "c"), Choice("Stop", "")]
    anyway = [Choice("Go on anyway", "c")] if "c to go on anyway" in words else []
    return [Choice("Try again", ""), *anyway, Choice("Stop", "q")]
