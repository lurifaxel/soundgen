"""A desk that stands in for the hardware, under the real code: sound devices and the phone app.

`Desk` is the air between the speakers and the microphones. `stream` is what `sounddevice.Stream`
would be, run in real time, and `FakePhone` does what the phone app does: it follows the server's
commands, reports tone readings on its own clock and uploads raw recordings.
"""

from __future__ import annotations

import cmath
import json
import math
import threading
import time
import urllib.request
from types import SimpleNamespace

import numpy as np

from noise_cancelling.listen.readings import demodulate

RATE = 48_000
BLOCK = 480
PHONE_RATE = RATE // 6  # as the app analyses
# What each microphone hears of the left and right speaker: (gain, delay in samples).
SPEAKERS = {"mac": ((0.8, 500), (0.75, 560)), "left": ((0.3, 700), (0.15, 820)), "right": ((0.15, 830), (0.3, 690)),
            "by the noise": ((0.03, 900), (0.02, 950))}
# And of the noise, per tone: level and angle.
HUM_HZ = (150.02, 300.04)  # a little off, as a second speaker's clock would be
HUM = {"mac": ((0.008, 0.3), (0.004, 1.0)), "left": ((0.006, 2.0), (0.003, -1.0)),
       "right": ((0.007, -2.0), (0.0035, 0.5)),
       "by the noise": ((0.03, 1.5), (0.015, -0.5))}


class Desk:
    def __init__(self, seed: int = 1) -> None:
        self.rng = np.random.default_rng(seed)
        self.played = np.zeros((RATE * 600, 2), dtype=np.float32)
        self.phone = np.zeros(RATE * 600, dtype=np.float32)  # what the phone's microphone heard
        self.heard = 0  # samples so far
        self.phone_at = "left"
        self.noise_on = True
        self.more_delay = 0  # samples of sound kept in hand beyond the usual: a large buffer
        self.stalls_due = 0  # stalls as on the real Mac on 31 December: the stamps jump, nothing is dropped
        self.stamps_off = 0.0

    def ask(self, prompt: str) -> str:
        """Do what the prompt asks: move the phone."""
        if prompt.startswith("Problem"):
            return "q"  # stop and let the test say what went wrong, rather than retry for ever
        if "LEFT" in prompt or "RIGHT" in prompt:
            self.phone_at = "left" if "LEFT" in prompt else "right"
        return ""

    def at(self, place: str, start: int, count: int) -> np.ndarray:
        n = np.arange(start, start + count)
        sound = 1e-5 * self.rng.standard_normal(count)
        for hz, (level, angle) in zip(HUM_HZ, HUM[place], strict=True):
            sound += self.noise_on * level * np.cos(2.0 * math.pi * hz * n / RATE + angle)
        for speaker, (gain, delay) in enumerate(SPEAKERS[place]):
            then = n - delay - self.more_delay
            sound[then >= 0] += gain * self.played[then[then >= 0], speaker]
        return sound.astype(np.float32)

    def step(self, callback) -> None:
        start = self.heard
        indata = self.at("mac", start, BLOCK)[:, None]
        outdata = np.zeros((BLOCK, 2), dtype=np.float32)
        self.phone[start : start + BLOCK] = self.at(self.phone_at, start, BLOCK)  # delays exceed a block
        at = 1.0 + start / RATE  # stamped as a sound system would, with the delay to the MacBook microphone
        if self.stalls_due:
            self.stalls_due -= 1
            self.stamps_off += 0.015
        played = at + (SPEAKERS["mac"][0][1] + self.more_delay) / RATE
        stamps = SimpleNamespace(inputBufferAdcTime=at + self.stamps_off, outputBufferDacTime=played + self.stamps_off)
        callback(indata, outdata, BLOCK, stamps, None)
        self.played[start : start + BLOCK] = outdata
        self.heard = start + BLOCK


class Stream:
    """`sounddevice.Stream` on a `Desk`, keeping real time."""

    def __init__(self, desk: Desk, callback) -> None:
        self.desk, self.callback = desk, callback
        self.running = False
        self.thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self.running = True
        self.thread.start()

    def stop(self) -> None:
        self.running = False
        self.thread.join(timeout=5)

    def close(self) -> None:
        pass

    def _run(self) -> None:
        began, first = time.monotonic(), self.desk.heard
        while self.running:
            if (self.desk.heard - first) / RATE > time.monotonic() - began:
                time.sleep(BLOCK / RATE / 2)
                continue
            self.desk.step(self.callback)


class SoundDevices:
    """The parts of the `sounddevice` module that finding and opening the MacBook's audio uses."""

    DEVICES = ({"name": "MacBook Pro Microphone", "max_input_channels": 1, "max_output_channels": 0},
               {"name": "MacBook Pro Speakers", "max_input_channels": 0, "max_output_channels": 2})

    def __init__(self, desk: Desk) -> None:
        self.desk = desk

    def query_devices(self, index: int | None = None):
        return list(self.DEVICES) if index is None else self.DEVICES[index]

    def Stream(self, *, callback, **how) -> Stream:  # noqa: N802
        self.desk.more_delay = int(0.93 * RATE) if how.get("blocksize", 0) >= 2048 else 0
        return Stream(self.desk, callback)


class FakePhone:
    """Follows the server's commands as the app does."""

    CLOCK_START = 12_345  # the phone's sample count is its own

    def __init__(self, desk: Desk, url: str) -> None:
        self.desk, self.url = desk, url
        self.running = True
        self.command = ""
        self.tones: list[float] = []
        self.capture: tuple[dict, int] | None = None  # what was asked for, and from which sample
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def close(self) -> None:
        self.running = False
        self.thread.join(timeout=5)

    def _run(self) -> None:
        while self.running:
            self._follow()
            if self.tones and self.desk.heard > RATE // 2:
                self._report()
            if self.capture and self.desk.heard >= self.capture[1] + self._samples(self.capture[0]):
                self._upload()
            time.sleep(0.08)

    def _follow(self) -> None:
        with self._open("/api/state") as response:
            command = json.load(response)["current_command"]
        if command["command_id"] == self.command or command["kind"] != "enable_mic_meter":
            return
        self.command = command["command_id"]
        self.tones = command["target_tone_frequencies_hz"]
        raw = command.get("raw_capture")
        self.capture = (raw, self.desk.heard) if raw else None

    def _report(self) -> None:
        size = int(0.4 * PHONE_RATE)
        end = self.desk.heard // 6
        window = self.desk.phone[(end - size) * 6 : end * 6 : 6]
        start = end - size + self.CLOCK_START
        tones = []
        for hz in self.tones:
            phasor = demodulate(window, PHONE_RATE, hz, start)
            tones.append({"target_frequency_hz": hz, "magnitude_dbfs": 20.0 * math.log10(abs(phasor) + 1e-12),
                          "reference_phase_deg": math.degrees(cmath.phase(phasor))})
        self._post("/api/tone-bank", {"sample_clock_id": "fake", "window_start_sample": start,
                                      "window_sample_rate_hz": PHONE_RATE, "window_sec": size / PHONE_RATE,
                                      "tones": tones})

    def _samples(self, raw: dict) -> int:
        return int(raw["target_duration_sec"] * RATE)

    def _upload(self) -> None:
        raw, start = self.capture
        self.capture = None
        samples = self.desk.phone[start : start + self._samples(raw)]
        self._post("/api/phone-raw-audio", {"capture_id": raw["capture_id"], "label": raw["label"],
                                            "sample_rate": RATE, "samples": samples.tolist()})

    def _post(self, path: str, payload: dict) -> None:
        self._open(path, json.dumps(payload).encode()).close()

    def _open(self, path: str, data: bytes | None = None):
        return urllib.request.urlopen(urllib.request.Request(f"{self.url}{path}", data=data), timeout=5)
