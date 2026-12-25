"""Run the real follower on noise recorded in saved runs, with faultless speaker paths. Start at `main`.

A run's `mac_audio.f32` holds long stretches where nothing was played: the noise alone, as the MacBook
heard it. The follower hears that noise plus its own anti-tones, so a change to it can be tried on real
noise before a live run. The speaker paths are exact and the MacBook microphone stands in for the ear,
so the figures are a ceiling: they hold only what the noise itself costs.

    ./.venv/bin/python -m noise_cancelling.follow_recorded [--window 0.2] [--step 1.0] [--runs runs/sessions]
"""

from __future__ import annotations

import argparse
import json
import math
from collections.abc import Iterator
from pathlib import Path

import numpy as np

from noise_cancelling import ear_session
from noise_cancelling.paths import APP_ROOT
from noise_cancelling.solve.ear_aim import Reference
from noise_cancelling.solve.ear_follow import EarFollower

SR = 48_000
ROUND_TRIP_SEC = 0.26
PATHS = np.array([0.04 + 0j, 0.004j])  # as large as measured, one speaker far fainter at the microphone
LIMIT = 0.06
QUIET_SEC = 8.0  # shorter stretches end before the follower has settled
LONGEST_SEC = 120.0
SKIP_SEC = 3.0  # of each stretch, while the follower starts
READING_SEC = 0.4  # one reading at the ear
TONE_OVER_SURROUNDINGS_DB = 15.0


class RecordedRig:
    """Time runs along the recording. What is played reaches the microphone one round trip later."""

    def __init__(self, noise: np.ndarray, frequency_hz: float) -> None:
        self.turn = frequency_hz * 2.0 * math.pi / SR
        self.noise = 2.0 * noise * np.exp(-1j * self.turn * np.arange(len(noise)))  # the tone at zero pitch
        self.heard = self.noise.copy()
        self.playing = np.zeros(len(noise), dtype=bool)
        self.frequencies = [frequency_hz]
        self.slips = 0
        self.time = 0.5
        self._rendered = 0.0
        self._command = np.zeros(2, dtype=complex)
        self._drift = 0.0

    def sleep(self, seconds: float) -> None:
        self.time += seconds

    def play(self, commands: np.ndarray, drifts: np.ndarray | None = None) -> None:
        self._render()
        self._command = np.array(commands[0], dtype=complex)
        self._drift = 0.0 if drifts is None else float(drifts[0])

    def mac_tones(self, seconds: float) -> tuple[np.ndarray, float]:
        self._render()
        end = int(self.time * SR)
        start = end - int(seconds * SR)
        if end > len(self.heard):
            raise EOFError
        return np.array([self.heard[start:end].mean()]), (start + end) / 2 / SR

    def _render(self) -> None:
        delay = int(ROUND_TRIP_SEC * SR)
        start = min(int(self._rendered * SR) + delay, len(self.heard))
        end = min(int(self.time * SR) + delay, len(self.heard))
        if end > start and self._command.any():
            times = np.arange(start, end) / SR
            added = (PATHS @ self._command) * np.exp(1j * self._drift * times)
            self.heard[start:end] = self.noise[start:end] + added
            self.playing[start:end] = True
        self._rendered = self.time


def follow_recording(noise: np.ndarray, frequency_hz: float, *, step_size: float = 0.7,
                     drift_gain: float = 0.3) -> dict:
    """How much quieter the microphone gets while the anti-tones play, and how much of the time they do."""
    rig = RecordedRig(noise, frequency_hz)
    aim = -np.conj(PATHS) / np.vdot(PATHS, PATHS).real
    follower = EarFollower(Reference(PATHS, 0.0), aim, LIMIT, step_size=step_size, drift_gain=drift_gain)
    try:
        ear_session.follow(rig, [follower], len(noise) / SR)
    except EOFError:
        pass
    size = int(READING_SEC * SR)
    off = on = 0.0
    played = readings = 0
    for start in range(int(SKIP_SEC * SR), int(min(rig.time * SR, len(noise))) - size, size):
        readings += 1
        if rig.playing[start:start + size].all():
            off += abs(rig.noise[start:start + size].mean()) ** 2
            on += abs(rig.heard[start:start + size].mean()) ** 2
            played += 1
    return {"db": 10.0 * math.log10(off / max(on, off * 1e-9)) if played else 0.0,
            "playing": played, "readings": readings, "gave_up": bool(follower.lost)}


def quiet_stretches(folder: Path) -> Iterator[tuple[float, float, np.ndarray]]:
    """Each stretch of a run with nothing played: its start, the tone's pitch and the microphone's sound."""
    events = [json.loads(line) for line in (folder / "events.jsonl").read_text().splitlines()]
    pitches = [event["frequency_hz"] for event in events if event["kind"] == "mac_window"]
    if not pitches:
        return
    audio = np.memmap(folder / "mac_audio.f32", dtype=np.float32, mode="r").reshape(-1, 3)
    block = SR // 20
    blocks = len(audio) // block
    loud = np.abs(audio[: blocks * block, 1:]).reshape(blocks, block, 2).max((1, 2)) > 1e-6
    busy = loud.copy()
    for after in range(1, 9):  # and while what was played still arrives
        busy[after:] |= loud[:-after]
    edges = np.flatnonzero(np.diff(np.concatenate([[True], busy, [True]]).astype(int)))
    for first, last in zip(edges[::2], edges[1::2], strict=True):
        if (last - first) * block < QUIET_SEC * SR:
            continue
        sound = np.array(audio[first * block:min(last * block, first * block + int(LONGEST_SEC * SR)), 0], dtype=float)
        yield first * block / SR, _pitch(sound, float(np.median(pitches))), sound


def _pitch(sound: np.ndarray, near_hz: float) -> float:
    """Where the tone is in the first seconds, as the app retunes before it follows."""
    size, hop = int(0.3 * SR), int(0.1 * SR)
    turned = sound[: 6 * SR] * np.exp(-2j * math.pi * near_hz * np.arange(min(len(sound), 6 * SR)) / SR)
    phasors = np.array([turned[start:start + size].mean() for start in range(0, len(turned) - size, hop)])
    drift = np.angle(np.sum(phasors[1:] * np.conj(phasors[:-1]))) / (hop / SR)
    return near_hz + float(drift) / (2.0 * math.pi)


def tone_strength_db(sound: np.ndarray, frequency_hz: float) -> float:
    """The tone over what is beside it. A stretch with no clear tone says nothing about following."""
    size = SR // 2
    times = np.arange(len(sound)) / SR

    def level(at: float) -> float:
        turned = sound * np.exp(-2j * math.pi * at * times)
        return float(np.median([abs(turned[i:i + size].mean()) for i in range(0, len(sound) - size, size)]))

    beside = np.median([level(frequency_hz + apart) for apart in (-31, -17, 17, 31)])
    return 20.0 * math.log10(level(frequency_hz) / max(float(beside), 1e-12))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=Path, default=APP_ROOT / "runs" / "sessions")
    parser.add_argument("--window", type=float, default=ear_session.FOLLOW_WINDOW_SEC)
    parser.add_argument("--wait", type=float, default=ear_session.FOLLOW_SETTLE_SEC)
    parser.add_argument("--step", type=float, default=0.7)
    parser.add_argument("--drift-gain", type=float, default=0.3)
    args = parser.parse_args(argv)
    ear_session.FOLLOW_WINDOW_SEC, ear_session.FOLLOW_SETTLE_SEC = args.window, args.wait
    groups: dict[str, list[dict]] = {}
    for folder in sorted(args.runs.iterdir()):
        if not (folder / "mac_audio.f32").exists():
            continue
        for _, pitch, sound in quiet_stretches(folder):
            if tone_strength_db(sound, pitch) < TONE_OVER_SURROUNDINGS_DB:
                continue
            found = follow_recording(sound, pitch, step_size=args.step, drift_gain=args.drift_gain)
            for name in (f"{round(pitch / 50) * 50} Hz", "all"):
                groups.setdefault(name, []).append(found)
    for name, found in groups.items():
        played = sum(one["playing"] for one in found)
        db = sum(one["db"] * one["playing"] for one in found) / max(played, 1)
        share = 100 * played / max(sum(one["readings"] for one in found), 1)
        print(f"{name:>8}: {db:5.1f} dB while playing, playing {share:3.0f}% of the time, "
              f"gave up in {sum(one['gave_up'] for one in found)} of {len(found)} stretches")


if __name__ == "__main__":
    main()
