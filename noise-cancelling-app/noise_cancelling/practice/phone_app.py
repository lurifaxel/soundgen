"""The phone app and the phone server in one, inside the session's process.

It follows commands as the app does: reports each tone's level and angle from a window of its own
microphone on its own clock, and records raw sound when asked. A locked phone does neither.
"""

from __future__ import annotations

import cmath
import json
import math
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from noise_cancelling.listen.readings import demodulate
from noise_cancelling.practice import measured
from noise_cancelling.practice.world import RATE, RING, World

PHONE_RATE = RATE // 6
WINDOW_SEC = 0.4
REPORT_EVERY_SEC = 0.1
TAKES_UP_SEC = 0.15  # from a command being sent to the app acting on it
CLOCK_START = 12_345


class PhoneApp:
    def __init__(self, world: World, folder: Path) -> None:
        self.world, self.folder = world, folder
        (folder / "phone_raw_audio").mkdir(parents=True, exist_ok=True)
        self.locked = False
        self.tones: list[float] = []
        self.bank: dict | None = None
        self.pending: list[tuple[float, dict]] = []
        self.captures: list[tuple[dict, int]] = []
        self.reported = 0.0
        world.listeners.append(self.turn)

    def command(self, payload: dict) -> dict:
        self.pending.append((self.world.now + TAKES_UP_SEC, payload))
        return {"ok": True}

    def get(self, path: str) -> dict:
        if path == "/api/tone-bank":
            return {"ok": True, "telemetry": self.bank}
        return {"ok": True, "run_dir_path": str(self.folder)}

    def turn(self) -> None:
        if self.locked:
            return
        while self.pending and self.pending[0][0] <= self.world.now:
            self._take_up(self.pending.pop(0)[1])
        if self.tones and self.world.now - self.reported >= REPORT_EVERY_SEC and self.world.now > WINDOW_SEC:
            self.reported = self.world.now
            self._report()
        for capture, start in list(self.captures):
            if self.world.samples >= start + int(capture["target_duration_sec"] * RATE):
                self.captures.remove((capture, start))
                self._upload(capture, start)

    def _take_up(self, payload: dict) -> None:
        if payload.get("kind") != "enable_mic_meter":
            return
        self.tones = payload.get("target_tone_frequencies_hz") or []
        self.bank = None
        if payload.get("raw_capture"):
            self.captures = [(payload["raw_capture"], self.world.samples)]  # a new one cuts the last one short

    def _report(self) -> None:
        size = int(WINDOW_SEC * PHONE_RATE)
        end = self.world.samples // 6
        window = self.world.phone[(np.arange(end - size, end) * 6) % RING]
        start = end - size + CLOCK_START
        turned = cmath.exp(1j * measured.PHONE_CLOCK_RAD_S * end / PHONE_RATE)
        tones = []
        for hz in self.tones:
            phasor = demodulate(window, PHONE_RATE, hz, start) * turned
            tones.append({"target_frequency_hz": hz, "magnitude_dbfs": 20 * math.log10(abs(phasor) + 1e-12),
                          "reference_phase_deg": math.degrees(cmath.phase(phasor))})
        self.bank = {"sample_clock_id": "practice", "window_start_sample": start,
                     "window_sample_rate_hz": PHONE_RATE, "window_sec": size / PHONE_RATE, "tones": tones}

    def _upload(self, capture: dict, start: int) -> None:
        count = int(capture["target_duration_sec"] * RATE)
        sound = self.world.phone[np.arange(start, start + count) % RING].astype(np.float32)
        stem = self.folder / "phone_raw_audio" / f"{capture['capture_id']}_{capture['label']}"
        wavfile.write(stem.with_suffix(".wav"), RATE, sound)
        stem.with_suffix(".json").write_text(json.dumps({"capture_id": capture["capture_id"]}))
