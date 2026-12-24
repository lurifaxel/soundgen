"""Simulate fine-tuning the aim with the phone back at each ear, after the calibration.

The room, calibration and follower are those of `simulate_calibration.py`. Then the phone visits an
ear again while the anti-tone plays and `tune_ear` corrects the aim from its level. The head
is where it had moved to after calibrating, the phone is held a little off the ear again, and the hand
wobbles. Afterwards the phone is put away, the head moves again or not, and the true ears are measured.

    python -m noise_cancelling.simulate_finetune

It lives here and not in `solve/` because it did not earn its place in a session: see
docs/experiments/2026-12-24_22-05_fine_tuning_at_the_ear.md.

`tune_ear` uses only the level the phone hears, so nothing depends on the phone's clock. Three small
known changes to what the ear gets, a third of a turn apart, show how large the remainder is and which
way it points. The changes are made so that, as calibrated, the other ear hears no difference.
"""

from __future__ import annotations

import argparse
import copy
import math
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field, replace

import numpy as np

from noise_cancelling.room.speaker import best_commands, loudest_command
from noise_cancelling.simulate_calibration import (
    MOVE_SEC,
    REFERENCE_SEC,
    WINDOW_SEC,
    Trial,
    _near,
    _Room,
)
from noise_cancelling.simulate_ears import moved
from noise_cancelling.solve.ear_aim import REFERENCE_TURNS, TURNS, Readings, aim, measure_ear, measure_reference
from noise_cancelling.solve.ear_follow import RIPPLE, EarFollower

AFTER_CM = (0.0, 2.0, 5.0)  # how far the head moves once the phone is put away
CORRECTIONS = 2  # of the follower between a change of aim and the phone's reading
AVERAGED = 3  # further corrections the phone's reading spans
WOBBLE_STEP = 0.01  # the field around the phone is taken as even over about this far
EVALUATE = 40  # corrections after putting the phone down; the second half is measured
ROUNDS = 1
PROBES = np.exp(2j * np.pi * np.arange(3) / 3.0)
LARGEST_PROBE, SMALLEST_PROBE = 0.3, 0.05  # of the noise at the ear
LARGEST_PROBE_CHANGE = 0.25  # of the aim's size: where the two ears are hard to tell apart, probe less
LARGEST_STEP = 0.5  # correction in one round, of the noise at the ear
MOST_CHANGE = 0.5  # of the aim's size: how far fine-tuning may ever move it
KEEP_BELOW = 0.9  # a correction is kept only if the level falls to this share or less
DAMPING = 0.01  # holds the change small where both speakers sound nearly alike at the two ears
PERFECT = "perfect reading at phone"  # the best any fine-tuning could do with the phone where it was held
# Which ears are tuned, in order, and whether the other ear is spared.
PLANS = {"left only": ((0,), True), "left, right": ((0, 1), True), "left, right, left": ((0, 1, 0), True),
         "not sparing the other ear": ((0, 1), False)}


def tune_ear(aims: np.ndarray, noise: np.ndarray, paths: np.ndarray, side: int,
             measure: Callable[[np.ndarray], np.ndarray], caps: np.ndarray, rounds: int = ROUNDS,
             spare_other_ear: bool = True, calibrated: np.ndarray | None = None) -> np.ndarray:
    """Correct the aims for the ear at `side` (0 left, 1 right). Returns the new aims.

    `aims` and the result have a row per tone: left and right speaker. `noise` (tone, ear) and
    `paths` (tone, ear, speaker) are from the calibration. `caps` is the most each tone's aim may
    ask of one speaker. `measure(aims)` plays those aims and returns each tone's level at the phone,
    per unit of noise at the MacBook microphone. `calibrated` is the aim the limit on the total change
    is measured from, when an earlier visit has already moved `aims`.
    """
    toward = np.array([_toward(tone, side, spare_other_ear) for tone in paths])
    size = np.abs(noise[:, side])
    first, best = aims if calibrated is None else calibrated, aims
    heard = measure(best)
    for _ in range(rounds):
        most = LARGEST_PROBE_CHANGE * np.linalg.norm(first, axis=1) / np.linalg.norm(toward, axis=1)
        probe = np.minimum(np.clip(heard, SMALLEST_PROBE * size, LARGEST_PROBE * size), most)
        tries = [_capped(best + (probe * turn)[:, None] * toward, caps) for turn in PROBES]
        levels = np.array([heard] + [measure(tried) for tried in tries])  # reading, tone
        # What each probe really added at this ear: less than asked where a speaker was at its cap.
        offsets = np.array([np.zeros(len(best))] + [np.sum(paths[:, side] * (tried - best), axis=1) for tried in tries])
        left_over = np.array([_left_over(levels[:, i], offsets[:, i]) for i in range(len(best))])
        left_over *= np.minimum(1.0, LARGEST_STEP * size / np.maximum(np.abs(left_over), 1e-12))
        tried = _capped(_bounded(best - left_over[:, None] * toward, first), caps)
        now = measure(tried)
        better = now < KEEP_BELOW * heard
        best = np.where(better[:, None], tried, best)
        heard = np.where(better, now, heard)
        if not better.any():
            break
    return best


def _capped(aims: np.ndarray, caps: np.ndarray) -> np.ndarray:
    return aims * np.minimum(1.0, caps[:, None] / np.maximum(np.abs(aims), 1e-12))


def _toward(paths: np.ndarray, side: int, spare_other_ear: bool) -> np.ndarray:
    """What to add to the two speakers to add one unit at this ear and, if asked, none at the other."""
    rows = paths if spare_other_ear else paths[side : side + 1]
    target = np.zeros(len(rows), dtype=complex)
    target[side if spare_other_ear else 0] = 1.0
    damping = DAMPING * float(np.linalg.norm(rows) ** 2) / len(rows)
    return np.linalg.solve(rows.conj().T @ rows + damping * np.eye(2), rows.conj().T @ target)


def _left_over(levels: np.ndarray, offsets: np.ndarray) -> complex:
    """The remainder r, from the levels |r + offset| heard with each offset added."""
    # level^2 - |offset|^2 = |r|^2 + 2 Re(r conj(offset)): linear in |r|^2 and the two parts of r.
    table = np.column_stack([np.ones(len(offsets)), 2.0 * offsets.real, 2.0 * offsets.imag])
    found = np.linalg.lstsq(table, levels**2 - np.abs(offsets) ** 2, rcond=None)[0]
    return complex(found[1], found[2])


def _bounded(aims: np.ndarray, first: np.ndarray) -> np.ndarray:
    """No tone's aim strays further from where fine-tuning began than a share of its size."""
    change = aims - first
    allowed = MOST_CHANGE * np.linalg.norm(first, axis=1)
    share = np.minimum(1.0, allowed / np.maximum(np.linalg.norm(change, axis=1), 1e-12))
    return first + change * share[:, None]


@dataclass(frozen=True)
class Tuning:
    trial: Trial = field(default_factory=Trial)
    wobble_m: float = 0.003  # hand movement between readings, each direction
    speakers_db: float = 0.0  # the anti-tones play this much louder than the test tones said
    speakers_deg: float = 0.0  # and this much later, in degrees of the tone
    rounds: int = 1


class _Held:
    """The phone held near one ear: the field there, and how it changes as the hand moves."""

    def __init__(self, room: _Room, ear: np.ndarray, off_m: float, rng: np.random.Generator) -> None:
        point = _near(room.head_now, ear, off_m, rng)
        outward = WOBBLE_STEP * np.sign(point - np.asarray(room.head_now.center) + 1e-12)  # stays out of the head
        fields = room._hear(np.vstack([point, point + np.diag(outward)]), room.head_now)
        self.here = fields[0]
        self.slope = (fields[1:] - fields[0]) / outward[:, None]

    def place(self, wobble_m: float, rng: np.random.Generator) -> np.ndarray:
        return self.here + rng.normal(scale=wobble_m, size=3) @ self.slope


class _Session:
    """One room after calibrating: the follower plays, the phone comes and goes."""

    def __init__(self, tuning: Tuning, frequency_hz: float, seed: list[int]) -> None:
        trial = tuning.trial
        self.tuning = tuning
        rng = np.random.default_rng(seed)
        room = self.room = _Room(replace(trial, follow_sec=300.0), frequency_hz, rng)
        self.limit = loudest_command(frequency_hz, trial.scene.headroom_db)
        self.follower, self.noise, self.paths, self.time = _calibrate(room, trial, self.limit)
        change = 10.0 ** (tuning.speakers_db / 20.0) * np.exp(-1j * math.radians(tuning.speakers_deg))
        room.mac[1:3] *= change
        self.held = [_Held(room, ear, trial.off_ear_m, rng) for ear in room.head_now.ears()]
        for held in self.held:
            held.here[1:3] *= change
            held.slope[:, 1:3] *= change
        stays = room.head_now
        self.after = []  # true ears for each distance the head moves after the phone is put away
        for after_cm in AFTER_CM:
            head = moved(stays, after_cm / 100.0, np.random.default_rng([*seed, 7]))
            ears = room._hear(head.ears(), head)
            ears[:, 1:3] *= change
            self.after.append(ears)
        self.stays = self.after[0]
        self.seed = seed
        self.seconds = 0.0
        self.loudest = 0.0  # at the ear being tuned, against no anti-tone
        self.follow(8)

    def follow(self, corrections: int) -> None:
        room, follower, interval = self.room, self.follower, self.room.trial.interval_sec
        for _ in range(corrections):
            self.time += interval
            heard_at = self.time - interval * 0.4
            heard = room.reading(room.mac, heard_at, follower.commands(heard_at), noisier=2.0)
            late = heard_at + 0.1
            follower.update(heard_at, heard, (late, room.reading(room.mac, late, follower.commands(late), noisier=3.0)))

    def measure(self, side: int, aims: np.ndarray) -> np.ndarray:
        """The level at the phone near `side` with these aims, per unit of noise at the Mac."""
        self.follower.aim = aims[0]
        self.follow(CORRECTIONS)
        place = self.held[side].place(self.tuning.wobble_m, self.room.rng)
        true, heard = self.stays[side], 0j
        for _ in range(AVERAGED):
            self.follow(1)
            at = self.time + 0.05
            commands = self.follower.commands(at)
            heard += self.room.reading(place, at, commands) / self.room.noise_turn(at)
            left = self.room.noise(true, at) + true[1:3] @ commands
            self.loudest = max(self.loudest, abs(left / self.room.noise(true, at)))
        self.seconds += (CORRECTIONS + AVERAGED) * self.room.trial.interval_sec
        return np.array([abs(heard) / AVERAGED / abs(self.follower.previous[1])])

    def tune(self, sides: tuple[int, ...], spare: bool) -> None:
        aims = self.follower.aim[None, :]
        caps = np.array([self.limit / (1.0 + RIPPLE) / abs(self.follower.previous[1])])
        calibrated = aims
        for side in sides:
            aims = tune_ear(aims, self.noise[None, :], self.paths[None, :, :], side,
                            lambda tried, side=side: self.measure(side, tried), caps,
                                              self.tuning.rounds, spare, calibrated)
        self.follower.aim = aims[0]

    def aim_perfectly(self) -> None:
        """The aim that is exactly right where the phone was held at both ears, with no reading error."""
        places = np.array([held.here for held in self.held])
        at_mac = self.room.mac[0]
        limit = self.limit / (1.0 + RIPPLE)
        self.follower.aim = best_commands(places[:, 1:3], places[:, 0], limit) / at_mac

    def reductions(self) -> np.ndarray:
        """Decibels gained at each ear once the phone is away: a row per head move, left and right."""
        self.follow(5)
        noise_energy, left_energy = np.zeros((len(AFTER_CM), 2)), np.zeros((len(AFTER_CM), 2))
        interval = self.room.trial.interval_sec
        for step in range(EVALUATE):
            self.follow(1)
            if step < EVALUATE // 2:
                continue
            for later in self.time + interval * np.array([0.25, 0.5, 0.75]):
                commands = self.follower.commands(later)
                for i, ears in enumerate(self.after):
                    noise = self.room.noise(ears, later)
                    noise_energy[i] += np.abs(noise) ** 2
                    left_energy[i] += np.abs(noise + ears[:, 1:3] @ commands) ** 2
        return -10.0 * np.log10(np.maximum(left_energy / noise_energy, 1e-6))


def _calibrate(room: _Room, trial: Trial, limit: float):
    """As `simulate_calibration.run`, also returning what the calibration believes about the ears."""
    probe = min(trial.probe, limit) * np.array(TURNS * trial.repeats, dtype=complex)
    quick = min(trial.probe, limit) * np.array(REFERENCE_TURNS, dtype=complex)
    times = REFERENCE_SEC * (np.arange(len(quick)) + 0.5)
    heard = [room.reading(room.mac, t, c, noisier=2.0) for t, c in zip(times, quick, strict=True)]
    reference = measure_reference(Readings(times, np.array(heard), quick))
    if trial.retune:
        room.tuned, reference.drift = reference.drift, 0.0
    ears = []
    clock_rate = 2.0 * math.pi * room.frequency_hz * trial.clock_ppm * 1e-6
    for side in (0, 1):
        times = (side + 1) * (len(probe) * WINDOW_SEC + MOVE_SEC) + WINDOW_SEC * (np.arange(len(probe)) + 0.5)
        mac = np.array([room.reading(room.mac, t + trial.lag_sec, c) for t, c in zip(times, probe, strict=True)])
        phone = np.array([room.reading(room.phone[side], t, c) * np.exp(1j * clock_rate * t)
                          for t, c in zip(times, probe, strict=True)])
        ears.append(measure_ear(Readings(times, phone, probe), mac, reference))
    start = times[-1] + MOVE_SEC
    noise_now = room.reading(room.mac, start, np.zeros(2, dtype=complex))
    follower = EarFollower(reference, aim(ears, noise_now, limit), limit)
    return follower, np.array([e.noise for e in ears]), np.array([e.paths for e in ears]), start


def run_room(job: tuple[Tuning, float, int, int]) -> dict:
    """One room and noise: the ears without fine-tuning, and after each plan."""
    tuning, frequency_hz, seed, number = job
    detune = 2.0 ** np.random.default_rng([seed, number, 1]).uniform(-1 / 6, 1 / 6)
    base = _Session(tuning, frequency_hz * detune, [seed, number])
    perfect = copy.deepcopy(base)
    perfect.aim_perfectly()
    result = {"none": (copy.deepcopy(base).reductions(), 0.0, 0.0), PERFECT: (perfect.reductions(), 0.0, 0.0)}
    for name, (sides, spare) in PLANS.items():
        session = copy.deepcopy(base)
        session.tune(sides, spare)
        seconds, loudest = session.seconds, session.loudest
        result[name] = (session.reductions(), seconds, 20.0 * math.log10(max(loudest, 1e-9)))
        if session.follower.lost:
            result[name] = (np.zeros((len(AFTER_CM), 2)), seconds, result[name][2])
        result["lost"] = result.get("lost", 0) + bool(session.follower.lost)
    return result


def summarize_rooms(rooms: list[dict]) -> dict:
    """Per plan and head move: medians over rooms, each ear on its own."""
    none = np.array([room["none"][0] for room in rooms])  # room, after, ear
    summary = {}
    for name in ("none", PERFECT, *PLANS):
        values = np.array([room[name][0] for room in rooms])
        gain = values - none
        summary[name] = {
            "db": np.median(values, axis=0),
            "gain_db": np.median(gain, axis=0),
            "worst_tenth_gain_db": np.quantile(gain, 0.1, axis=0),
            "louder_than_silence": np.mean(values.min(axis=2) < 0.0, axis=0),
            "worse_by_1db": np.mean(gain.min(axis=2) < -1.0, axis=0),
            "seconds": float(np.median([room[name][1] for room in rooms])),
            "louder_while_tuning": float(np.mean([room[name][2] > 0.0 for room in rooms])),
            "loudest_during_db": float(np.max([room[name][2] for room in rooms])),
        }
    summary["lost"] = sum(room["lost"] for room in rooms)
    return summary


def as_table(frequency_hz: float, summary: dict) -> str:
    lines = [f"{frequency_hz:g} Hz (left / right ear, dB)",
             f"{'plan':<27}{'after':>6}{'reduction':>13}{'gain':>13}{'worst tenth':>14}{'worse>1dB':>10}{'louder':>8}"]
    for name, row in summary.items():
        if name == "lost":
            lines.append(f"runs where the follower gave up and fell silent: {row}")
            continue
        for i, after_cm in enumerate(AFTER_CM):
            db, gain, worst = (f"{row[key][i][0]:.1f} / {row[key][i][1]:.1f}"
                               for key in ("db", "gain_db", "worst_tenth_gain_db"))
            lines.append(f"{name:<27}{after_cm:>4.0f}cm{db:>13}{gain:>13}{worst:>14}{row['worse_by_1db'][i]:>10.0%}"
                         f"{row['louder_than_silence'][i]:>8.0%}")
        if name in PLANS:
            lines.append(f"{'':<27}{row['seconds']:.0f} s of readings; the tuned ear was louder than with no anti-tone "
                         f"at some moment in {row['louder_while_tuning']:.0%} of rooms, at worst "
                         f"{row['loudest_during_db']:+.1f} dB")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frequencies", type=float, nargs="+", default=[100, 200, 300, 500, 800])
    parser.add_argument("--rooms", type=int, default=100)
    parser.add_argument("--off-ear-cm", type=float, default=2.0)
    parser.add_argument("--moved-cm", type=float, default=2.0, help="head movement between calibrating and tuning")
    parser.add_argument("--mic-noise", type=float, default=0.01)
    parser.add_argument("--wobble-cm", type=float, default=0.3, help="hand movement between readings")
    parser.add_argument("--speakers-db", type=float, default=0.0, help="anti-tones against the test tones")
    parser.add_argument("--speakers-deg", type=float, default=0.0)
    parser.add_argument("--rounds", type=int, default=1, help="corrections tried at each visit to an ear")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--workers", type=int, default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    trial = replace(Trial(), off_ear_m=args.off_ear_cm / 100.0, moved_m=args.moved_cm / 100.0,
                    mic_noise=args.mic_noise)
    tuning = Tuning(trial, args.wobble_cm / 100.0, args.speakers_db, args.speakers_deg, args.rounds)
    with ProcessPoolExecutor(args.workers) as pool:
        for frequency_hz in args.frequencies:
            jobs = [(tuning, frequency_hz, args.seed, number) for number in range(args.rooms)]
            print(as_table(frequency_hz, summarize_rooms(list(pool.map(run_room, jobs)))), flush=True)


if __name__ == "__main__":
    main()
