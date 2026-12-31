"""A made-up Mac, iPhone and room in made-up time, to rehearse `mic_check.py`. Start at `MadeUp`.

The iPhone has its own clock and its sound arrives late. `fault` makes it do what would fail the check:
`fade` turns a steady hum down, `drop` stops sending when held, `slow` sends very late.
"""

from __future__ import annotations

import numpy as np

from noise_cancelling.phone.mac_mic import RATE, MacMicPhone
from noise_cancelling.phone.mic_check import Bench
from noise_cancelling.play.players import ToneSet

FAULTS = ("fade", "drop", "slow")
BLOCK = 480
OUT_LATE = 1440  # samples from asking the speakers to the sound in the air
PPM = 40.0  # the iPhone's clock against the Mac's
PATHS = {"iphone": (0.25, 700), "mac": (0.5, 250)}  # what each hears of the speakers: gain, delay in samples
ARRIVES_LATE = {"iphone": 0.12, "mac": 0.02}  # seconds after the sound until the program has it


class MadeUp:
    def __init__(self, fault: str = "", say=print, seed: int = 1) -> None:
        self.fault, self.say = fault, say
        self.rng = np.random.default_rng(seed)
        self.air = np.zeros(RATE * 400)
        self.now = 0  # samples
        self.noise, self.anti = ToneSet(RATE, 4), ToneSet(RATE, 1)
        self.heard: dict = {}
        self.done = {"iphone": 0, "mac": 0}  # samples each microphone has delivered
        self.held = False
        mics = {name: MacMicPhone(self._opener(name), clock=self.clock, sleep=self.sleep) for name in PATHS}
        self.bench = Bench(mics["iphone"], mics["mac"], self.noise, self.anti, say, self.wait, self.clock,
                           self.sleep)

    def _opener(self, name: str):
        def open_input(heard):
            self.heard[name] = heard

        return open_input

    def clock(self) -> float:
        return self.now / RATE

    def wait(self, prompt: str) -> None:
        self.say(prompt)
        self.held = True

    def sleep(self, seconds: float) -> None:
        for _ in range(max(1, round(seconds * RATE / BLOCK))):
            sound = self.noise.render(BLOCK)[:, 0] + self.anti.render(BLOCK)[:, 0]
            self.air[self.now + OUT_LATE : self.now + OUT_LATE + BLOCK] = sound
            self.now += BLOCK
            for name in self.heard:
                self._deliver(name)

    def _deliver(self, name: str) -> None:
        rate = 1.0 + (PPM * 1e-6 if name == "iphone" else 0.0)
        late = 0.6 if self.fault == "slow" and name == "iphone" else ARRIVES_LATE[name]
        ready = int((self.now - late * RATE) * rate)
        while ready - self.done[name] >= BLOCK:
            gain, delay = PATHS[name]
            at = np.arange(self.done[name], self.done[name] + BLOCK) / rate - delay
            sound = gain * np.interp(at, np.arange(max(int(at[0]) - 1, 0), max(int(at[-1]) + 3, 2)),
                                     self.air[max(int(at[0]) - 1, 0) : max(int(at[-1]) + 3, 2)], left=0.0)
            if name == "iphone":
                sound = self._spoil(sound)
            floor = 3e-4 * self.rng.standard_normal(BLOCK)
            silent = self.fault == "drop" and self.held and name == "iphone"
            self.heard[name](np.zeros(BLOCK) if silent else sound + floor, False)
            self.done[name] += BLOCK

    def _spoil(self, sound: np.ndarray) -> np.ndarray:
        if self.fault == "fade":  # down 8 dB over the first 40 s
            return sound * 10 ** (-min(self.now / RATE, 40.0) / 5 / 20)
        return sound
