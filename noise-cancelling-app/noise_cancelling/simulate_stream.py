"""The fast live mode against a recorded noise, in made-up time. Plays nothing. Start at `main`.

    python -m noise_cancelling.simulate_stream originals/*.mp3 --max-tones 5 --loop-sec 0.1 0.26

The real `StreamLive` session and tone player. The phone hears the recording plus the player's output, which
arrives `--loop-sec` after it is rendered (speaker buffer, air and microphone) and reaches the Mac a little
later still. The phone's clock runs off the Mac's and starts somewhere else. The score is A-weighted on the
whole sound. The desk is kinder than a real one: one flat path and no echoes.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly, sosfilt

from noise_cancelling.play.players import ToneSet
from noise_cancelling.simulate_live import CLOCK_PPM, MIC_NOISE, NOISE_RMS, PATH, PLAY_RATE, RATE, _decibels
from noise_cancelling.simulate_prediction import load
from noise_cancelling.stream_live import StreamLive

BLOCK_SEC = 0.01  # of the player
STEP_SEC = 0.02  # between the phone's blocks reaching the Mac
NETWORK_SEC = 0.04
ORIGIN = 123_457  # the phone's sample number when the player starts
RATIO = PLAY_RATE // RATE


class Desk:
    """The phone's stream and the speaker: everything `StreamLive` talks to, and the clock."""

    def __init__(self, noise: np.ndarray, rate: int, max_tones: int, seconds: float, loop_sec: float,
                 echoes: tuple[tuple[float, float], ...] = (), hiss: float = MIC_NOISE,
                 jumps: tuple[tuple[float, float], ...] = (), speaker: np.ndarray | None = None) -> None:
        self.speaker = speaker  # a filter (at the phone's rate) on what the speakers put out
        self.ringing = None if speaker is None else np.zeros((len(speaker), 2))
        self.jumps = list(jumps)  # (at this second, the loop grows by this many seconds): sound gone missing
        self.echoes = ((0.0, 1.0), *echoes)  # how much later, in seconds, and how strong each arrival is
        noise = resample_poly(noise - np.mean(noise), RATE, rate)
        noise *= NOISE_RMS / np.sqrt(np.mean(noise**2))
        total = int((seconds + 30.0) * RATE)
        self.noise = np.interp(np.arange(total) % noise.size, np.arange(noise.size), noise)
        self.noise += hiss * np.random.default_rng(1).standard_normal(total)
        self.anti = np.zeros(total)  # at the phone
        self.out = np.zeros(total * RATIO + PLAY_RATE)  # what the player rendered
        self.player = ToneSet(PLAY_RATE, max_tones)
        self.lag = loop_sec * RATE
        self.rendered = self.mixed = 0
        self.now = 0.0

    def clock(self) -> float:
        return self.now

    def pass_time(self, seconds: float) -> None:
        self.now += seconds
        while self.jumps and self.now >= self.jumps[0][0]:
            self.lag += self.jumps.pop(0)[1] * RATE
        block = int(BLOCK_SEC * PLAY_RATE)
        while self.rendered + block <= self.now * PLAY_RATE:
            self.out[self.rendered : self.rendered + block] = self.player.render(block)[:, 0]
            self.rendered += block
        ready = min(int((self.now - NETWORK_SEC) * RATE), len(self.noise))
        if ready > self.mixed:
            numbers = np.arange(self.mixed, ready)
            sound = 0.0
            for later, strength in self.echoes:
                at = (numbers - self.lag - later * RATE) / (1 + CLOCK_PPM * 1e-6) * RATIO
                low = np.floor(at).astype(int)
                part = at - low
                sound += strength * np.where(low >= 0, (1 - part) * self.out[low] + part * self.out[low + 1], 0.0)
            if self.speaker is not None:
                sound, self.ringing = sosfilt(self.speaker, sound, zi=self.ringing)
            self.anti[self.mixed : ready] = PATH * sound
            self.mixed = ready

    def heard(self, start: int, end: int) -> np.ndarray:
        return self.noise[start:end] + self.anti[start:end]

    # as `Phone`
    def listen_for(self, frequencies) -> None:
        pass

    def stream(self, clock: str, after: int):
        self.pass_time(STEP_SEC)
        start = max(after - ORIGIN, 0) if clock == "made up" else max(self.mixed - 1, 0)
        return "made up", float(RATE), ORIGIN + start, self.heard(start, self.mixed).astype(np.float32).astype(float)


def run(noise: np.ndarray, rate: int, *, max_tones: int = 5, seconds: float = 60.0, settle: float = 15.0,
        loop_sec: float = 0.1, predictor: str = "linear", **room) -> dict:
    """Cancel `noise` for `seconds`, and score what is heard after the first `settle` of them."""
    desk = Desk(noise, rate, max_tones, seconds, loop_sec, **room)
    said: list[str] = []
    session = StreamLive(desk, desk.player, max_tones=max_tones, predictor=predictor, tell=said.append,
                         clock=desk.clock)
    desk.pass_time(1.0)
    session.listen()
    began = desk.mixed
    session.run(seconds, lambda: None)
    first, last = began + int(settle * RATE), desk.mixed - int(0.5 * RATE)
    return {"quieter_dba": _decibels(desk.noise[first:last], desk.heard(first, last)), "said": said,
            "learned_again": sum("learned again" in line for line in said),
            "tones_hz": [round(f, 1) for f in session.frequencies], "drift_ppm": 1e6 * session.drift}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("recordings", nargs="+", type=Path)
    parser.add_argument("--max-tones", type=int, default=5)
    parser.add_argument("--loop-sec", nargs="+", type=float, default=[0.1, 0.26])
    parser.add_argument("--seconds", type=float, default=60.0)
    args = parser.parse_args(argv)
    for path in args.recordings:
        samples, rate = load(path, args.seconds + 8.0)
        seconds = min(args.seconds, len(samples) / rate - 6.0)
        for loop_sec in args.loop_sec:
            for predictor in ("hold", "linear"):
                got = run(samples, rate, max_tones=args.max_tones, seconds=seconds,
                          settle=min(12.0, seconds / 3), loop_sec=loop_sec, predictor=predictor)
                print(f"{path.name}: loop {loop_sec} s, {predictor}: {got['quieter_dba']:.1f} dB(A), "
                      f"learned again {got['learned_again']}, drift {got['drift_ppm']:.0f} ppm", flush=True)


if __name__ == "__main__":
    main()
