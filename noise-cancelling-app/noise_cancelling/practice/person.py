"""Who sits at the desk: answers the prompts, moves the phone, and does the things that go wrong.

What they would see on the screen is kept, with the time of each line.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from noise_cancelling.first_run.rehearsal import WAYS
from noise_cancelling.practice.phone_app import PhoneApp
from noise_cancelling.practice.world import World

MOVE_SEC = 6.0  # to move the phone and press Enter
PRESS_SEC = 2.0


@dataclass
class Event:
    """Something that happens: `after_sec` after the `nth` time a prompt contains `prompt`."""

    prompt: str
    what: Callable[[World, PhoneApp], None]
    after_sec: float = 0.0
    nth: int = 1
    words: str = ""  # for the record of what happened


@dataclass
class Person:
    world: World
    phone: PhoneApp
    events: list[Event] = field(default_factory=list)
    retries: int = 2  # times they press Enter at the same problem before giving up or going on
    quits: bool = False  # then stop, even where they could go on anyway
    screen: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.seen: dict[int, int] = {}
        self.problems: dict[str, int] = {}
        self.due: list[tuple[float, Event]] = []
        self.world.listeners.append(self._happen)

    def show(self, words: str) -> None:
        self.screen.append(f"{self.world.now:6.1f}  {words}")

    def ask(self, prompt: str) -> str:
        self.show(prompt)
        for i, event in enumerate(self.events):
            if event.prompt in prompt:
                self.seen[i] = self.seen.get(i, 0) + 1
                if self.seen[i] == event.nth:
                    self.due.append((self.world.now + event.after_sec, event))
        answer, seconds = self._answer(prompt)
        self.world.advance(seconds)
        if answer:
            self.show(f"> {answer}")
        return answer

    def _answer(self, prompt: str) -> tuple[str, float]:
        if prompt.startswith("Problem"):
            step = prompt.split(":")[0]
            self.problems[step] = self.problems.get(step, 0) + 1
            if self.problems[step] < self.retries:
                return "", PRESS_SEC
            can_go_on = "c to go on anyway" in prompt and not self.quits
            return ("c" if can_go_on else "q"), PRESS_SEC
        asked = re.search(r"Move your head about (\d+) cm (" + "|".join(WAYS) + ")", prompt)
        if asked:
            self.world.head = int(asked[1]) / 100.0 * np.array(WAYS[asked[2]], dtype=float)
            return "", MOVE_SEC
        if "sit as before" in prompt.lower() or "Sit as before" in prompt:
            self.world.head = np.zeros(3)
        for side in ("LEFT", "RIGHT"):
            if f"at your {side} ear" in prompt:
                self.world.phone_at = side.lower()
                return "", MOVE_SEC
        if "Put the phone down" in prompt:
            self.world.phone_at = "desk"
            return "", MOVE_SEC
        return "", PRESS_SEC

    def _happen(self) -> None:
        while self.due and min(self.due, key=lambda d: d[0])[0] <= self.world.now:
            first = min(self.due, key=lambda d: d[0])
            self.due.remove(first)
            first[1].what(self.world, self.phone)
            if first[1].words:
                self.show(f"** {first[1].words} **")
