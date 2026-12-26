"""Run a recorded session again on this machine, without any hardware.

    python -m noise_cancelling.first_run.replay runs/sessions/<folder>

Two checks show whether the folder is complete enough to work from:

- the session's own code is run on the recorded readings, and what it now plays is compared with
  what was played then. A difference means the code has changed since, or something is missing.
- each MacBook tone reading is worked out again from the raw sound.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np

from noise_cancelling.ear_session import parse_args as ear_args
from noise_cancelling.first_run.guide import Session, Stopped, run_session
from noise_cancelling.first_run.quick import quick_steps
from noise_cancelling.first_run.recording import AUDIO_FILE, Spoiled, read_audio
from noise_cancelling.first_run.session_log import read_events
from noise_cancelling.listen.readings import demodulate
from noise_cancelling.play.mac_audio import SAMPLE_RATE

CALLS = ("find_tones", "retune", "play", "mac_tones", "phone_tones", "phone_latest", "spoiled", "wait_for_phone",
         "turn_up")


class Diverged(Exception):
    """The session now takes another path than the recorded one."""


class ReplayRig:
    """Answers each call with what was recorded, and notes where the session now does otherwise."""

    def __init__(self, events: list[dict]) -> None:
        self.events = [e for e in events if e["kind"] in CALLS]
        self.at = 0
        self.frequencies: list[float] = []
        self.plays = 0
        self.different_plays = 0
        self.slips = 0

    def _next(self, kind: str) -> dict:
        if self.at >= len(self.events) or self.events[self.at]["kind"] != kind:
            raise Diverged(f"the recording has no {kind} at step {self.at}")
        self.at += 1
        event = self.events[self.at - 1]
        if "error" in event:
            raise RuntimeError(event["error"])
        return event

    def find_tones(self, listen_sec: float, max_tones: int) -> list[float]:
        self.frequencies = self._next("find_tones")["found"]
        return self.frequencies

    def retune(self, drifts: list[float]) -> None:
        then = self._next("retune")["frequencies"]
        now = np.array(self.frequencies) + np.array(drifts) / (2.0 * math.pi)  # as `Rig.retune` does
        self.different_plays += not np.allclose(then, now, rtol=0.0, atol=1e-6)  # it changes all later sound
        self.frequencies = then

    def play(self, commands: np.ndarray, drifts: np.ndarray | None = None) -> None:
        then = self._next("play")
        self.plays += 1
        same = np.allclose(then["commands"], commands, rtol=1e-6, atol=1e-9)
        same = same and np.allclose(_turning(then["drifts"], len(commands)), _turning(drifts, len(commands)),
                                    rtol=1e-6, atol=1e-9)
        self.different_plays += not same

    def mac_tones(self, seconds: float) -> tuple[np.ndarray, float]:
        event = self._next("mac_tones")
        self.slips = event.get("slips", 0)
        return event["phasors"], event["time_sec"]

    def phone_tones(self) -> tuple[np.ndarray, float, float]:
        event = self._next("phone_tones")
        return event["phasors"], event["time_sec"], event["seconds"]

    def phone_latest(self) -> tuple[np.ndarray, float] | None:
        event = self._next("phone_latest")
        return None if event["phasors"] is None else (np.asarray(event["phasors"]), event["time_sec"])

    def wait_for_phone(self, timeout_sec: float) -> bool:
        return self._next("wait_for_phone")["back"]

    def turn_up(self, reach: float) -> list[int] | None:
        if self.at < len(self.events) and self.events[self.at]["kind"] == "turn_up":
            return self._next("turn_up")["turned"]
        return None

    def watch(self) -> None:
        self.slips = 0

    def sleep(self, seconds: float) -> None:
        """A recorded session was interrupted in a wait, so the replay is too."""
        if self.at < len(self.events) and self.events[self.at]["kind"] == "spoiled":
            raise Spoiled(self._next("spoiled")["problem"])


def _turning(drifts, tones: int) -> np.ndarray:
    """Each tone's drift as the hardware plays it: none given means no drift."""
    return np.zeros(tones) if drifts is None else np.asarray(drifts, dtype=float)


def replay(folder: Path) -> dict[str, object]:
    events = list(read_events(folder))
    settings = next(e for e in events if e["kind"] == "settings")
    start = events.index(settings)  # what was asked before it was not part of the steps
    answers = iter(e["answer"] for e in events[start:] if e["kind"] == "answer")
    moves = iter(e["moved_m"] for e in events if e["kind"] == "head")
    rig, report = ReplayRig(events), {}
    session = Session(ear_args(settings["ear_args"]), rig, _Silent(), lambda prompt: next(answers, "q"),
                      _head(events, moves), tell=lambda words: None, positions=settings.get("positions", 1),
                      listen_rounds=settings.get("listen_rounds"), key=_recorded(events, "key_poll", "line", "q"),
                      pick=_recorded(events, "listening_pick", "played", "off"), quick=settings.get("quick"),
                      phone_clock_ppm=settings.get("phone_clock_ppm"))
    stopped = ""
    try:
        run_session(session, report, quick_steps if session.quick else None)
    except (Diverged, Stopped) as problem:
        stopped = str(problem)
    return {"plays": rig.plays, "different_plays": rig.different_plays, "calls_left": len(rig.events) - rig.at,
            "stopped": stopped, "ears": report.get("ears"), **_check_audio(folder, events)}


def _recorded(events: list[dict], kind: str, name: str, after: str | None):
    """Gives back, call by call, what was logged as `kind`."""
    values = iter([e[name] for e in events if e["kind"] == kind])
    return lambda: next(values, after)


def _head(events: list[dict], moves) -> object:
    """The camera as recorded: it has a direction to give only if the session had one."""
    seen = [e["offset_m"] for e in events if e["kind"] == "offset"]
    offsets = iter(seen)

    def head() -> float | None:
        return next(moves, None)

    if seen:
        head.offset = lambda: next(offsets, None)
    return head


class _Silent:
    """A replay writes nothing."""

    def event(self, kind: str, **values: object) -> None:
        pass


def _check_audio(folder: Path, events: list[dict]) -> dict[str, object]:
    windows = [e for e in events if e["kind"] == "mac_window"]
    if not windows or not (folder / AUDIO_FILE).exists():
        return {"audio_windows": 0, "audio_worst_difference": None}
    microphone = read_audio(folder)[:, 0].astype(float)
    differences = []
    for window in windows:
        start, count = window["start_sample"], window["samples"]
        again = demodulate(microphone[start : start + count], SAMPLE_RATE, window["frequency_hz"], start)
        differences.append(abs(again - window["phasor"]) / max(abs(window["phasor"]), 1e-9))
    return {"audio_windows": len(windows), "audio_worst_difference": float(max(differences))}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    for key, value in replay(parser.parse_args().folder).items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
