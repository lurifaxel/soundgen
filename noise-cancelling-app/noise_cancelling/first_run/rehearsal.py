"""A made-up room that stands in for the hardware, to rehearse a session or test it.

The noise comes from one place, the speakers and ears are those of `simulate_ears.Scene`, and the
phone is wherever the latest prompt asked for it. Time passes without waiting. Faults that happen
on a desk can be switched on.
"""

from __future__ import annotations

import cmath
import math
import re
from dataclasses import replace

import numpy as np

from noise_cancelling.first_run.phone_spot import CLOCK_PPM, clock_rates
from noise_cancelling.room.echoes import sound_at
from noise_cancelling.room.head import Head
from noise_cancelling.simulate_calibration import MAC_MICROPHONE
from noise_cancelling.simulate_ears import Scene

TONES_HZ = (150.0, 300.0)
NOISE_AT = (0.8, 0.5, 1.1)
SHOULDER = (0.18, -0.02, -0.14)  # from the middle of the head, where the phone may rest
HARMONIC = 0.3  # share of a tone that comes out an octave up, at HARMONIC_AT, when the speakers distort
HARMONIC_AT = 0.02  # it grows with the level
NOISE_LEVEL = 0.004  # as heard near the head: about as loud there as a test tone
# What a prompt can ask the head to do, and which way that is.
WAYS = {"to your right": (1, 0, 0), "to your left": (-1, 0, 0), "towards the screen": (0, 1, 0),
        "away from the screen": (0, -1, 0)}
FAULTS = ("no noise", "left speaker dead", "right speaker dead", "phone silent once", "phone not moved",
          "something moved", "speakers distort")


class SimulatedRig:
    def __init__(self, faults: tuple[str, ...] = (), *, reading_error: float = 0.01, seed: int = 1) -> None:
        unknown = set(faults) - set(FAULTS)
        if unknown:
            raise ValueError(f"unknown faults: {', '.join(sorted(unknown))}")
        self.faults = set(faults)
        self.reading_error = reading_error
        self.rng = np.random.default_rng(seed)
        self.scene = Scene()
        self.seat = np.array(self.scene.head.center)
        self.shift = np.zeros(3)  # of the head from the seat
        self.reference = np.zeros(3)  # where the made-up camera measures from
        self.now = 0.0
        self.frequencies: list[float] = []
        self.side = 0  # which ear the phone is at
        self.moved_object = 1.0 + 0j  # on the speakers' way to the MacBook microphone
        self.commands = np.zeros((0, 2), dtype=complex)
        self.drifts = np.zeros(0)
        self.drift = 2.0 * math.pi * 0.02  # the noise against the Mac's clock, rad/s

    def ask(self, prompt: str) -> str:
        """Do what the prompt asks: move the phone or the head."""
        self._move_head(prompt)
        if "something moved" in self.faults and "Put the phone down" in prompt:
            self.moved_object = 1.4 * cmath.exp(0.5j)  # the speakers now sound different at the MacBook
        if "phone not moved" not in self.faults and ("LEFT" in prompt or "RIGHT" in prompt):
            self.side = 0 if "LEFT" in prompt else 1
        elif "on your shoulder" in prompt:
            self.side = 2
        self.now += 5.0
        return ""

    def offset(self) -> np.ndarray:
        return self.shift - self.reference

    def restart(self) -> None:
        self.reference = self.shift.copy()

    def _move_head(self, prompt: str) -> None:
        asked = re.search(r"Move your head about (\d+) cm (" + "|".join(WAYS) + ")", prompt)
        if asked:
            self._place_head(int(asked[1]) / 100.0 * np.array(WAYS[asked[2]]))
        elif "sit as before" in prompt:
            self._place_head(np.zeros(3))

    def _place_head(self, shift: np.ndarray) -> None:
        self.shift = shift
        self.scene = replace(self.scene, head=Head(tuple(self.seat + shift)))
        self._paths = [self._hear(frequency) for frequency in self.frequencies]

    def find_tones(self, listen_sec: float, max_tones: int) -> list[float]:
        self.now += listen_sec
        if "no noise" in self.faults:
            raise SystemExit("no steady tone to cancel")
        self.frequencies = list(TONES_HZ[:max_tones])
        self.tuned = np.zeros(len(self.frequencies))
        self.commands = np.zeros((len(self.frequencies), 2), dtype=complex)
        self.drifts = np.zeros(len(self.frequencies))
        self._paths = [self._hear(frequency) for frequency in self.frequencies]
        return self.frequencies

    def retune(self, drifts: list[float]) -> None:
        self.tuned = self.tuned + np.array(drifts)
        pairs = zip(self.frequencies, drifts, strict=True)
        self.frequencies = [tone + drift / (2.0 * math.pi) for tone, drift in pairs]  # as `Rig.retune` does

    def play(self, commands: np.ndarray, drifts: np.ndarray | None = None) -> None:
        self.commands = np.array(commands, dtype=complex)
        self.drifts = np.zeros(len(self.frequencies)) if drifts is None else np.array(drifts)

    def mac_tones(self, seconds: float) -> tuple[np.ndarray, float]:
        return self._heard(0), self.now

    def phone_tones(self) -> tuple[np.ndarray, float, float]:
        self.now += 1.0
        if "phone silent once" in self.faults:
            self.faults.remove("phone silent once")
            raise RuntimeError("the phone did not report the tones")
        return self._heard(1 + self.side) * self._clock(), self.now, 1.0

    def phone_latest(self) -> tuple[np.ndarray, float]:
        """The phone where it was last put, without waiting."""
        return self._heard(1 + self.side) * self._clock(), self.now

    def _clock(self) -> np.ndarray:
        """The phone's clock is its own: it runs off the Mac's by what was measured on the desk."""
        rates = np.array(clock_rates(self.frequencies, CLOCK_PPM))
        return np.exp(1j * (rates * self.now + 2.0))

    def sleep(self, seconds: float) -> None:
        self.now += seconds

    def _distortion(self, i: int) -> np.ndarray:
        """What the speakers add at tone `i` from a tone an octave below."""
        extra = np.zeros(2, dtype=complex)
        if "speakers distort" in self.faults:
            for j, frequency in enumerate(self.frequencies):
                if abs(2.0 * frequency - self.frequencies[i]) < 1.0:
                    below = self.commands[j] * cmath.exp(1j * self.drifts[j] * self.now)
                    extra += HARMONIC * below**2 / HARMONIC_AT
        return extra

    def ears(self, frequency_index: int) -> np.ndarray:
        """The truth at both ears: rows are ears; columns noise, left speaker, right speaker."""
        return self._paths[frequency_index][1:3]

    def _hear(self, frequency_hz: float) -> np.ndarray:
        """Rows: Mac microphone, left ear, right ear, shoulder. Columns: noise, left speaker, right speaker."""
        scene = self.scene
        places = np.vstack([MAC_MICROPHONE, scene.head.ears(), np.array(scene.head.center) + SHOULDER])
        sources = np.vstack([NOISE_AT, scene.speakers])
        sound = sound_at(sources, places, scene.head, scene.room, frequency_hz)
        center = self.seat  # levels are set for the seat, and do not follow the head
        sound[:, 0] *= NOISE_LEVEL * np.linalg.norm(sources[0] - center)
        sound[:, 1:] *= np.linalg.norm(sources[1:].mean(axis=0) - center) / 2.0
        for column, side in ((1, "left"), (2, "right")):
            if f"{side} speaker dead" in self.faults:
                sound[:, column] = 0.0
        return sound

    def _heard(self, place: int) -> np.ndarray:
        values = []
        for i, paths in enumerate(self._paths):
            noise = paths[place, 0] * cmath.exp(1j * (self.drift - self.tuned[i]) * self.now)
            played = self.commands[i] * cmath.exp(1j * self.drifts[i] * self.now) + self._distortion(i)
            wrong = complex(*self.rng.standard_normal(2)) / math.sqrt(2.0)
            change = self.moved_object if place == 0 else 1.0
            error = self.reading_error * abs(paths[place, 0]) * wrong
            values.append(noise + change * paths[place, 1:] @ played + error)
        return np.array(values)
