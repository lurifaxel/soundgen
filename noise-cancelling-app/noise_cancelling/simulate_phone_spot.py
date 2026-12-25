"""Simulate the phone left near the head as a second reference, beside the MacBook microphone.

The anti-tones are sized from the noise at the Mac. On 2026-12-25 that stopped matching the noise at the ear.
Here the phone lies at a fixed spot (a shoulder), is measured there once after the two ears, and from then on
says how much the noise at the spot has changed against the Mac's, which corrects the aim for both ears:
`share = (phone - its speaker paths x commands) / (calibrated ratio x Mac noise)`.

The phone's clock is not the Mac's. The app takes the rate out; `--clock` is what is left of it, in radians per
second at 100 Hz, which turns the correction further and further wrong.

    python -m noise_cancelling.simulate_phone_spot

See docs/experiments/2026-12-25_13-38_phone_as_a_second_reference_simulated.md.
"""

from __future__ import annotations

import argparse
import collections
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np

from noise_cancelling.simulate_calibration import MOVE_SEC, WINDOW_SEC, Trial, _near
from noise_cancelling.simulate_ear_feedback import DRIFTS, RUN_SEC
from noise_cancelling.simulate_finetune import Tuning, _Session
from noise_cancelling.solve.ear_aim import TURNS, Readings, Reference, measure_ear

SPOT_M = np.array((0.18, -0.02, -0.14))  # from the middle of the head: out to the side and down, on a shoulder
AVERAGED_READINGS = 8  # of the phone, about 5 s


class _Spot(_Session):
    """A session with the phone at a spot, keeping count of the noise left at both ears."""

    drift = None

    def place_phone(self, clock: float) -> None:
        """Put the phone at the spot and measure it there, as an ear is."""
        room, trial = self.room, self.tuning.trial
        side = SPOT_M * ((1, 1, 1) if room.rng.random() < 0.5 else (-1, 1, 1))  # either shoulder
        point = _near(room.head_now, np.asarray(room.head_now.center) + side, 0.0, room.rng)
        self.spot = room._hear(point[None, :], room.head_now)[0]
        probe = min(trial.probe, self.limit) * np.array(TURNS * trial.repeats, dtype=complex)
        start = self.time + MOVE_SEC
        times = start + WINDOW_SEC * (np.arange(len(probe)) + 0.5)
        mac = np.array([room.reading(room.mac, t, c) for t, c in zip(times, probe, strict=True)])
        phone = np.array([room.reading(self.spot, t, c) for t, c in zip(times, probe, strict=True)])
        reference = Reference(self.follower.reference.paths, self.follower.reference.drift)
        self.known = measure_ear(Readings(times, phone, probe), mac, reference)
        self.time = times[-1] + MOVE_SEC
        self.follower.pause()
        self.clock = clock * room.frequency_hz / 100.0

    def run(self, drift, use_phone: bool, delay_sec: float) -> np.ndarray:
        """Decibels quieter at the ears over the second half: a row for the head still, one for it moved 2 cm."""
        room = self.room
        self.follow(8)
        calibrated, began, mac_noise = self.follower.aim.copy(), self.time, room.mac[0]
        shares: collections.deque = collections.deque(maxlen=AVERAGED_READINGS)
        on_the_way: collections.deque = collections.deque()
        energy = np.zeros((2, 2, 2))  # head still or moved; ear; noise alone and what is left
        while self.time - began < RUN_SEC:
            room.mac[0] = mac_noise * drift(self.time - began)
            self.follow(1)
            at = self.time + 0.05
            commands = self.follower.commands(at)
            if use_phone and self.follower.previous and np.abs(commands).max() > 0:
                noise = room.reading(room.mac, at, commands) - commands @ self.follower.reference.paths
                heard = room.reading(self.spot, at, commands) * np.exp(1j * self.clock * (self.time - began))
                on_the_way.append((self.time + delay_sec,
                                   (heard - commands @ self.known.paths) / (self.known.noise * noise)))
                while on_the_way and on_the_way[0][0] <= self.time:
                    shares.append(on_the_way.popleft()[1])
                if shares:
                    share = np.mean(shares)
                    share *= min(1.0, 2.0 / max(abs(share), 1e-12))  # a wild reading does not get far
                    self.follower.aim = calibrated * share
            if self.time - began < RUN_SEC / 2:
                continue
            for i, ears in enumerate((self.after[0], self.after[1])):
                noise_there = room.noise(ears, self.time)
                left = noise_there + ears[:, 1:3] @ self.follower.commands(self.time)
                energy[i] += np.column_stack([np.abs(noise_there) ** 2, np.abs(left) ** 2])
        return 10.0 * np.log10(energy[:, :, 0] / np.maximum(energy[:, :, 1], 1e-30))


def run_room(job: tuple[float, int, str, float, float]) -> list[np.ndarray]:
    """The Mac alone, and with the phone's help, in one room."""
    frequency_hz, number, drift, delay_sec, clock = job
    found = []
    for use_phone in (False, True):
        session = _Spot(Tuning(replace(Trial(), mic_noise=0.01), 0.0), frequency_hz, [1, number])
        session.place_phone(clock)
        found.append(session.run(DRIFTS[drift], use_phone, delay_sec))
    return found


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frequencies", type=float, nargs="+", default=[100, 400])
    parser.add_argument("--rooms", type=int, default=100)
    parser.add_argument("--delay-sec", type=float, default=0.5, help="for the phone's reading to reach the Mac")
    parser.add_argument("--clock", type=float, nargs="+", default=[0.0, 0.002, 0.01])
    args = parser.parse_args(argv)
    print("median dB quieter, left / right ear, over the second minute")
    with ProcessPoolExecutor() as pool:
        for frequency_hz in args.frequencies:
            for drift in DRIFTS:
                for clock in args.clock:
                    jobs = [(frequency_hz, n, drift, args.delay_sec, clock) for n in range(args.rooms)]
                    found = np.array(list(pool.map(run_room, jobs)))  # room, phone, head, ear
                    mac, both = np.median(found, axis=0)
                    worse = np.mean((found[:, 1] - found[:, 0]).min(axis=2) < -1.0, axis=0)
                    print(f"{frequency_hz:g} Hz, {drift:<23} clock {clock:<6g}"
                          + "".join(f" | {head}: Mac {mac[i][0]:4.1f} / {mac[i][1]:4.1f}, with phone "
                                    f"{both[i][0]:4.1f} / {both[i][1]:4.1f}, worse in {worse[i]:.0%}"
                                    for i, head in enumerate(("head still", "head 2 cm off"))), flush=True)


if __name__ == "__main__":
    main()
