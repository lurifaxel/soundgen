"""What is sounding right now, for the live views. Start at `Live.sample`.

Only reads what a run already produces: the sound it writes to `mac_audio.f32`, its events, the
phone's latest tone readings on the phone server and the camera page. A practice run writes no
sound, so there the speakers come from what the run asked them to play.
"""

from __future__ import annotations

import json
import math
import threading
import time
import urllib.request
from collections import deque
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from noise_cancelling.first_run.recording import AUDIO_FILE
from noise_cancelling.first_run.session_log import decode
from noise_cancelling.window.live_mode import SPEAKERS_LINE

SERVER = "http://127.0.0.1:8765"
CAMERA_LINE = "what the system sees and hears: "
HISTORY_SEC = 60.0
LIMIT = 0.25  # of full scale, until the run says what its limit is
FRESH_SEC = 2.0  # a reading from the phone older than this is not current
HELD_SEC = 15.0  # nor one from the events, which come less often
BLOCK = 4800  # frames of sound per level: 0.1 s


@dataclass
class Moment:
    at: float
    left: float  # share of the speaker's limit, 0 to 1
    right: float
    hum_db: float | None  # the strongest tone at the phone, dB below full scale
    cancelling: bool


class Live:
    def __init__(self, server: str | None = SERVER) -> None:
        self.history: deque[Moment] = deque()
        self.picture: bytes | None = None  # the newest camera picture, a JPEG
        self._server = server
        self._folder: Path | None = None
        self._read = 0  # bytes of the sound file taken
        self._heard = False  # the sound file has given something
        self._asked = (0.0, 0.0)  # what the run last asked the speakers to play
        self._event_hum: tuple[float, float] | None = None  # (dB, when)
        self._phone: tuple[float, float] | None = None
        self.limit = LIMIT
        self._closed = threading.Event()
        if server:
            threading.Thread(target=self._ask_phone, daemon=True).start()

    def close(self) -> None:
        self._closed.set()

    def follow(self, folder: Path | None) -> None:
        """The run keeps its files here."""
        self._folder = folder

    def line(self, printed: str) -> None:
        """A line the run printed: where the camera page is, or how hard the live mode plays."""
        if printed.startswith(SPEAKERS_LINE):
            share = float(printed.removeprefix(SPEAKERS_LINE))
            self.limit, self._asked = 1.0, (share, share)
        elif CAMERA_LINE in printed:
            url = printed.split(CAMERA_LINE, 1)[1].strip()
            threading.Thread(target=self._watch, args=(url,), daemon=True).start()

    def event(self, event: dict) -> None:
        kind = event.get("kind")
        if kind == "play":
            commands = np.abs(decode(event["commands"]))
            self._asked = (float(commands[:, 0].sum()), float(commands[:, 1].sum()))
        elif kind in ("phone_tones", "phone_latest") and event.get("phasors"):
            level = abs(decode(event["phasors"])[0])
            self._event_hum = (20.0 * math.log10(max(float(level), 1e-9)), time.monotonic())

    def sample(self, cancelling: bool, now: float | None = None) -> Moment:
        """Note how things are now, and forget what is over a minute old."""
        now = time.monotonic() if now is None else now
        self._find_limit()
        played = self._played()
        left, right = (min(1.0, level / self.limit) for level in (played if self._heard else self._asked))
        moment = Moment(now, left, right, self._hum(now), cancelling)
        self.history.append(moment)
        while self.history[0].at < now - HISTORY_SEC:
            self.history.popleft()
        return moment

    def _hum(self, now: float) -> float | None:
        for reading, fresh in ((self._phone, FRESH_SEC), (self._event_hum, HELD_SEC)):
            if reading and now - reading[1] <= fresh:
                return reading[0]
        return None

    def _find_limit(self) -> None:
        path = self._folder and self._folder / "session.json"
        if self.limit == LIMIT and path and path.exists():
            try:
                self.limit = float(json.loads(path.read_text())["ear_settings"]["max_anti_amplitude"])
            except (OSError, ValueError, KeyError):
                pass  # half written: next time

    def _played(self) -> tuple[float, float]:
        """The loudest each speaker was in the latest sound written."""
        path = self._folder and self._folder / AUDIO_FILE
        if not path or not path.exists():
            return 0.0, 0.0
        frame = 3 * 4  # microphone, left, right as float32
        size = path.stat().st_size // frame * frame
        start = max(self._read, size - BLOCK * frame)  # only the latest matters
        with path.open("rb") as file:
            file.seek(start)
            data = np.frombuffer(file.read(size - start), dtype=np.float32).reshape(-1, 3)
        self._read = size
        if not len(data):
            return (0.0, 0.0) if not self.history else (self.history[-1].left * self.limit,
                                                        self.history[-1].right * self.limit)
        self._heard = True
        return float(np.abs(data[:, 1]).max()), float(np.abs(data[:, 2]).max())

    def _ask_phone(self) -> None:
        """The phone reports the tones ten times a second while it listens for them."""
        seen = None
        while not self._closed.wait(0.2):
            try:
                with urllib.request.urlopen(f"{self._server}/api/tone-bank", timeout=1) as response:
                    bank = json.load(response).get("telemetry")
                stamp = bank and (bank.get("window_start_sample"), bank.get("updated_at_ms"))
                if bank and bank.get("tones") and stamp != seen:
                    seen = stamp
                    self._phone = (float(bank["tones"][0]["magnitude_dbfs"]), time.monotonic())
            except (OSError, ValueError, KeyError, TypeError):
                continue

    def _watch(self, url: str) -> None:
        """Take each picture from the camera page's stream."""
        try:
            with urllib.request.urlopen(f"{url}stream", timeout=30) as stream:
                buffer = b""
                while not self._closed.is_set() and (chunk := stream.read1(65536)):
                    buffer += chunk
                    end = buffer.rfind(b"\xff\xd9")
                    start = buffer.rfind(b"\xff\xd8", 0, end)
                    if end >= 0 and start >= 0:
                        self.picture, buffer = buffer[start : end + 2], buffer[end + 2 :]
        except (OSError, ValueError):
            pass  # the run is over
