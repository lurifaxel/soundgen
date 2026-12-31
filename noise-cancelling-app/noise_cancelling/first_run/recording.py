"""Record everything that passes between a session and the hardware.

`RecordingRig` stands in front of a `Rig` and logs each call with what went in and came out.
`RecordingMacAudio` keeps all the sound. `RecordingPhone` can also keep the phone's raw sound, which
adds about 3 s to every reading, so a guided run asks for it only with `--phone-audio`. None of them
changes what the session does.
"""

from __future__ import annotations

import queue
import shutil
import threading
import time
from pathlib import Path
from typing import Any

import numpy as np

from noise_cancelling.first_run.session_log import SessionLog
from noise_cancelling.phone.client import STEADY_MIC, Phone, _wait_for_file
from noise_cancelling.phone.commands import build_mic_meter_command
from noise_cancelling.phone.requests import post_phone_command
from noise_cancelling.play.mac_audio import SAMPLE_RATE, MacAudio

PHONE_RECORDING_SEC = 3.0  # covers one reading: settling and one window
AUDIO_FILE = "mac_audio.f32"  # float32, interleaved: microphone, left speaker, right speaker


class Spoiled(Exception):
    """Something changed that makes the calibration wrong. Not one of the errors a single step can retry."""


class RecordingRig:
    """Has the methods of `ear_rig.Rig` that a session uses."""

    def __init__(self, rig, log: SessionLog) -> None:
        self.rig = rig
        self.log = log
        self.slips = 0  # as of the latest MacBook reading, so that a replay sees the same
        self.watching = False

    @property
    def frequencies(self) -> list[float]:
        return self.rig.frequencies

    @property
    def speakers(self) -> int:
        return getattr(self.rig, "speakers", 2)

    def played_sec(self) -> float | None:
        clock = getattr(self.rig, "played_sec", None)  # not logged: only a fade asks, and a replay has no sound
        return clock() if clock else None

    def loop_delay_sec(self) -> float | None:
        said = getattr(self.rig, "loop_delay_sec", None)  # not logged either
        return said() if said else None

    def find_tones(self, listen_sec: float, max_tones: int) -> list[float]:
        found = self._call("find_tones", lambda: self.rig.find_tones(listen_sec, max_tones))
        self.log.event("find_tones", listen_sec=listen_sec, max_tones=max_tones, found=list(found))
        return found

    def retune(self, drifts: list[float]) -> None:
        self.rig.retune(drifts)
        self.log.event("retune", drifts=list(drifts), frequencies=list(self.rig.frequencies))

    def play(self, commands: np.ndarray, drifts: np.ndarray | None = None) -> None:
        self.finish()  # before what is played changes under the phone's recording
        self.rig.play(commands, drifts)
        self.log.event("play", commands=np.asarray(commands, dtype=complex), drifts=drifts)

    @property
    def late_sec(self) -> float:
        return getattr(self.rig, "late_sec", 0.0)

    def mac_tones(self, seconds: float) -> tuple[np.ndarray, float]:
        phasors, at = self._call("mac_tones", lambda: self.rig.mac_tones(seconds))
        self.slips = getattr(self.rig, "slips", 0)
        self.log.event("mac_tones", seconds=seconds, phasors=np.asarray(phasors), time_sec=at, slips=self.slips)
        return phasors, at

    def phone_tones(self) -> tuple[np.ndarray, float, float]:
        self.finish()  # asking for a new recording would cut the last one short
        phasors, at, seconds = self._call("phone_tones", self.rig.phone_tones)
        self.log.event("phone_tones", phasors=np.asarray(phasors), time_sec=at, seconds=seconds)
        return phasors, at, seconds

    def phone_latest(self) -> tuple[np.ndarray, float] | None:
        latest = self._call("phone_latest", self.rig.phone_latest)
        self.log.event("phone_latest", phasors=None if latest is None else np.asarray(latest[0]),
                       time_sec=None if latest is None else latest[1])
        return latest

    def finish(self) -> None:
        """Save the phone's latest recording. Not done right after its reading: the session then
        reads the MacBook microphone for the same moment, and must not be kept waiting."""
        phone = getattr(self.rig, "phone", None)
        if isinstance(phone, RecordingPhone):
            phone.collect()

    def _call(self, kind: str, call):
        """A call that fails is recorded too, so that a replay fails at the same step."""
        try:
            return call()
        except (RuntimeError, OSError, SystemExit) as problem:
            self.log.event(kind, error=str(problem))
            raise

    def wait_for_phone(self, timeout_sec: float) -> bool:
        wait = getattr(self.rig, "wait_for_phone", None)  # a made-up room's phone is never locked
        back = bool(wait and wait(timeout_sec))
        self.log.event("wait_for_phone", back=back)
        return back

    def turn_up(self, reach: float) -> tuple[int, int] | None:
        turn_up = getattr(self.rig, "turn_up", None)
        turned = turn_up(reach) if turn_up else None
        if turned:
            self.log.event("turn_up", reach=reach, turned=list(turned))
        return turned

    def watch(self) -> None:
        """From now on, `sleep` raises `Spoiled` as soon as the calibration no longer holds."""
        getattr(self.rig, "watch", lambda: None)()  # a made-up room has nothing to watch
        self.slips = 0
        self.watching = True

    def sleep(self, seconds: float) -> None:
        began = time.monotonic()
        problem = getattr(self.rig, "spoiled", lambda: "")() if self.watching else ""
        if problem:
            self.log.event("spoiled", problem=problem)
            raise Spoiled(problem)
        self.rig.sleep(max(0.0, seconds - (time.monotonic() - began)))  # the check is part of the wait


class RecordingMacAudio(MacAudio):
    """Writes every block to disk, and notes which samples each tone reading used."""

    def __init__(self, player, log: SessionLog) -> None:
        super().__init__(player)
        self.log = log
        self._blocks: queue.Queue = queue.Queue()
        self._writer = threading.Thread(target=self._write, daemon=True)
        self._writer.start()

    def __call__(self, indata: np.ndarray, outdata: np.ndarray, frames: int, _time: Any, status: Any) -> None:
        slips = self.slips
        super().__call__(indata, outdata, frames, _time, status)
        if self.slips > slips:
            self.log.event("audio_slip", sample=self.heard_samples)
        self._blocks.put(np.column_stack([indata[:, 0], outdata[:, :2]]).astype(np.float32))
        if status:
            self.log.event("audio_status", sample=self.heard_samples, status=str(status))

    def tone(self, frequency_hz: float, seconds: float) -> tuple[complex, float]:
        phasor, middle = super().tone(frequency_hz, seconds)
        samples = int(seconds * SAMPLE_RATE)
        self.log.event("mac_window", frequency_hz=frequency_hz, start_sample=round(middle * SAMPLE_RATE - samples / 2),
                       samples=samples, phasor=phasor)
        return phasor, middle

    def close(self) -> None:
        self._blocks.put(None)
        self._writer.join(timeout=10)

    def _write(self) -> None:
        with (self.log.folder / AUDIO_FILE).open("wb") as out:
            while (block := self._blocks.get()) is not None:
                out.write(block.tobytes())
                out.flush()


def read_audio(folder: Path) -> np.ndarray:
    """Columns: MacBook microphone, left speaker, right speaker, at `SAMPLE_RATE`."""
    return np.fromfile(folder / AUDIO_FILE, dtype=np.float32).reshape(-1, 3)


class RecordingPhone(Phone):
    """With `keep_audio`, asks the phone for its raw sound along with every tone reading."""

    def __init__(self, server_url: str, server_root: Path, log: SessionLog, keep_audio: bool = True) -> None:
        super().__init__(server_url, server_root, STEADY_MIC)
        self.log = log
        self.keep_audio = keep_audio
        self.count = 0
        self.wanted = ""
        self.pending = False
        self.recording_sec = PHONE_RECORDING_SEC

    def listen_for(self, frequencies: list[float]) -> None:
        if not self.keep_audio:
            super().listen_for(frequencies)
            return
        self.frequencies = frequencies
        self.count += 1
        self.wanted = f"{self.log.folder.name}-{self.count:03d}"
        self.pending = True
        post_phone_command(self.server_url, build_mic_meter_command(
            True, target_tone_frequencies_hz=frequencies, mic_config=self.mic_config,
            raw_capture={"enabled": True, "capture_id": self.wanted, "label": "reading", "sample_rate": 48000,
                         "target_duration_sec": self.recording_sec}))

    def collect(self) -> None:
        """Copy the latest recording into the session. A lost one is noted, not fatal."""
        if not self.pending:
            return
        self.pending = False
        try:
            captures = self.server_root / self._get("/api/state", timeout=5)["run_dir_path"] / "phone_raw_audio"
            done = captures / f"{self.wanted}_reading.json"
            _wait_for_file(done, self.recording_sec + 15, self.wanted)
            folder = self.log.folder / "phone"
            folder.mkdir(exist_ok=True)
            for file in (done, done.with_suffix(".wav")):
                shutil.copy(file, folder / file.name)
            self.log.event("phone_audio", file=f"phone/{done.with_suffix('.wav').name}")
        except (OSError, RuntimeError, KeyError) as problem:
            print(f"warning: the phone's raw recording was not saved ({problem})", flush=True)
            self.log.event("phone_audio_missing", capture=self.wanted, problem=str(problem))
