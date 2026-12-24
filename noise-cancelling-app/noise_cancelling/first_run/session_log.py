"""One folder per session, holding everything that was measured, played and asked.

    session.json   the setup: devices, settings, code version, what the user typed in
    events.jsonl   every step in order, with the values that went in and came out
    mac_audio.f32  what the MacBook microphone heard and what each speaker was given
    phone/         what the phone microphone recorded, one file per reading
    report.json    the results

Sessions live in `runs/sessions/`, which git ignores: the sound may hold speech, and video, if
it is asked for, shows the user. Nothing is sent anywhere.
"""

from __future__ import annotations

import json
import platform
import subprocess
import threading
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path

import numpy as np

from noise_cancelling.paths import APP_ROOT

# Asked at the start of every run; the recordings index reads the answers.
ROOM_QUESTION = "Which room is this (Enter to skip)?"
NOISE_QUESTION = "What is making the noise (Enter to skip)?"
SESSIONS = APP_ROOT / "runs" / "sessions"
PACKAGES = ("numpy", "scipy", "sounddevice", "mediapipe", "opencv-contrib-python")


class SessionLog:
    def __init__(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=False)
        self.folder = folder
        self._events = (folder / "events.jsonl").open("a", encoding="utf-8")
        self._lock = threading.Lock()  # the camera writes from its own thread

    @classmethod
    def new(cls, root: Path = SESSIONS) -> SessionLog:
        return cls(root / datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f"))

    def event(self, kind: str, **values: object) -> None:
        line = json.dumps({"kind": kind, "wall_sec": round(time.time(), 3), **encode(values)})
        with self._lock:
            self._events.write(line + "\n")
            self._events.flush()  # so a crash loses nothing

    def write(self, name: str, content: dict) -> None:
        (self.folder / name).write_text(json.dumps(encode(content), indent=2), encoding="utf-8")

    def close(self) -> None:
        self._events.close()


def read_events(folder: Path) -> Iterator[dict]:
    with (folder / "events.jsonl").open(encoding="utf-8") as lines:
        for line in lines:
            yield decode(json.loads(line))


def encode(value):
    """Make arrays and complex numbers fit in JSON, so that `decode` can give them back."""
    if isinstance(value, np.ndarray):
        if np.iscomplexobj(value):
            return {"complex": np.stack([value.real, value.imag], axis=-1).tolist()}
        return value.tolist()
    if isinstance(value, complex):
        return {"complex": [value.real, value.imag]}
    if isinstance(value, dict):
        return {key: encode(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [encode(item) for item in value]
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, np.generic):
        return encode(value.item())
    return value


def decode(value):
    if isinstance(value, dict):
        if set(value) == {"complex"}:
            pairs = np.array(value["complex"], dtype=float)
            return pairs[..., 0] + 1j * pairs[..., 1]
        return {key: decode(item) for key, item in value.items()}
    if isinstance(value, list):
        return [decode(item) for item in value]
    return value


def code_version() -> dict[str, object]:
    def git(*words: str) -> str:
        done = subprocess.run(["git", *words], cwd=APP_ROOT, capture_output=True, text=True, check=False)
        return done.stdout.strip()

    packages = {}
    for name in PACKAGES:
        try:
            packages[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            packages[name] = None
    return {"commit": git("rev-parse", "HEAD"), "changed_files": git("status", "--porcelain"),
            "python": platform.python_version(), "system": platform.platform(), "packages": packages}
