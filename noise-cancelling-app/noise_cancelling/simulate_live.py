"""Live mode against a recorded noise, scored on the whole sound as ears weigh it. Start at `run`.

    python -m noise_cancelling.simulate_live sounds/*.wav --max-tones 1 3 5

The real `Live` session and the real tone player, in made-up time. What the phone hears is the recording plus
the player's output, later and quieter. The score is the level of all of it with cancelling on against off,
A-weighted: the number a listener beside the phone would get on this desk. The desk is kinder than a real one:
one flat path, no echoes, speakers as strong at every pitch.
"""

from __future__ import annotations

import argparse
import cmath
import math
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

from noise_cancelling.listen.hum_check import a_weight
from noise_cancelling.listen.readings import demodulate
from noise_cancelling.live import Live
from noise_cancelling.play.players import ToneSet

PLAY_RATE, RATE = 48_000, 8_000  # what the player renders, and what the made-up phone keeps
STEP = 0.02  # of made-up time
DELAY_SEC = 0.26  # from a command to its sound at the phone
WINDOW_SEC = 0.4  # of one tone reading
NOISE_RMS = 3e-4  # at the phone, about a room hum on the Mac's desk
PATH = 0.006  # level at the phone per unit of command
MIC_NOISE = 3e-6
CLOCK_PPM = -12.4  # the phone's clock against the player's


class Desk:
    """The phone and the speaker: everything `Live` talks to, and the clock."""

    def __init__(self, noise: np.ndarray, rate: int, max_tones: int, seconds: float, seed: int = 1) -> None:
        noise = np.asarray(noise, dtype=float)
        noise = resample_poly(noise - noise.mean(), RATE, rate)
        noise *= NOISE_RMS / np.sqrt(np.mean(noise**2))
        total = int((seconds + 30.0) * RATE)
        at = np.arange(total) * (1.0 + CLOCK_PPM * 1e-6)
        self.noise = np.interp(at % noise.size, np.arange(noise.size), noise)
        self.noise += MIC_NOISE * np.random.default_rng(seed).standard_normal(total)
        self.anti = np.zeros(total)  # at the phone
        self.player = ToneSet(PLAY_RATE, max_tones)
        self.done = 0  # samples of `noise` that have been heard
        self.now = 0.0

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += max(seconds, STEP)
        step = int(STEP * RATE)
        delay = int(DELAY_SEC * RATE)
        while self.done + step <= min(int(self.now * RATE), self.noise.size - delay):
            sound = self.player.render(step * PLAY_RATE // RATE)[:: PLAY_RATE // RATE, 0]
            self.anti[self.done + delay : self.done + delay + step] = PATH * sound
            self.done += step

    def heard(self, start: int, end: int) -> np.ndarray:
        return self.noise[start:end] + self.anti[start:end]

    # as `Phone`
    def listen_for(self, frequencies) -> None:
        self.frequencies = list(frequencies)

    def record(self, label: str, seconds: float) -> tuple[np.ndarray, int]:
        self.sleep(seconds)
        return self.heard(self.done - int(seconds * RATE), self.done), RATE

    def tone_bank(self) -> dict | None:
        size = int(WINDOW_SEC * RATE)
        end = self.done - self.done % (RATE // 10)
        if end < size:
            return None
        window = self.heard(end - size, end)
        phasors = [demodulate(window, RATE, hz, end - size) for hz in self.frequencies]
        return {"window_sec": WINDOW_SEC, "window_start_sample": end - size, "window_sample_rate_hz": RATE,
                "sample_clock_id": "made up",
                "tones": [{"magnitude_dbfs": 20 * math.log10(max(abs(p), 1e-12)),
                           "reference_phase_deg": math.degrees(cmath.phase(p))} for p in phasors]}


def run(noise: np.ndarray, rate: int, *, max_tones: int = 1, seconds: float = 60.0, settle: float = 15.0,
        make=Live) -> dict:
    """Cancel `noise` for `seconds`, and score what is heard after the first `settle` of them."""
    desk = Desk(noise, rate, max_tones, seconds)
    said: list[str] = []
    session = make(desk, desk.player, max_tones=max_tones, tell=said.append, clock=desk.clock, sleep=desk.sleep)
    desk.sleep(1.0)
    session.listen()
    began = desk.done
    session.run(seconds, lambda: None)
    first, last = began + int(settle * RATE), desk.done - int(0.5 * RATE)
    off, on = desk.noise[first:last], desk.heard(first, last)
    return {"tones_hz": [round(f, 1) for f in session.frequencies], "quieter_dba": _decibels(off, on),
            "learned_again": sum("learned again" in line for line in said), "said": said}


def _decibels(off: np.ndarray, on: np.ndarray) -> float:
    weights = a_weight(np.fft.rfftfreq(off.size, 1.0 / RATE))
    power = [float(np.sum(weights * np.abs(np.fft.rfft(x)) ** 2)) for x in (off, on)]
    return 10.0 * math.log10(power[0] / power[1])


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("wav", nargs="+", type=Path)
    parser.add_argument("--max-tones", nargs="+", type=int, default=[1, 3, 5])
    parser.add_argument("--seconds", type=float, default=60.0)
    args = parser.parse_args(argv)
    for path in args.wav:
        rate, samples = wavfile.read(path)
        samples = samples if samples.ndim == 1 else samples[:, 0]
        for count in args.max_tones:
            result = run(samples.astype(float), rate, max_tones=count, seconds=args.seconds)
            print(f"{path.stem:22s} {count} tones: {result['quieter_dba']:5.1f} dB(A) quieter, learned again "
                  f"{result['learned_again']} times, tones {result['tones_hz']}", flush=True)


if __name__ == "__main__":
    main()
