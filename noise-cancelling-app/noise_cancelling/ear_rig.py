"""What a calibration needs from the hardware: two speakers, the Mac microphone and the phone."""

from __future__ import annotations

import cmath
import time

import numpy as np

from noise_cancelling.listen.readings import measurement_from_telemetry
from noise_cancelling.listen.tones import find_tones
from noise_cancelling.phone.client import Phone
from noise_cancelling.play.mac_audio import SAMPLE_RATE, MacAudio
from noise_cancelling.solve.calibrate import wait_for_reading

SETTLE_SEC = 0.8


class Rig:
    def __init__(self, mac: MacAudio, phone: Phone) -> None:
        self.mac = mac
        self.phone = phone
        self.frequency_hz = 0.0
        self.phone_clock = ""

    def find_tone(self, listen_sec: float) -> float:
        """The strongest steady tone the MacBook hears. Everything after works on this one."""
        time.sleep(listen_sec)
        found = find_tones(self.mac.recent(listen_sec)[0], SAMPLE_RATE, max_tones=1)
        if not found:
            raise SystemExit("no steady tone to cancel")
        self.frequency_hz = found[0]["frequency_hz"]
        return self.frequency_hz

    def play(self, commands: np.ndarray, drift: float = 0.0) -> None:
        """Play `commands` (left, right), turning at `drift` rad/s from the tone."""
        frequency = self.frequency_hz + drift / (2.0 * cmath.pi)
        player = self.mac.player
        player.align(0, frequency)
        player.set_balance(0, commands[0], commands[1])
        player.set(0, frequency, 1.0, 0.0)

    def mac_tone(self, seconds: float) -> tuple[complex, float]:
        return self.mac.tone(self.frequency_hz, seconds)

    def phone_tone(self) -> tuple[complex, float, float]:
        """The tone at the phone from a window that started after now: phasor, time, length."""
        self.phone.listen_for([self.frequency_hz])
        first = wait_for_reading(self.phone, [self.frequency_hz])[1]
        bank, _ = wait_for_reading(self.phone, [self.frequency_hz], first + SETTLE_SEC)
        shared = {k: v for k, v in bank.items() if k != "tones"}
        reading = measurement_from_telemetry({**shared, **bank["tones"][0]})
        if self.phone_clock and reading.clock_id != self.phone_clock:
            raise RuntimeError("the phone microphone restarted: run again")
        self.phone_clock = reading.clock_id
        return reading.phasor, reading.time_sec, float(bank["window_sec"])

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)
