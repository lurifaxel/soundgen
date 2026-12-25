"""Simulate the phone staying at one ear and correcting the aim while the noise's ratio to the Mac drifts.

On 2026-12-25 the noise at the MacBook microphone fell 30% while at the ear it did not, and the anti-tone,
sized from the Mac, was 30% too weak from then on. Here the same happens in the made-up room of
`simulate_finetune.py`, and the phone, held 2 cm off the ear, keeps correcting the aim with `tune_ear`,
which uses only the level the phone hears.

    python -m noise_cancelling.simulate_ear_feedback

See docs/experiments/2026-12-25_13-35_phone_feedback_at_one_ear_simulated.md.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np

from noise_cancelling.simulate_calibration import Trial
from noise_cancelling.simulate_finetune import Tuning, _Session, tune_ear
from noise_cancelling.solve.ear_follow import RIPPLE

RUN_SEC = 120.0
# Correct only while the phone hears more than this share of the noise (-10 dB): probing a quiet ear costs more
# than it gains, at both ears.
GATE = 0.3
DRIFTS = {  # what the Mac hears of the noise, as a share of what it heard when calibrating
    "no drift": lambda sec: 1.0,
    "30% down at once": lambda sec: 0.7,
    "30% down over a minute": lambda sec: 1.0 - 0.3 * min(sec / 60.0, 1.0),
}


class _Drifting(_Session):
    """A session whose Mac hears the noise change, and that keeps count of the noise left at both ears."""

    drift = None  # set once calibrated

    def follow(self, corrections: int) -> None:
        for _ in range(corrections):
            if self.drift is not None:
                self.room.mac[0] = self.mac_noise * self.drift(self.time - self.began)
            super().follow(1)
            if self.drift is not None:
                self._count()

    def start(self, drift) -> None:
        self.mac_noise, self.began, self.drift = self.room.mac[0], self.time, drift
        self.energy = np.zeros((2, 2))  # ear; noise alone and what is left

    def _count(self) -> None:
        if self.time - self.began < RUN_SEC / 2:  # the second half, when the change has happened
            return
        commands = self.follower.commands(self.time)
        noise = self.room.noise(self.stays, self.time)
        self.energy += np.column_stack([np.abs(noise) ** 2,
                                        np.abs(noise + self.stays[:, 1:3] @ commands) ** 2])

    def run(self, feedback: bool, delay_sec: float) -> np.ndarray:
        """Decibels quieter at the left and right ear over the second half of the run."""
        def caps() -> np.ndarray:
            return np.array([self.limit / (1.0 + RIPPLE) / abs(self.follower.previous[1])])

        late = int(round(delay_sec / self.room.trial.interval_sec))
        calibrated = self.follower.aim[None, :]

        def heard(tried: np.ndarray) -> np.ndarray:
            level = self.measure(0, tried)
            self.follow(late)  # the reading is on its way from the phone
            return level

        while self.time - self.began < RUN_SEC:
            loud = feedback and self.measure(0, self.follower.aim[None, :])[0] > GATE * abs(self.noise[0])
            if loud:
                aims = tune_ear(self.follower.aim[None, :], self.noise[None, :], self.paths[None, :, :], 0, heard,
                                caps(), calibrated=calibrated)
                self.follower.aim = aims[0]
            else:
                self.follow(4)
        return 10.0 * np.log10(self.energy[:, 0] / np.maximum(self.energy[:, 1], 1e-30))


def run_room(job: tuple[float, int, str, float]) -> list[np.ndarray]:
    """Without and with feedback, in one room."""
    frequency_hz, number, drift, delay_sec = job
    tuning = Tuning(replace(Trial(), off_ear_m=0.02, mic_noise=0.01), 0.003)
    found = []
    for feedback in (False, True):
        session = _Drifting(tuning, frequency_hz, [1, number])
        session.start(DRIFTS[drift])
        found.append(session.run(feedback, delay_sec))
    return found


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frequencies", type=float, nargs="+", default=[100, 200, 400])
    parser.add_argument("--rooms", type=int, default=100)
    parser.add_argument("--delay-sec", type=float, default=0.5, help="for the phone's reading to reach the Mac")
    args = parser.parse_args(argv)
    print("median dB quieter, left (the phone's) / right, over the second minute")
    with ProcessPoolExecutor() as pool:
        for frequency_hz in args.frequencies:
            for drift in DRIFTS:
                jobs = [(frequency_hz, number, drift, args.delay_sec) for number in range(args.rooms)]
                found = np.array(list(pool.map(run_room, jobs)))  # room, feedback, ear
                without, with_it = np.median(found, axis=0)
                worse = np.mean(found[:, 1] - found[:, 0] < -1.0, axis=0)
                print(f"{frequency_hz:g} Hz, {drift:<23} without {without[0]:5.1f} / {without[1]:5.1f}   with "
                      f"{with_it[0]:5.1f} / {with_it[1]:5.1f}   over 1 dB worse in {worse[0]:.0%} / {worse[1]:.0%}",
                      flush=True)


if __name__ == "__main__":
    main()
