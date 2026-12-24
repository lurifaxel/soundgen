"""A desk that exists only in numbers, to rehearse the quiet test or check it.

It drives the real recording code block by block, so the saved folder looks like one from the Mac.
Time passes only when a step waits. Things that hardware may do wrong can be switched on.
"""

from __future__ import annotations

import cmath
import math
from collections.abc import Callable

import numpy as np
from scipy.io import wavfile

from noise_cancelling.ear_rig import Rig
from noise_cancelling.ear_session import MAX_PHONE_TONES
from noise_cancelling.first_run.recording import RecordingMacAudio, RecordingPhone
from noise_cancelling.first_run.session_log import SessionLog
from noise_cancelling.listen.readings import demodulate
from noise_cancelling.play.mac_audio import SAMPLE_RATE
from noise_cancelling.quiet_test.sounds import TonesAndSweeps

BLOCK = 480
PHONE_EVERY = 6  # the app analyses every sixth sample
PHONE_WINDOW = int(0.4 * SAMPLE_RATE / PHONE_EVERY)
PHONE_FAST = 20e-6  # the phone's clock against the Mac's
ROOM = 2e-5  # the room's own hiss at each microphone
# Left and right speaker at each place: direct sound and one echo, as (gain, delay in samples).
PLACES = {
    "mac": (((0.5, 2400), (0.08, 2700)), ((0.45, 2410), (0.08, 2760))),
    "desk": (((0.2, 2480), (0.04, 2900)), ((0.18, 2490), (0.04, 2850))),
    "left": (((0.1, 2520), (0.03, 2950)), ((0.06, 2560), (0.03, 3010))),
    "right": (((0.06, 2565), (0.03, 2980)), ((0.1, 2515), (0.03, 2940))),
}
GAIN_UNDOES = 0.7  # of a level change, by a microphone that adjusts its gain
FAULTS = {
    "slow phone gain": "the phone turns its microphone down over 5 s when it gets louder",
    "fast phone gain": "the same within 0.2 s",
    "mac gain": "the MacBook microphone does it, over 5 s",
    "speakers compress": "above a level of 0.03",
    "speakers distort": "adding a second harmonic that grows with the level",
    "lost audio": "the delay jumps by 10 ms after 20 s",
    "separate clocks": "the MacBook microphone runs 5 parts in a million fast against its speakers",
    "someone talks": "for 3 s in each part, the first time that part is done",
    "left speaker dead": "",
    "phone not moved": "it stays where it was first put",
}


class MicrophoneGain:
    """Undoes part of each change in level, with a delay."""

    def __init__(self, seconds: float) -> None:
        self.follow = 1.0 - math.exp(-BLOCK / SAMPLE_RATE / seconds)
        self.db = 0.0
        self.usual: float | None = None

    def __call__(self, sound: np.ndarray) -> np.ndarray:
        level = 20.0 * math.log10(max(float(np.std(sound)), 1e-6))
        self.usual = level if self.usual is None else self.usual
        self.db += self.follow * (-GAIN_UNDOES * (level - self.usual) - self.db)
        return sound * 10.0 ** (self.db / 20.0)


class MadeUpDesk:
    def __init__(self, log: SessionLog, faults: tuple[str, ...] = (), seed: int = 1) -> None:
        self.faults = set(faults)
        self.rng = np.random.default_rng(seed)
        self.sent = np.zeros((SAMPLE_RATE * 60, 2))  # what left the speakers; grows when needed
        self.at_phone = np.zeros(SAMPLE_RATE * 60, dtype=np.float32)
        self.now = 0  # samples so far
        self.phone_at = "desk"
        self.talk_from = -math.inf  # sample
        self.parts_done: set[str] = set()
        self.gains = {"mac": MicrophoneGain(5.0) if "mac gain" in self.faults else None,
                      "phone": self._phone_gain()}
        self.loudness = np.zeros(2)  # of each speaker lately, for a compressor
        self.mac = RecordingMacAudio(TonesAndSweeps(SAMPLE_RATE, MAX_PHONE_TONES), log)
        self.rig = _DeskRig(self, _DeskPhone(self, log))

    def _phone_gain(self) -> MicrophoneGain | None:
        if "slow phone gain" in self.faults:
            return MicrophoneGain(5.0)
        return MicrophoneGain(0.2) if "fast phone gain" in self.faults else None

    def listening_to(self, answer: Callable[[str], str]) -> Callable[[str], str]:
        """Do what each prompt asks, which is to move the phone, and pass the prompt on."""

        def ask(prompt: str) -> str:
            if "someone talks" in self.faults and prompt.startswith("Part") and prompt not in self.parts_done:
                self.parts_done.add(prompt)
                self.talk_from = self.now + 4 * SAMPLE_RATE
            if not prompt.startswith("Problem") and "phone not moved" not in self.faults:
                asked = [place for place in ("LEFT", "RIGHT") if place in prompt]
                self.phone_at = asked[0].lower() if asked else self.phone_at
            return answer(prompt)

        return ask

    def wait(self, seconds: float) -> None:
        end = self.now + int(seconds * SAMPLE_RATE)
        while self.now < end:
            self._step()

    def _step(self) -> None:
        start, end = self.now, self.now + BLOCK
        if end > len(self.sent):
            self.sent = np.concatenate([self.sent, np.zeros_like(self.sent)])
            self.at_phone = np.concatenate([self.at_phone, np.zeros_like(self.at_phone)])
        mac = self._hear("mac", start, "mac")
        self.at_phone[start:end] = self._hear(self.phone_at, start, "phone")
        given = np.zeros((BLOCK, 2), dtype=np.float32)
        self.mac(mac[:, None].astype(np.float32), given, BLOCK, None, None)
        self.sent[start:end] = self._speakers(given.astype(float))
        self.now = end

    def _hear(self, place: str, start: int, microphone: str) -> np.ndarray:
        late = 480 if "lost audio" in self.faults and start > 20 * SAMPLE_RATE else 0
        early = 5e-6 * start if "separate clocks" in self.faults and place == "mac" else 0.0
        sound = ROOM * self.rng.standard_normal(BLOCK)
        for speaker, ways in enumerate(PLACES[place]):
            for level, delay in ways:
                sound += level * self._sent(speaker, start - delay - late + early)
        if 0 <= start - self.talk_from < 3 * SAMPLE_RATE:
            sound = sound + self._voice(start)
        gain = self.gains[microphone]
        return gain(sound) if gain else sound

    @staticmethod
    def _voice(start: int) -> np.ndarray:
        """A hum with overtones that wanders in pitch and comes in syllables, as speech does."""
        t = (start + np.arange(BLOCK)) / SAMPLE_RATE
        turns = 2.0 * math.pi * 150.0 * t + 12.0 * np.sin(2.0 * math.pi * 0.7 * t)
        return 0.01 * np.abs(np.sin(2.0 * math.pi * 2.0 * t)) * sum(np.sin(n * turns) / n for n in range(1, 8))

    def _sent(self, speaker: int, first: float) -> np.ndarray:
        """A block of what a speaker sent out, also from between two samples."""
        whole = math.floor(first)
        if whole < 0:
            return np.zeros(BLOCK)
        part = self.sent[whole : whole + BLOCK + 1, speaker]
        return part[:-1] + (first - whole) * np.diff(part)

    def _speakers(self, given: np.ndarray) -> np.ndarray:
        if "left speaker dead" in self.faults:
            given[:, 0] = 0.0
        if "speakers compress" in self.faults:
            self.loudness = np.maximum(np.abs(given).max(axis=0), 0.8 * self.loudness)
            given = given * np.minimum(1.0, 0.03 / np.maximum(self.loudness, 1e-9)) ** 0.5
        if "speakers distort" in self.faults:
            given = given + 3.0 * given**2
        return given


class _DeskRig(Rig):
    def __init__(self, desk: MadeUpDesk, phone: _DeskPhone) -> None:
        super().__init__(desk.mac, phone)
        self.desk = desk

    def sleep(self, seconds: float) -> None:
        self.desk.wait(seconds)


class _DeskPhone(RecordingPhone):
    """Reads the tones as the app does, and saves its recordings without a server."""

    def __init__(self, desk: MadeUpDesk, log: SessionLog) -> None:
        super().__init__("", log.folder, log)
        self.desk = desk
        self.since = 0

    def listen_for(self, frequencies: list[float]) -> None:
        self.frequencies = frequencies
        self.count += 1
        self.wanted = f"{self.log.folder.name}-{self.count:03d}"
        self.pending, self.since = True, self.desk.now
        self.asked_sec = self.recording_sec  # the app is told the length when asked, as here

    def tone_bank(self) -> dict:
        self.desk.wait(0.08)
        end = self.desk.now // PHONE_EVERY
        start = max(end - PHONE_WINDOW, 0)
        window = self.desk.at_phone[start * PHONE_EVERY : end * PHONE_EVERY : PHONE_EVERY]
        rate = SAMPLE_RATE / PHONE_EVERY
        tones = []
        for hz in self.frequencies:
            phasor = demodulate(window, rate, hz, start)
            phasor *= cmath.exp(2j * math.pi * hz * PHONE_FAST * self.desk.now / SAMPLE_RATE)
            tones.append({"target_frequency_hz": hz, "magnitude_dbfs": 20.0 * math.log10(abs(phasor) + 1e-12),
                          "reference_phase_deg": math.degrees(cmath.phase(phasor))})
        return {"sample_clock_id": "made up", "window_start_sample": start, "window_sample_rate_hz": rate,
                "window_sec": len(window) / rate, "tones": tones}

    def collect(self) -> None:
        if not self.pending:
            return
        self.pending = False
        end = self.since + int(self.asked_sec * SAMPLE_RATE)
        self.desk.wait(max(end - self.desk.now, 0) / SAMPLE_RATE)
        folder = self.log.folder / "phone"
        folder.mkdir(exist_ok=True)
        file = folder / f"{self.wanted}_reading.wav"
        wavfile.write(file, SAMPLE_RATE, self.desk.at_phone[self.since : end])
        self.log.event("phone_audio", file=f"phone/{file.name}")
