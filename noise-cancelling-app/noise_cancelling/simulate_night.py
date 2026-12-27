"""A night with bed mode on a made-up desk in made-up time: does it stay gentle, and recover? Start at `run`.

    python -m noise_cancelling.simulate_night

The real speaker test, `NightFollower` and `NightLevel` cancel a buzz at one ear while things happen, ten
minutes of them: rustling with a small shift of the head, a fridge that stops and starts, a turn onto the other
side and back, a voice, and the hum getting twice as loud, which trips the safety stop. For each stretch: how much
quieter the ear is than with
nothing playing, and how loud the anti-tones alone get, against the hum as it was measured.

The camera plays no part, as bed mode closes it. What a real turn does to the paths is a guess (`TURNED`).
"""

from __future__ import annotations

import argparse
import math

import numpy as np

from noise_cancelling import ear_session
from noise_cancelling.first_run.checks import Runaway, RunawayGuard
from noise_cancelling.simulate_live_ears import LISTEN_SEC, RATE, Rig
from noise_cancelling.solve.night import NightFollower, NightLevel, band_level
from noise_cancelling.solve.steady_follow import SteadyFollower
from noise_cancelling.user_mode.bed import TRIES, WAIT_SEC

SECONDS = 600.0
TONES = ((150.0, 1.0), (300.0, 0.5))
HUM = 0.01  # the loudest tone at the source; with the desk's paths the speakers have about 6 dB to spare
HISS = 2e-5
EAR = "left"
# From then on, the speakers' and the hum's paths to the ear are turned and scaled by these.
SHIFTED = (60.0, (1.1 * np.exp(0.3j), 0.95 * np.exp(-0.2j)), 1.0 * np.exp(0.1j))
TURNED = (220.0, (0.8 * np.exp(1.2j), 1.2 * np.exp(-0.5j)), 0.9 * np.exp(-0.4j))
TURNED_BACK = (285.0, *SHIFTED[1:])
RUSTLES = (60.0, 220.0, 285.0)  # as long as the head moves
FRIDGE_OFF, TALK, LOUDER = (130.0, 160.0), (270.0, 280.0), (310.0, 330.0)
STRETCHES = (("settled", 40, 60), ("head shifted 2 s ago", 62, 70), ("after the shift", 95, 128),
             ("fridge off", 132, 158), ("fridge just back", 161, 170), ("fridge back", 190, 215),
             ("turned over", 250, 268), ("voice", 270, 282),
             ("twice as loud", 312, 330), ("a minute later", 370, 400), ("at the end", 560, 600))


def noise() -> np.ndarray:
    """The buzz alone, as the speaker test hears it. The night's events are added by `Night.happen`."""
    rng = np.random.default_rng(1)
    t = np.arange(int((SECONDS + 30.0) * RATE)) / RATE
    return sum(HUM * size * np.cos(2.0 * math.pi * hz * t) for hz, size in TONES) + HISS * rng.standard_normal(t.size)


def envelope(t: np.ndarray, span: tuple[float, float]) -> np.ndarray:
    """1 inside `span`, 0 outside, with the edges spread over a second: a fridge does not click off."""
    return np.clip(np.minimum(t - span[0], span[1] - t) + 0.5, 0.0, 1.0)


class Night(Rig):
    """The desk, with a head that moves."""

    began = 0  # the sample at which the night starts

    def path(self, place: str, frequency: float) -> np.ndarray:
        paths = super().path(place, frequency)
        if place != EAR:
            return paths
        for when, speakers, _ in (TURNED_BACK, TURNED, SHIFTED):
            if self.began and self.done >= self.began + int(when * RATE):
                return paths * np.array(speakers)
        return paths

    def other_sound(self) -> float:
        return band_level(self.noise["mac"][max(0, self.done - int(0.4 * RATE)) : self.done], RATE)

    def happen(self) -> None:
        """The night's events, in the hum at every microphone. Call once `began` is set."""
        t = (np.arange(self.source.size) - self.began) / RATE
        level = (1.0 - envelope(t, FRIDGE_OFF)) * (1.0 + envelope(t, LOUDER))
        ear = self.noise[EAR]
        spectrum, size = np.fft.rfft(ear), ear.size
        for when, _, factor in (SHIFTED, TURNED, TURNED_BACK):  # from each move on, the ear hears the hum differently
            after = t >= when
            ear[after] = np.fft.irfft(spectrum * factor, size)[after]
        other = np.zeros(t.size)
        rng = np.random.default_rng(2)
        for span in (*((at, at + 2.0) for at in RUSTLES), TALK):
            inside = envelope(t, span)
            other += HUM * 0.3 * inside * rng.standard_normal(t.size)
        for place in self.noise:
            self.noise[place] = self.noise[place] * level + other


def run(follower: type = NightFollower, night_level: bool = True, path_error: float = 0.05,
        try_again: bool = True) -> dict:
    args = ear_session.parse_args([])
    rig = Night(noise())
    rig.find_tones(LISTEN_SEC, len(TONES))
    references = ear_session.tune_in(rig, ear_session.learn_speakers(args, rig, len(rig.frequencies)))
    ears = [[pair[0]] for pair in rig.ears(path_error)]  # one ear
    followers = ear_session.start_following(args, rig, references, ears, follower)
    night = NightLevel(lambda: rig.now)
    measured = np.abs(rig.mac_tones(1.0)[0])
    if night_level:
        night.limit(followers, measured)
    rig.began = rig.done
    rig.happen()
    gains: list[float] = []

    def steer(followers: list) -> None:
        if night_level:
            night.step(followers, rig.other_sound())
        gains.append(night.gain)

    stopped, tries = "", 0
    ends = rig.began + int(SECONDS * RATE)
    while rig.done < ends:
        try:
            ear_session.follow(rig, followers, (ends - rig.done) / RATE, RunawayGuard(rig, steer))
            break
        except Runaway as problem:
            stopped = str(problem)
            if not try_again or tries >= TRIES:
                break
            tries += 1
            rig.play(np.zeros((len(rig.frequencies), 2), dtype=complex))
            rig.sleep(WAIT_SEC * 2 ** (tries - 1))
            followers = ear_session.start_following(args, rig, references, ears, follower)
            if night_level:  # what was measured still sets the limit
                night.limit(followers, measured)
    return {"stopped": stopped, "lost": followers[0].lost, "tries": tries, "rustles": night.rustles,
            "stretches": {name: stretch(rig, first, last) for name, first, last in STRETCHES}}


def stretch(rig: Night, first: float, last: float) -> dict:
    """Quieter in dB, and the loudest second of the anti-tones and of both together against the measured hum."""
    a, b = (rig.began + int(at * RATE) for at in (first, last))
    hum, anti = rig.noise[EAR][a:b], rig.anti[EAR][a:b]
    measured = rig.noise[EAR][rig.began : rig.began + 30 * RATE]
    usual = float(np.mean(measured**2))

    def loudest(sound: np.ndarray) -> float:
        seconds = sound[: sound.size // RATE * RATE].reshape(-1, RATE)
        return 10.0 * math.log10(max(float(np.mean(seconds**2, axis=1).max()), 1e-20) / usual)

    return {"quieter": 10.0 * math.log10(max(float(np.mean(hum**2)), 1e-20)
                                         / max(float(np.mean((hum + anti) ** 2)), 1e-20)),
            "anti": loudest(anti), "heard": loudest(hum + anti), "hum": loudest(hum)}


def main() -> None:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args()
    for label, follower in (("bed mode", NightFollower), ("as in the day", SteadyFollower)):
        found = run(follower, night_level=follower is NightFollower)
        print(f"\n{label}: faded down {found['rustles']} times; started again {found['tries']} times; "
              f"safety stop: {found['stopped'] or found['lost'] or 'no'}")
        print(f"{'':24}{'quieter dB':>11}{'loudest anti':>14}{'loudest heard':>15}{'hum alone':>11}")
        for name, row in found["stretches"].items():
            quieter = f"{row['quieter']:11.1f}" if name != "fridge off" else f"{'-':>11}"
            print(f"{name:24}{quieter}{row['anti']:14.1f}{row['heard']:15.1f}{row['hum']:11.1f}")


if __name__ == "__main__":
    main()
