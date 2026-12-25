"""The same run on the practice desk, for trying the window: no hardware and no sound.

The practice person moves the made-up phone when asked, and the answers come from the window.
Time is made up, except while listening, where each look for a key press takes a moment.
"""

from __future__ import annotations

import select
import sys
import tempfile
from pathlib import Path

from noise_cancelling.first_run.listen import typed
from noise_cancelling.first_run.run import main as first_run
from noise_cancelling.practice.hardware import install
from noise_cancelling.practice.person import Person
from noise_cancelling.practice.phone_app import PhoneApp
from noise_cancelling.practice.run import REFERENCES, make_world
from noise_cancelling.practice.scenarios import SCENARIOS

LOOK_SEC = 0.3


def main(options: list[str]) -> None:
    scenario = SCENARIOS["baseline"]
    work = Path(tempfile.mkdtemp(prefix="window-practice-"))
    world = make_world(scenario, 1, REFERENCES)
    phone = PhoneApp(world, work / "server")
    person = Person(world, phone, scenario.events())
    install(world, phone)

    def ask(prompt: str) -> str:
        print(prompt, flush=True)
        answer = input()
        person.ask(prompt)  # moves the phone and lets the time pass
        return answer

    def key() -> str | None:
        select.select([sys.stdin], [], [], LOOK_SEC)
        return typed()

    first_run(["--sessions", str(work / "sessions"), "--server-root", str(work), *options], ask=ask, key=key)


if __name__ == "__main__":
    main(sys.argv[1:])
