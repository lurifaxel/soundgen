"""The phone as a session sees it: a microphone behind the phone server."""

from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from noise_cancelling.phone.commands import build_mic_meter_command
from noise_cancelling.phone.requests import fetch_phone_heartbeat, post_phone_command

# Android is asked to leave gain and noise suppression off on this source, unlike on the default one.
STEADY_MIC = {"audio_source": "voice_recognition"}


class PhoneGone(RuntimeError):
    """The phone has stopped sending."""


class Phone:
    def __init__(self, server_url: str, server_root: Path, mic_config: dict | None = None) -> None:
        self.server_url = server_url
        self.mic_config = mic_config  # None records with the phone's default source
        self.server_root = server_root
        self.frequencies: list[float] = []

    def listen_for(self, frequencies: list[float]) -> None:
        """Ask the phone to report the level and phase of these tones."""
        self.frequencies = frequencies
        post_phone_command(self.server_url, build_mic_meter_command(
            True, target_tone_frequencies_hz=frequencies, mic_config=self.mic_config))

    def prepare(self) -> None:
        """Switch the phone to its microphone source, before anything is measured."""
        post_phone_command(self.server_url, build_mic_meter_command(True, mic_config=self.mic_config))

    def tone_bank(self) -> dict | None:
        """The latest report on those tones."""
        return self._get("/api/tone-bank", timeout=2).get("telemetry")

    def stream(self, clock: str, after: int) -> tuple[str, float, int, np.ndarray]:
        """The sound that came after sample `after`: the phone's clock, rate, first number and samples."""
        url = f"{self.server_url}/api/stream?clock={clock}&after={after}"
        with urllib.request.urlopen(url, timeout=2) as response:
            head = response.headers
            samples = np.frombuffer(response.read(), dtype="<f4").astype(float)
            return head["X-Clock"], float(head["X-Rate"]), int(head["X-Start"]), samples

    def mic_meter(self) -> dict:
        return fetch_phone_heartbeat(self.server_url).get("mic_meter") or {}

    def record(self, label: str, seconds: float) -> tuple[np.ndarray, int]:
        """Record raw audio on the phone and return it with its sample rate."""
        capture_id = f"quiet{int(time.time() * 1000)}"
        post_phone_command(self.server_url, build_mic_meter_command(
            True,
            target_tone_frequencies_hz=self.frequencies,
            raw_capture={"enabled": True, "capture_id": capture_id, "label": label,
                         "sample_rate": 48000, "target_duration_sec": seconds},
        ))
        captures = self.server_root / self._get("/api/state", timeout=5)["run_dir_path"] / "phone_raw_audio"
        _wait_for_file(captures / f"{capture_id}_{label}.json", seconds + 30, label)
        return _read_audio(captures / f"{capture_id}_{label}.wav")

    def _get(self, path: str, *, timeout: float) -> dict:
        with urllib.request.urlopen(f"{self.server_url}{path}", timeout=timeout) as response:
            return json.load(response)


def _wait_for_file(done: Path, timeout_sec: float, label: str) -> None:
    # Watch for the file itself: the phone's status only arrives once a second.
    # The server writes the .json after the audio, so it marks a complete recording.
    deadline = time.time() + timeout_sec
    while not done.exists():
        if time.time() > deadline:
            raise PhoneGone(f"raw capture {label} was not uploaded to {done.parent}")
        time.sleep(0.05)


def _read_audio(path: Path) -> tuple[np.ndarray, int]:
    rate, audio = wavfile.read(path)
    audio = audio.astype(float)
    if np.abs(audio).max() > 2:  # 16-bit samples
        audio /= 32768
    return audio, rate
