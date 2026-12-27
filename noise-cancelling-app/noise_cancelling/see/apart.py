"""The camera in a process of its own, so that looking for faces and the phone cannot stall the sound.

The sound is made and heard in Python. On the Mac, with the camera's work in the same process, the sound
stalled every few seconds. `WatchApart` has the methods of `first_run/camera.py`'s `HeadWatch` that
`live_ears.py` uses; the watching, its log and the camera view's page all live in the other process, which
sends where things are ten times a second.
"""

from __future__ import annotations

import multiprocessing
import os
import threading
import time
import traceback
from collections.abc import Callable
from pathlib import Path

import numpy as np

SEND_SEC = 0.1
STALE_SEC = 1.0  # nothing heard from the camera for this long: it cannot tell
START_SEC = 30.0  # the camera and the face finder take a while to start
NICER = 5  # the other process gives way to the sound


class WatchApart:
    def __init__(self, folder: Path, *, lid_deg: float = 110.0, every_sec: float = 0.0,
                 make: Callable | None = None) -> None:
        context = multiprocessing.get_context("spawn")
        self._pipe, theirs = context.Pipe()
        self._process = context.Process(target=_watch, args=(theirs, folder, lid_deg, every_sec, make or _head_watch),
                                        daemon=True)
        self._process.start()
        theirs.close()
        if not self._pipe.poll(START_SEC):
            self._process.terminate()
            raise RuntimeError("the camera did not start")
        kind, value = self._pipe.recv()
        if kind == "failed":
            raise RuntimeError(value)
        self.phone_ever_seen = False
        self._closing = False
        self._latest: tuple[float, dict] = (0.0, {})
        threading.Thread(target=self._listen, daemon=True).start()

    def offset(self) -> np.ndarray | None:
        return self._now("offset")

    def ahead(self) -> np.ndarray | None:
        return self._now("ahead")

    def middle(self) -> np.ndarray | None:
        return self._now("middle")

    def seeing(self) -> bool:
        """Whether the camera has said anything lately: without it, a missing face means nothing."""
        return time.monotonic() - self._latest[0] <= STALE_SEC

    def phone_from_ear(self, side: int) -> np.ndarray | None:
        ears = self._now("from_ear")
        return None if ears is None else ears[side]

    def phone_to_ear(self, side: int) -> float | None:
        away = self.phone_from_ear(side)
        return None if away is None else float(np.linalg.norm(away))

    def restart(self) -> None:
        self._latest = (0.0, {})  # what was said before this no longer counts
        self._send("restart")

    def close(self) -> None:
        self._closing = True
        self._send("close")
        self._process.join(timeout=5)
        if self._process.is_alive():
            self._process.terminate()

    def _now(self, name: str):
        at, state = self._latest
        return state.get(name) if time.monotonic() - at <= STALE_SEC else None

    def _send(self, word: str) -> None:
        try:
            self._pipe.send(word)
        except OSError:
            pass  # the camera's process has gone, which shows as a face no longer seen

    def _listen(self) -> None:
        why = "its process ended"
        try:
            while True:
                kind, state = self._pipe.recv()
                if kind == "failed":
                    why = state
                    break
                self.phone_ever_seen = state["phone_ever_seen"]
                self._latest = (time.monotonic(), state)
        except (EOFError, OSError):
            pass
        if not self._closing:
            print(f"the camera stopped ({why}). The sound goes on, but the aim no longer follows your head. "
                  "Stop with q and start again to get it back, or add --no-camera.", flush=True)


def _head_watch(folder: Path, lid_deg: float, every_sec: float):
    from noise_cancelling.first_run.camera import HeadWatch
    from noise_cancelling.first_run.session_log import SessionLog
    from noise_cancelling.see.debug_view import DebugView

    return HeadWatch(SessionLog(folder), lid_deg=lid_deg, view=DebugView(sound=dict), every_sec=every_sec)


def _watch(pipe, folder: Path, lid_deg: float, every_sec: float, make: Callable) -> None:
    """The other process: watch, say where things are, and end when the first process asks or has gone."""
    if hasattr(os, "nice"):
        os.nice(NICER)
    try:
        watch = make(folder, lid_deg, every_sec)
    except (ImportError, RuntimeError, OSError) as problem:
        pipe.send(("failed", str(problem)))
        return
    pipe.send(("ready", None))
    try:
        while True:
            if pipe.poll(SEND_SEC):
                word = pipe.recv()
                if word == "close":
                    break
                watch.restart()
                continue
            ears = [watch.phone_from_ear(side) for side in (0, 1)]
            ahead = getattr(watch, "ahead", watch.offset)()
            state = {"offset": watch.offset(), "ahead": ahead, "middle": watch.middle(),
                     "phone_ever_seen": watch.phone_ever_seen,
                     "from_ear": None if ears[0] is None else ears}
            pipe.send(("state", state))
    except (EOFError, BrokenPipeError, ConnectionResetError):
        pass  # the first process has gone
    except Exception as problem:  # whatever it is, the run that goes on without the camera should say so
        traceback.print_exc()
        try:
            pipe.send(("failed", f"{type(problem).__name__}: {problem}"))
        except OSError:
            pass
    finally:
        watch.close()
