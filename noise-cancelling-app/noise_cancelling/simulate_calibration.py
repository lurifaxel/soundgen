"""Simulate the whole calibration, from holding the phone at each ear to cancelling without it.

In a made-up room with one steady noise, the steps are those a user would take:

1. The MacBook microphone learns how it hears each speaker.
2. The phone is held at the left ear, then the right: noise, then each speaker twice, noise.
3. The phone is put away and the MacBook microphone alone follows the noise.

It runs the same code a session would use on these readings, then measures the true ears.
The phone is held a little off the ear, the head has moved since, microphones add noise,
the noise may wander in frequency, and the two clocks differ. Speakers are exact and linear.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass, field, replace

import numpy as np

from noise_cancelling.room.echoes import sound_at
from noise_cancelling.room.head import HEAD_RADIUS, Head
from noise_cancelling.room.speaker import loudest_command
from noise_cancelling.simulate_ears import Scene, moved, noise_position, random_room, summarize
from noise_cancelling.solve.ear_aim import REFERENCE_TURNS, TURNS, Readings, aim, measure_ear, measure_reference
from noise_cancelling.solve.ear_follow import EarFollower

MAC_MICROPHONE = (1.95, 1.75, 0.92)  # beside the left speaker
WINDOW_SEC = 2.0  # one turn, the change-over included
REFERENCE_SEC = 0.7  # one turn when only the MacBook listens
MOVE_SEC = 8.0  # to move the phone to the other ear
HUM = ((100.0, 1.0), (200.0, 0.7), (300.0, 0.5), (400.0, 0.35), (500.0, 0.25))  # as in make_hum_wav.py


@dataclass(frozen=True)
class Trial:
    scene: Scene = field(default_factory=Scene)
    off_ear_m: float = 0.02  # how far from the ear the phone was held
    moved_m: float = 0.02  # how far the head moved afterwards
    mic_noise: float = 0.01  # noise in one reading, as a share of the tone
    wander_hz: float = 0.001  # how far the noise's frequency strays in a second
    offset_hz: float = 0.02  # noise against the Mac's clock
    clock_ppm: float = 10.0  # phone clock against the Mac's
    lag_sec: float = 0.3  # how much later the Mac reading paired with a phone reading was taken
    repeats: int = 1  # times the test pattern is played through, for each measurement
    retune: bool = True  # work at the noise's frequency, once the Mac has measured it
    probe: float = 1.0  # test tone, as a share of the noise at the head
    follow_sec: float = 60.0
    noise_moved_m: float = 0.0  # how far the noise source moved after the calibration
    second_level: float = 0.0  # a second source of the tone, as a share of the first
    second_offset_hz: float = 0.02  # how far its frequency is from the first's
    interval_sec: float = 0.6  # between corrections while following
    speakers_db: float = 0.0  # change in how loud the speakers play, a quarter into the following
    lost_samples: float = 0.0  # audio lost at that moment at 48 kHz, so that the speakers sound later
    phone_agc: float = 0.0  # share of a level change that the phone's microphone gain undoes


class _Room:
    """The truth: every sound at the MacBook microphone, the phone and the ears."""

    def __init__(self, trial: Trial, frequency_hz: float, rng: np.random.Generator) -> None:
        self.trial, self.rng, self.frequency_hz = trial, rng, frequency_hz
        scene = random_room(trial.scene, rng)
        self.sources = np.vstack([noise_position(scene, rng), scene.speakers])
        self.scene = scene
        self.mac = self._hear(np.array([MAC_MICROPHONE]), scene.head)[0]
        held = np.array([_near(scene.head, ear, trial.off_ear_m, rng) for ear in scene.head.ears()])
        self.phone = self._hear(held, scene.head)
        now = moved(scene.head, trial.moved_m, rng)
        self.ears = self._hear(now.ears(), now)
        steps = np.arange(0.0, max(200.0, _length_sec(trial)), 0.1)
        frequency = trial.offset_hz + np.cumsum(rng.normal(size=steps.size)) * trial.wander_hz * math.sqrt(0.1)
        self.turns = steps, np.cumsum(frequency) * 0.1 * 2.0 * math.pi
        self.tuned = 0.0  # rad/s the session has moved its own frequency by
        self.second = None  # position of the second source
        if trial.second_level:
            self.second = noise_position(scene, rng)
            self.mac = np.append(self.mac, self._second(np.array([MAC_MICROPHONE]), scene.head))
            self.phone = np.column_stack([self.phone, self._second(held, scene.head)])
            self.ears = np.column_stack([self.ears, self._second(now.ears(), now)])
        self.head_now = now

    def _hear(self, places: np.ndarray, head: Head) -> np.ndarray:
        """Rows: places. Columns: noise, left, right, scaled as in `loudest_command`."""
        sound = sound_at(self.sources, places, head, self.scene.room, self.frequency_hz)
        center = np.asarray(self.scene.head.center)
        sound[:, 0] *= np.linalg.norm(self.sources[0] - center)
        sound[:, 1:] *= np.linalg.norm(np.mean(self.sources[1:], axis=0) - center) / 2.0
        return sound

    def _second(self, places: np.ndarray, head: Head) -> np.ndarray:
        sound = sound_at(self.second[None, :], places, head, self.scene.room, self.frequency_hz)[:, 0]
        return sound * np.linalg.norm(self.second - np.asarray(self.scene.head.center)) * self.trial.second_level

    def move_noise(self) -> None:
        """The source goes elsewhere: everything heard of it from now on is new."""
        if not self.trial.noise_moved_m:
            return
        direction = self.rng.normal(size=3)
        self.sources[0] += self.trial.noise_moved_m * direction / np.linalg.norm(direction)
        self.mac[:3] = self._hear(np.array([MAC_MICROPHONE]), self.scene.head)[0]
        self.ears[:, :3] = self._hear(self.head_now.ears(), self.head_now)

    def change_speakers(self) -> None:
        """The volume changes or audio gets lost: everywhere, the speakers sound different from now on."""
        turn = -2j * math.pi * self.frequency_hz * self.trial.lost_samples / 48_000
        change = 10.0 ** (self.trial.speakers_db / 20.0) * np.exp(turn)
        self.mac[1:3] *= change
        self.ears[:, 1:3] *= change

    def noise(self, place: np.ndarray, time_sec: float):
        """The noise at one place or several, without the speakers."""
        heard = place[..., 0] * self.noise_turn(time_sec)
        if self.second is None:
            return heard
        apart = np.exp(2j * math.pi * self.trial.second_offset_hz * time_sec)
        return heard + place[..., 3] * self.noise_turn(time_sec) * apart

    def noise_turn(self, time_sec: float) -> complex:
        return complex(np.exp(1j * (np.interp(time_sec, *self.turns) - self.tuned * time_sec)))

    def reading(self, place: np.ndarray, time_sec: float, commands: np.ndarray, noisier: float = 1.0) -> complex:
        heard = self.noise(place, time_sec) + place[1:3] @ commands
        error = complex(*self.rng.normal(size=2)) / math.sqrt(2.0)
        return complex(heard + self.trial.mic_noise * noisier * abs(place[0]) * error)


def _length_sec(trial: Trial) -> float:
    """Longer than the calibration and the following together."""
    measurement = len(TURNS) * trial.repeats * WINDOW_SEC + MOVE_SEC
    return 3.0 * measurement + trial.follow_sec + trial.lag_sec + 10.0


def run(trial: Trial, frequency_hz: float, rng: np.random.Generator) -> float:
    """Decibels gained at the true ears once the phone is gone, for one room and noise."""
    room = _Room(trial, frequency_hz, rng)
    limit = loudest_command(frequency_hz, trial.scene.headroom_db)
    pattern = np.array(TURNS * trial.repeats, dtype=complex)
    probe = min(trial.probe, limit) * pattern  # test tones have the same ceiling
    turns = len(pattern)
    quick = min(trial.probe, limit) * np.array(REFERENCE_TURNS, dtype=complex)
    times = REFERENCE_SEC * (np.arange(len(quick)) + 0.5)
    heard = [room.reading(room.mac, t, c, noisier=2.0) for t, c in zip(times, quick, strict=True)]  # short windows
    reference = measure_reference(Readings(times, np.array(heard), quick))
    if trial.retune:
        room.tuned, reference.drift = reference.drift, 0.0
    ears = []
    clock_rate = 2.0 * math.pi * frequency_hz * trial.clock_ppm * 1e-6
    for side in (0, 1):
        times = (side + 1) * (turns * WINDOW_SEC + MOVE_SEC) + WINDOW_SEC * (np.arange(turns) + 0.5)
        mac = np.array([room.reading(room.mac, t + trial.lag_sec, c) for t, c in zip(times, probe, strict=True)])
        phone = np.array([room.reading(room.phone[side], t, c) * np.exp(1j * clock_rate * t)
                          for t, c in zip(times, probe, strict=True)])
        phone *= (np.abs(phone) / abs(room.phone[side][0])) ** -trial.phone_agc
        ears.append(measure_ear(Readings(times, phone, probe), mac, reference))

    start = times[-1] + MOVE_SEC
    room.move_noise()
    quiet = np.zeros(2, dtype=complex)
    noise_now = room.reading(room.mac, start, quiet)
    follower = EarFollower(reference, aim(ears, noise_now, limit), limit)
    return _follow(room, follower, start)


def _follow(room: _Room, follower: EarFollower, start: float) -> float:
    """Cancel for a while and return the reduction over the second half."""
    trial = room.trial
    noise_energy, left_energy = 0.0, 0.0
    steps = int(trial.follow_sec / trial.interval_sec)
    for step in range(steps):
        if step == steps // 4:
            room.change_speakers()
        time_sec = start + step * trial.interval_sec
        heard_at = time_sec - trial.interval_sec * 0.4  # the middle of the window just recorded
        heard = room.reading(room.mac, heard_at, follower.commands(heard_at), noisier=2.0)
        end = heard_at + 0.1  # the last part of the window, read for how fast the noise turns
        late = room.reading(room.mac, end, follower.commands(end), noisier=3.0)
        follower.update(heard_at, heard, (end, late))
        if step < steps // 2:
            continue
        for later in time_sec + trial.interval_sec * np.array([0.25, 0.5, 0.75]):
            noise = room.noise(room.ears, later)
            left = noise + room.ears[:, 1:3] @ follower.commands(later)
            noise_energy += float(np.sum(np.abs(noise) ** 2))
            left_energy += float(np.sum(np.abs(left) ** 2))
    return -10.0 * math.log10(max(left_energy / noise_energy, 1e-6))  # 60 dB is as good as silent


def _near(head: Head, ear: np.ndarray, distance_m: float, rng: np.random.Generator) -> np.ndarray:
    """A point that far from the ear, never inside the head."""
    direction = rng.normal(size=3)
    direction /= np.linalg.norm(direction)
    outward = (ear - np.asarray(head.center)) / HEAD_RADIUS
    if direction @ outward < 0.0:
        direction -= 2.0 * (direction @ outward) * outward
    return ear + distance_m * direction


def compare(trial: Trial, frequencies: list[float], rooms: int = 100, seed: int = 1) -> list[dict[str, object]]:
    """Reduction over both ears around each frequency, over many rooms and noise positions."""
    results = []
    for frequency_hz in frequencies:
        values = []
        for room in range(rooms):
            rng = np.random.default_rng([seed, room])  # the same room whatever else is changed
            detune = 2.0 ** np.random.default_rng([seed, room, 1]).uniform(-1 / 6, 1 / 6)
            values.append(run(trial, frequency_hz * detune, rng))
        results.append(summarize(frequency_hz, "calibrated", np.array(values)))
    return results


def compare_hum(trial: Trial, rooms: int = 100, seed: int = 1) -> dict[str, object]:
    """Reduction of a whole hum, all its tones calibrated together in the same room.

    Each tone is followed on its own. Its level at the ears is taken as its level at the source.
    """
    levels = np.array([level for _, level in HUM]) ** 2
    values = []
    for room in range(rooms):
        left = [10.0 ** (-run(_harmonic(trial, k, level), frequency_hz, np.random.default_rng([seed, room])) / 10.0)
                for k, (frequency_hz, level) in enumerate(HUM, start=1)]
        values.append(-10.0 * math.log10(float(np.dot(levels, left) / levels.sum())))
    return summarize(HUM[0][0], "hum", np.array(values))


def _harmonic(trial: Trial, number: int, level: float) -> Trial:
    """One tone of the hum. A weaker tone leaves the speakers more room, as the ceiling is the same."""
    scene = replace(trial.scene, headroom_db=trial.scene.headroom_db - 20.0 * math.log10(level))
    return replace(trial, scene=scene, offset_hz=trial.offset_hz * number, wander_hz=trial.wander_hz * number)


def as_table(results: list[dict[str, object]]) -> str:
    lines = ["Reduction over both ears in dB after calibrating", "",
             f"{'Hz':>6}{'median':>9}{'worst tenth':>13}{'louder':>8}"]
    lines += [f"{r['frequency_hz']:>6g}{r['median_db']:>9.1f}{r['worst_tenth_db']:>13.1f}{r['louder_share']:>8.0%}"
              for r in results]
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frequencies", type=float, nargs="+", default=[100, 150, 200, 300, 500])
    parser.add_argument("--rooms", type=int, default=100)
    parser.add_argument("--hum", action="store_true", help="a 100 Hz hum with four harmonics instead of one tone")
    parser.add_argument("--off-ear-cm", type=float, default=2.0, help="how far from the ear the phone is held")
    parser.add_argument("--moved-cm", type=float, default=2.0, help="how far the head moves afterwards")
    parser.add_argument("--mic-noise", type=float, default=0.01, help="noise per reading, as a share of the tone")
    parser.add_argument("--wander-hz", type=float, default=0.001, help="frequency change of the noise per second")
    parser.add_argument("--lag-sec", type=float, default=0.3, help="delay between paired phone and Mac readings")
    parser.add_argument("--no-retune", action="store_true", help="keep the frequency the tone was first found at")
    parser.add_argument("--repeats", type=int, default=1, help="times the test pattern is played through")
    parser.add_argument("--noise-moved-cm", type=float, default=0.0, help="the source moves after calibrating")
    parser.add_argument("--second-level", type=float, default=0.0, help="a second source, as a share of the first")
    parser.add_argument("--second-offset-hz", type=float, default=0.02, help="its frequency against the first")
    parser.add_argument("--speakers-db", type=float, default=0.0, help="the volume changes while cancelling")
    parser.add_argument("--lost-samples", type=float, default=0.0, help="audio lost while cancelling, at 48 kHz")
    parser.add_argument("--phone-agc", type=float, default=0.0, help="share of a level change the phone undoes")
    parser.add_argument("--probe", type=float, default=1.0, help="test tone, as a share of the noise")
    parser.add_argument("--headroom-db", type=float, default=15.0)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--json", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    trial = replace(Trial(), scene=Scene(headroom_db=args.headroom_db), off_ear_m=args.off_ear_cm / 100.0,
                    moved_m=args.moved_cm / 100.0, mic_noise=args.mic_noise, wander_hz=args.wander_hz,
                    probe=args.probe, lag_sec=args.lag_sec, retune=not args.no_retune, repeats=args.repeats,
                    noise_moved_m=args.noise_moved_cm / 100.0, second_level=args.second_level,
                    second_offset_hz=args.second_offset_hz, speakers_db=args.speakers_db,
                    lost_samples=args.lost_samples, phone_agc=args.phone_agc)
    results = ([compare_hum(trial, args.rooms, args.seed)] if args.hum
               else compare(trial, args.frequencies, args.rooms, args.seed))
    print(json.dumps(results, indent=2) if args.json else as_table(results))


if __name__ == "__main__":
    main()
