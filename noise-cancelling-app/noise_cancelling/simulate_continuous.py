"""Would following the noise all the time cancel more of a drifting hum than ear mode does? Start at `compare`.

    python -m noise_cancelling.simulate_continuous recordings/*.mp3

Ear mode corrects its anti-tones every 0.6 s and holds each tone's level as heard in silence. `follow_continuously`
instead corrects every `STEP_SEC` from the last `WINDOW_SEC`, level and pitch too: it subtracts what its own
commands, delayed by the sound's way out and back, put into that window, so it needs no pause after a change.

Scored as `score_hums`: dB(A) off the whole sound at both ears. A simulation only: the app does not do this.
"""

from __future__ import annotations

import argparse
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np

from noise_cancelling import ear_session
from noise_cancelling import simulate_live_ears as desk
from noise_cancelling.solve.ear_aim import aim

RATE = desk.RATE
SECONDS, SETTLE = 60.0, 12.0
WINDOW_SEC, STEP_SEC = 0.4, 0.1
GAIN = 0.3  # of each new reading of the noise taken up
PITCH_GAIN = 0.05
PITCH_RANGE = 3.0  # rad/s from the calibrated pitch
MOST = 2.5  # times each tone's level at the start: it is not followed louder than this
CAUTION = 0.03  # as live mode
# The paths at the speaker test's level against those at an anti-tone's, as on axel's Mac (turns and sizes).
OFF = (1 / (1.09 * np.exp(0.11j)), 1 / 1.18, 1 / (0.93 * np.exp(-0.3j)), 1 / 1.1, np.exp(0.2j) / 1.1)
# How much louder the MacBook hears its speakers than usual, how its paths are off, and the delay assumed for
# the sound's way out (the true one is `desk.OUTPUT_SEC`, 0.03 s).
DESKS = {"ideal": (1.0, (), 0.03), "paths off": (1.0, OFF, 0.03), "delay off": (1.0, OFF, 0.08),
         "mic near noise": (0.3, OFF, 0.03), "speakers 3x": (3.0, OFF, 0.03)}


def together(heard: np.ndarray, start: int, frequencies: np.ndarray) -> np.ndarray:
    """Each tone's phasor in `heard`, which began at sample `start`, fitted all at once."""
    times = (start + np.arange(heard.size)) / RATE
    waves = [wave(2 * np.pi * f * times) for f in frequencies for wave in (np.cos, np.sin)]
    fitted = np.linalg.lstsq(np.column_stack([np.ones(heard.size), *waves]), heard, rcond=None)[0][1:]
    return fitted[0::2] - 1j * fitted[1::2]


class Continuous:
    """The loop: what was sent and when, and the noise as followed, turned back by each tone's drift."""

    def __init__(self, rig: desk.Rig, references: list, ears: list, limit: float, delay_sec: float) -> None:
        self.rig, self.limit, self.delay = rig, limit, delay_sec
        self.paths = [reference.paths for reference in references]
        self.base = np.array([reference.drift for reference in references])
        self.drift = self.base.copy()
        self.sent: deque = deque(maxlen=40)  # from when it is heard, commands, drifts
        rig.play(np.zeros((len(references), 2), dtype=complex))
        rig.sleep(1.5)
        self.held, _, mid = self.reading()
        self.held = self.held * np.exp(-1j * self.drift * mid)
        self.most = MOST * np.abs(self.held)
        self.aims = [aim(ear, abs(level), limit, CAUTION) for ear, level in zip(ears, self.held, strict=True)]
        self.before: np.ndarray | None = None
        self.send()

    def reading(self) -> tuple[np.ndarray, np.ndarray, float]:
        """Each tone at the MacBook over the last window, what our speakers put into it, and its middle."""
        size = int(WINDOW_SEC * RATE)
        start = self.rig.done - size
        microphone = self.rig.noise["mac"][start : self.rig.done] + self.rig.anti["mac"][start : self.rig.done]
        times = np.linspace(start / RATE, self.rig.done / RATE, 41)
        ours = np.zeros(len(self.paths), dtype=complex)
        began = np.array([item[0] for item in self.sent])
        for time_sec, i in zip(times, np.searchsorted(began, times, side="right") - 1, strict=True):
            if i >= 0:
                _, commands, drifts = self.sent[i]
                added = np.array([c @ p for c, p in zip(commands, self.paths, strict=True)])
                ours += added * np.exp(1j * drifts * time_sec)
        heard = together(microphone, start, np.array(self.rig.frequencies))
        return heard, ours / times.size, (start + self.rig.done) / 2.0 / RATE

    def send(self) -> None:
        commands = np.array([a * level for a, level in zip(self.aims, self.held, strict=True)])
        commands *= np.minimum(1.0, self.limit / np.maximum(np.abs(commands), 1e-12))
        self.rig.play(commands, self.drift)
        self.sent.append((self.rig.done / RATE + self.delay, commands, self.drift.copy()))

    def step(self) -> None:
        self.rig.sleep(STEP_SEC)
        heard, ours, mid = self.reading()
        noise = (heard - ours) * np.exp(-1j * self.drift * mid)
        if self.before is not None:  # noise that keeps turning means the pitch is off
            change = PITCH_GAIN * np.angle(noise * np.conj(self.before)) / STEP_SEC
            drift = np.clip(self.drift + change, self.base - PITCH_RANGE, self.base + PITCH_RANGE)
            turn = np.exp(-1j * (drift - self.drift) * mid)
            self.held, noise, self.drift = self.held * turn, noise * turn, drift
        self.before = noise
        self.held = self.held + GAIN * (noise - self.held)
        self.held *= np.minimum(1.0, self.most / np.maximum(np.abs(self.held), 1e-12))
        self.send()


def follow_continuously(noise: np.ndarray, name: str) -> float:
    """dB(A) quieter at the ears on the desk `name`, the head still."""
    mac_hears, off, delay_sec = DESKS[name]
    args = ear_session.parse_args([])
    settings = desk.Settings(seconds=SECONDS)
    looped = np.resize(noise, int((SECONDS + 30.0) * RATE))
    rig = desk.Rig(desk._scaled(looped, settings, args.max_anti_amplitude))
    rig.mac_hears, rig.at_test_level = mac_hears, off
    if not rig.find_tones(desk.LISTEN_SEC, settings.max_tones, settings.floor_db):
        return 0.0
    references = ear_session.tune_in(rig, ear_session.learn_speakers(args, rig, len(rig.frequencies)))
    began = rig.done
    loop = Continuous(rig, references, rig.ears(settings.path_error), args.max_anti_amplitude, delay_sec)
    for _ in range(int((SECONDS - 5.0) / STEP_SEC)):
        loop.step()
    first = began + int(SETTLE * RATE)
    return float(np.mean([desk.scores(rig.noise[p][first : rig.done], rig.noise[p][first : rig.done]
                                      + rig.anti[p][first : rig.done], 100.0)["whole_a"] for p in desk.EARS]))


def compare(path: Path, desks: list[str]) -> list:
    """Ear mode on the usual desk, then continuous following on each desk."""
    noise = desk.load(path)
    today = desk.run(np.resize(noise, max(noise.size, 30 * RATE)), desk.Settings(seconds=40.0))["ears"]
    now = float(np.mean([ear["whole_a"] for ear in today.values()])) if today else 0.0
    return [path.stem, round(now, 1), *[round(follow_continuously(noise, name), 1) for name in desks]]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("recordings", nargs="+", type=Path)
    parser.add_argument("--desks", nargs="+", default=list(DESKS), choices=list(DESKS))
    args = parser.parse_args(argv)
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(partial(compare, desks=args.desks), args.recordings))
    print(" | ".join(["recording", "ear mode today", *args.desks]))
    for row in rows:
        print(" | ".join(str(value) for value in row))
    values = np.array([row[1:] for row in rows], dtype=float)
    for label, found in (("mean", values.mean(axis=0).round(2)), ("at least 1 dB", (values >= 1).sum(axis=0)),
                         ("at least 3 dB", (values >= 3).sum(axis=0))):
        print(" | ".join([label, *[str(value) for value in found]]))


if __name__ == "__main__":
    main()
