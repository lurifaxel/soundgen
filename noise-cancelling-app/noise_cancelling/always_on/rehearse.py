"""Run `decide.AlwaysOn` through a made-up few minutes at the desk. Start at `rehearse`.

    python -m noise_cancelling.always_on.rehearse

A hum starts and stops, music plays, a call comes, someone talks, the chair empties and the listener presses
"worse". The sound is made up in samples; the ears are taken to need exactly what `profile.py` guesses, times
`EARS_DIFFER`, so the decibels only show that the right things happen, not what a real room gives.
"""

from __future__ import annotations

import cmath

import numpy as np

from noise_cancelling.always_on.decide import RATE, AlwaysOn, Context
from noise_cancelling.always_on.profile import predicted_knob

HUM = {100.0: 0.01, 150.0: 0.005}  # pitch to amplitude at the microphone
PATH = cmath.rect(0.8, 1.9)
EARS_DIFFER = cmath.rect(1.2, 0.3)  # how far the made-up ears are from the guess
# name, seconds, context, what else is heard
PARTS = (
    ("quiet room", 8, {}, ()),
    ("hum", 20, {}, ("hum",)),
    ("music", 10, {"other_audio": True}, ("hum", "talk")),
    ("hum again", 15, {}, ("hum",)),
    ("call", 10, {"mic_in_use": True}, ("hum", "talk")),
    ("talk in the room", 15, {}, ("hum", "talk")),
    ("hum after talk", 15, {}, ("hum",)),
    ("chair empty", 20, {"face": False}, ("hum",)),
    ("back", 12, {}, ("hum",)),
    ("hum gone", 10, {}, ()),
    ("hum back", 15, {}, ("hum",)),
    ("after worse", 10, {}, ("hum",)),
)


def second(number: int, heard: tuple, rng: np.random.Generator) -> np.ndarray:
    """One second of the room at the microphone, without the Mac's speakers."""
    times = number + np.arange(RATE) / RATE
    sound = 2e-4 * rng.standard_normal(RATE)
    if "hum" in heard:
        sound += sum(a * np.cos(2 * np.pi * hz * times) for hz, a in HUM.items())
    if "talk" in heard:  # bursts of broad sound, a few a second
        sound += 0.02 * rng.standard_normal(RATE) * (np.sin(2 * np.pi * 2.7 * times) > 0.4)
    return sound


def at_ears_db(commands: dict[float, complex], hz: float, time: float) -> float:
    """The change of one hum tone at the made-up ears, around `time`, under what was playing then."""
    near = min(commands, key=lambda f: abs(f - hz), default=None)
    if near is None or abs(near - hz) > 1.0:
        return 0.0
    command = commands[near] * np.exp(2j * np.pi * (near - hz) * time)
    needed = predicted_knob("stand-in", hz) * EARS_DIFFER * -HUM[hz] / PATH
    return float(20 * np.log10(max(abs(1.0 - command / needed), 1e-3)))


def rehearse(app: AlwaysOn | None = None, seed: int = 0) -> list[dict]:
    """One row per second: the part, what was played and why it was silent."""
    app = app or AlwaysOn(path=lambda hz: PATH, largest=0.06)
    rng = np.random.default_rng(seed)
    rows, commands, number = [], {}, 0
    for name, seconds, context, heard in PARTS:
        for i in range(seconds):
            times = number + np.arange(RATE) / RATE
            played = sum((np.real(PATH * c * np.exp(2j * np.pi * hz * times)) for hz, c in commands.items()),
                         np.zeros(RATE))
            change = {hz: at_ears_db(commands, hz, number + 0.5) for hz in HUM} if "hum" in heard else {}
            worse = name == "after worse" and i == 0
            commands = app.step(second(number, heard, rng) + played, Context(**context, worse=worse))
            rows.append({"part": name, "second": i, "commands": commands, "why": app.silent_because,
                         "change_db": change})
            number += 1
    return rows


def main() -> None:
    rows = rehearse()
    for name, seconds, _, _ in PARTS:
        part = [r for r in rows if r["part"] == name]
        playing = [r for r in part if r["commands"]]
        change = ", ".join(f"{hz:g} Hz {db:+.0f} dB" for hz, db in part[-1]["change_db"].items())
        print(f"{name:18}{seconds:3d} s  playing {len(playing):2d} s  {change:28} {part[-1]['why']}")


if __name__ == "__main__":
    main()
