"""Ear mode against a recorded noise: how much quieter the ears get, and how much they could. Start at `run`.

    python -m noise_cancelling.simulate_live_ears sounds/*.wav fan.mp3

The real speaker test, followers and runaway guard of `live_cancel.py --ears`, on a made-up desk in made-up time:
the recording reaches the MacBook microphone and both ears, the two speakers add to it, the head is still, and the
speakers never reach their limit. The ears are measured exactly unless `--path-error` says otherwise, so the
figures are what following the noise can give, not what a real desk gives.

A recording shorter than the run is repeated, its steady tones unbroken (`loop_sound`).

"at most" is the same recording with its steady tones cut out: what cancelling every one of them perfectly leaves.
"""

from __future__ import annotations

import argparse
import math
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from noise_cancelling import ear_session
from noise_cancelling.first_run.checks import Runaway, RunawayGuard
from noise_cancelling.listen.hum_check import a_weight
from noise_cancelling.listen.readings import demodulate
from noise_cancelling.listen.tones import find_tones
from noise_cancelling.loop_sound import continued
from noise_cancelling.solve.ear_aim import EarResponse
from noise_cancelling.solve.steady_follow import SteadyFollower

RATE = 8_000
LISTEN_SEC = 3.0
OUTPUT_SEC = 0.03  # from a command to the speakers playing it
MIC_NOISE = 3e-6
AIM_SHARE = 0.4  # of the speakers' limit, for the loudest tone: the noise is scaled to this
# Gain and delay in seconds, from the noise and from the left and right speaker, to each place.
NOISE = {"mac": (1.0, 0.0030), "left": (0.8, 0.0041), "right": (0.9, 0.0052)}
SPEAKERS = {"mac": ((0.8, 0.0008), (0.75, 0.0009)), "left": ((0.3, 0.0018), (0.16, 0.0026)),
            "right": ((0.15, 0.0026), (0.3, 0.0019))}
EARS = ("left", "right")
SOUND_M_S = 343.0
TEST_LEVEL = 0.04  # a command above this is as loud as the speaker test's
CEILING_HALF_WIDTH_HZ = 0.75  # cut out around each steady tone: room for a slow wander and swell
CEILING_TONES = 30


class Rig:
    """The desk as `ear_session` sees it, with a clock of its own."""

    def __init__(self, noise: np.ndarray, seed: int = 1) -> None:
        self.source = noise
        rng = np.random.default_rng(seed)
        self.noise = {place: gain * _delayed(noise, delay) + MIC_NOISE * rng.standard_normal(noise.size)
                      for place, (gain, delay) in NOISE.items()}
        self.anti = {place: np.zeros(noise.size) for place in NOISE}
        self.frequencies: list[float] = []
        self.done = 0
        self.now = 0.0
        self.commands: list[tuple[int, np.ndarray, np.ndarray]] = []  # from which sample, commands, drifts
        self.playing = (np.zeros((0, 2), dtype=complex), np.zeros(0))
        # How each tone's path to the MacBook differs at the speaker test's level from that at an anti-tone's level.
        self.at_test_level: tuple[complex, ...] = ()
        self.mac_hears = 1.0  # how much louder the MacBook hears its speakers than `SPEAKERS` says

    def find_tones(self, listen_sec: float, max_tones: int, floor_db: float = 20.0) -> list[float]:
        self.sleep(listen_sec)
        found = find_tones(self.noise["mac"][: self.done], RATE, max_tones=max_tones, max_below_strongest_db=floor_db)
        self.frequencies = [tone["frequency_hz"] for tone in found]
        return self.frequencies

    def retune(self, drifts: list[float]) -> None:
        self.frequencies = [f + d / (2.0 * math.pi) for f, d in zip(self.frequencies, drifts, strict=True)]

    def play(self, commands: np.ndarray, drifts: np.ndarray | None = None) -> None:
        drifts = np.zeros(len(self.frequencies)) if drifts is None else np.array(drifts, dtype=float)
        self.commands.append((self.done + int(OUTPUT_SEC * RATE), np.array(commands, dtype=complex), drifts))

    def loop_delay_sec(self) -> float:
        """As the sound system would say it: from a command to the microphone hearing it."""
        return OUTPUT_SEC

    def sleep(self, seconds: float) -> None:
        self.now += seconds
        end = min(int(round(self.now * RATE)), self.source.size)
        while self.done < end:
            while self.commands and self.commands[0][0] <= self.done:
                self.playing = self.commands.pop(0)[1:]
            upto = min(end, self.commands[0][0]) if self.commands else end
            self._render(self.done, upto)
            self.done = upto

    def _render(self, start: int, end: int) -> None:
        commands, drifts = self.playing
        times = np.arange(start, end) / RATE
        for i, (frequency, command, drift) in enumerate(zip(self.frequencies, commands, drifts, strict=False)):
            turning = np.exp(1j * (2.0 * math.pi * frequency + drift) * times)
            for place in NOISE:
                at = command @ self.path(place, frequency + drift / (2.0 * math.pi))
                at *= self.mac_hears if place == "mac" else 1.0
                if place == "mac" and i < len(self.at_test_level) and np.abs(command).max() > TEST_LEVEL:
                    at *= self.at_test_level[i]
                self.anti[place][start:end] += np.real(at * turning)

    def path(self, place: str, frequency: float) -> np.ndarray:
        return np.array([gain * np.exp(-2j * math.pi * frequency * delay) for gain, delay in SPEAKERS[place]])

    def mac_tones(self, seconds: float) -> tuple[np.ndarray, float]:
        start = self.done - int(seconds * RATE)
        heard = self.noise["mac"][start : self.done] + self.anti["mac"][start : self.done]
        return (np.array([demodulate(heard, RATE, f, start) for f in self.frequencies]),
                (start + self.done) / 2.0 / RATE)

    def ears(self, path_error: float, seed: int = 2, moved_m: float = 0.0) -> list[list[EarResponse]]:
        """Each tone's two ears as a calibration would find them, its paths off by `path_error` of their size.

        `moved_m` is how far the head has gone since: the noise's and each speaker's way to each ear change by
        up to that, each by its own amount.
        """
        rng = np.random.default_rng(seed)
        measured = []
        for frequency in self.frequencies:
            pair = []
            for place in EARS:
                gain, delay = NOISE[place]
                noise = gain * np.exp(-2j * math.pi * frequency * (delay - NOISE["mac"][1]))
                paths = self.path(place, frequency)
                off = (rng.standard_normal(2) + 1j * rng.standard_normal(2)) / math.sqrt(2.0)
                turned = np.exp(2j * math.pi * frequency / SOUND_M_S * moved_m * rng.uniform(-1.0, 1.0, 3))
                pair.append(EarResponse(complex(noise * turned[0]), paths * (1.0 + path_error * off) * turned[1:]))
            measured.append(pair)
        return measured


@dataclass(frozen=True)
class Settings:
    max_tones: int = 5
    floor_db: float = 20.0
    seconds: float = 60.0
    settle: float = 12.0  # of cancelling before the score counts
    path_error: float = 0.05
    follower: type = SteadyFollower


def run(noise: np.ndarray, settings: Settings = Settings()) -> dict:
    """Cancel `noise` (at `RATE`) at both ears, and score each. A stop by the guard is kept as `stopped`."""
    rig, scored, stopped = play(noise, settings)
    if scored is None:
        return {"tones_hz": [], "stopped": stopped, "ears": {}}
    return {"tones_hz": [round(f, 1) for f in rig.frequencies], "stopped": stopped, "ears": {
        place: scores(rig.noise[place][scored], rig.noise[place][scored] + rig.anti[place][scored],
                      rig.frequencies[0]) for place in EARS if scored.stop - scored.start >= RATE}}


def play(noise: np.ndarray, settings: Settings, rig_kind: type[Rig] = Rig) -> tuple[Rig, slice | None, str]:
    """The run itself: the desk as it ends up, the samples to score (none without a tone) and why it stopped."""
    args = ear_session.parse_args([])
    args.max_tones = settings.max_tones
    seconds = settings.seconds + 30.0  # room for the speaker test and the last readings
    rig = rig_kind(_scaled(continued(noise, int(seconds * RATE), RATE), settings, args.max_anti_amplitude))
    if not rig.find_tones(LISTEN_SEC, settings.max_tones, settings.floor_db):
        return rig, None, "no steady tone"
    references = ear_session.tune_in(rig, ear_session.learn_speakers(args, rig, len(rig.frequencies)))
    followers = ear_session.start_following(args, rig, references, rig.ears(settings.path_error), settings.follower)
    began, stopped = rig.done, ""
    try:
        ear_session.follow(rig, followers, settings.seconds, RunawayGuard(rig, lambda followers: None))
    except Runaway as problem:
        stopped = str(problem)
    first, last = began + int(settings.settle * RATE), min(rig.done, began + int(settings.seconds * RATE))
    return rig, slice(first, max(first, last)), stopped


def scores(off: np.ndarray, on: np.ndarray, main_hz: float) -> dict[str, float]:
    """dB quieter: the loudest tone, 90-1500 Hz as ears weigh it, and the whole sound above 40 Hz."""
    hz = np.fft.rfftfreq(off.size, 1.0 / RATE)
    spectra = [np.abs(np.fft.rfft(x)) ** 2 for x in (off, on)]

    def quieter(weights: np.ndarray) -> float:
        return _db(np.sum(weights * spectra[0]) / np.sum(weights * spectra[1]))

    size = RATE  # the tone in pieces of a second, so that a slight wander still counts as it
    power = [sum(abs(demodulate(x[i : i + size], RATE, main_hz, i)) ** 2 for i in range(0, x.size - size + 1, size))
             for x in (off, on)]
    weights = a_weight(hz)
    return {"main_tone": _db(power[0] / power[1]), "a_90_1500": quieter(weights * ((hz >= 90) & (hz <= 1500))),
            "whole_a": quieter(weights), "whole": quieter((hz >= 40).astype(float))}


def ceiling(noise: np.ndarray, count: int = CEILING_TONES) -> dict:
    """`scores` if the `count` strongest steady tones were cancelled perfectly, and how much of it they are."""
    tones = find_tones(noise, RATE, max_tones=count, min_spacing_hz=2.0, max_below_strongest_db=40.0,
                       min_prominence_db=15.0)
    if not tones:
        return {"main_tone": 0.0, "a_90_1500": 0.0, "whole_a": 0.0, "whole": 0.0, "tones": 0}
    hz = np.fft.rfftfreq(noise.size, 1.0 / RATE)
    spectrum = np.fft.rfft(noise)
    for tone in tones:
        spectrum[np.abs(hz - tone["frequency_hz"]) <= CEILING_HALF_WIDTH_HZ] = 0.0
    return {**scores(noise, np.fft.irfft(spectrum, noise.size), tones[0]["frequency_hz"]), "tones": len(tones)}


def load(path: Path) -> np.ndarray:
    """A recording of any kind as mono at `RATE`, its first two minutes."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-t", "120", "-ac", "1", "-ar", str(RATE),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    samples = np.frombuffer(raw, dtype=np.float32).astype(float)
    return samples - samples.mean()


def _scaled(noise: np.ndarray, settings: Settings, limit: float) -> np.ndarray:
    """So loud that the loudest tone asks `AIM_SHARE` of a speaker's limit."""
    found = find_tones(noise[: 10 * RATE], RATE, max_tones=1)
    level = 10.0 ** (found[0]["magnitude_dbfs"] / 20.0) if found else float(np.std(noise))
    return noise * AIM_SHARE * limit * SPEAKERS["left"][0][0] / max(level, 1e-12)


def _delayed(noise: np.ndarray, seconds: float) -> np.ndarray:
    spectrum = np.fft.rfft(noise)
    hz = np.fft.rfftfreq(noise.size, 1.0 / RATE)
    return np.fft.irfft(spectrum * np.exp(-2j * math.pi * hz * seconds), noise.size)


def _db(ratio: float) -> float:
    return float(10.0 * math.log10(max(ratio, 1e-12)))


def _said(found: dict) -> str:
    return (f"main tone {found['main_tone']:5.1f}, 90-1500 Hz {found['a_90_1500']:4.1f}, "
            f"whole {found['whole_a']:4.1f} dB(A) / {found['whole']:4.1f} dB")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("sound", nargs="+", type=Path)
    parser.add_argument("--max-tones", type=int, default=5)
    parser.add_argument("--path-error", type=float, default=Settings.path_error)
    parser.add_argument("--seconds", type=float, default=Settings.seconds)
    args = parser.parse_args(argv)
    settings = Settings(max_tones=args.max_tones, path_error=args.path_error, seconds=args.seconds)
    for path in args.sound:
        noise = load(path)
        found = run(noise, settings)
        stopped = f", STOPPED: {found['stopped']}" if found["stopped"] else ""
        print(f"{path.stem}: tones {found['tones_hz']}{stopped}")
        for ear, score in found["ears"].items():
            print(f"  {ear:5s} ear   {_said(score)}")
        for label, count in (("all tones", CEILING_TONES), ("5 tones  ", 5), ("1 tone   ", 1)):
            print(f"  at most, {label} {_said(ceiling(noise[: int(args.seconds * RATE)], count))}", flush=True)


if __name__ == "__main__":
    main()
