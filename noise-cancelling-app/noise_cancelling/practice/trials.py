"""The same run many times on a practice desk that is different each time. Start at `run_trial`.

What varies, and why that much (from the recordings and runs of 2026-12-24):

- ears: as that night's run heard them, or a quarter of the MacBook microphone's, each ear then
  3 dB and 15 degrees either way. The ear holds that night read the paths only roughly.
- the hum: 99.92 Hz give or take 0.08, its pitch wandering by up to 0.03 Hz more (the recording
  ranged over 0.04 Hz), its level 2 dB either way (the recording's spread).
- the noise at the ears: differs from second to second by 2 to 12%, mostly little, and the phone
  picks up 20 to 1,000 millionths of other sound. That night's holds left 17 to 78 unexplained.
- you: sit about 1.5 cm from where you sat, place the phone a little differently each time, and in
  8% of the holds it slips while held.
- the Mac: a stall in half the runs, at any time. Two of that night's three runs had one.
"""

from __future__ import annotations

import cmath
import json
import math
from pathlib import Path

import numpy as np

from noise_cancelling.practice import measured, run
from noise_cancelling.practice import world as desk
from noise_cancelling.practice.person import Event
from noise_cancelling.practice.scenarios import SCENARIOS, Scenario

MODES = {"plain": ("--max-tones", "1"), "quick": ("--max-tones", "1", "--quick", "left")}
HOLDS = ("LEFT ear, microphone", "RIGHT ear, microphone", "cm out from your")
SLIP_SHARE = 0.08
GOAL_DB = 6.0


def draw(seed: int) -> dict:
    """What this trial's desk and person are like."""
    rng = np.random.default_rng([seed, 7])

    def around(sd_db: float, sd_deg: float) -> complex:
        return cmath.rect(10 ** (rng.normal(0, sd_db) / 20), math.radians(rng.normal(0, sd_deg)))

    stalls = rng.poisson(0.5)
    return {"ears": str(rng.choice(["tonight", "quarter"])),
            "ear_gain": {side: around(3.0, 15.0) for side in ("left", "right")},
            "beside": [around(1.0, 8.0) for _ in range(3)],
            "hz": measured.HUM_HZ + float(rng.uniform(-0.08, 0.08)),
            "wander_hz": float(rng.uniform(0.0, 0.03)), "wander_sec": float(rng.uniform(30.0, 120.0)),
            "level": float(10 ** (rng.normal(0, 2.0) / 20)),
            "unsteady": float(0.02 + 0.1 * rng.random() ** 3),
            "hiss": float(math.exp(rng.uniform(math.log(2e-5), math.log(1e-3)))),
            "stalls": [float(t) for t in rng.uniform(10.0, 200.0, stalls)],
            "slips": [hold for hold in HOLDS if rng.random() < SLIP_SHARE]}


def _world(drawn: dict, seed: int, references: Path):
    noise = desk.Noise(drawn["hz"], measured.HUM_AT_MAC * drawn["level"], np.random.default_rng(seed),
                       references / run.HUM_RECORDING)
    period = drawn["wander_sec"]
    noise.phase = noise.phase + drawn["wander_hz"] * period * (1 - np.cos(2 * math.pi * noise.times / period))
    rng = np.random.default_rng([seed, 11])

    class Varied(desk.World):
        placed = {"at": "desk", "factor": 1.0 + 0j}  # how the phone sits in this hold
        slipped = 1.0 + 0j

        def paths(self, place: str) -> np.ndarray:
            found = super().paths(place)
            return found if place == "mac" or place != self.phone_at else found * self.placed["factor"] * self.slipped

        def _block(self) -> None:
            if self.phone_at != self.placed["at"]:
                move = 0.0 if self.phone_at == "desk" else 0.07
                self.placed = {"at": self.phone_at, "factor": 1.0 + move * complex(*rng.standard_normal(2)) / 1.4}
            if drawn["stalls"] and self.now >= drawn["stalls"][0]:
                drawn["stalls"] = drawn["stalls"][1:]
                self.stall_due = True
            start = self.samples
            super()._block()
            at = np.arange(start, start + desk.BLOCK) % desk.RING
            self.phone[at] += drawn["hiss"] * rng.standard_normal(desk.BLOCK)

    world = Varied([noise], seed=seed, ears=drawn["ears"])
    for side in world.gain:
        world.gain[side] *= drawn["ear_gain"][side]
    world.unsteady = drawn["unsteady"]
    return world


def _events(drawn: dict, seed: int) -> list[Event]:
    """The person sits back a little differently each time, and now and then the phone slips."""
    rng = np.random.default_rng([seed, 13])

    def sits(world, phone):
        world.head = rng.normal(0.0, 0.009, 3)

    def slips(world, phone):
        world.slipped = 0.6 + 0.4j

    def held_again(world, phone):
        world.slipped = 1.0 + 0j

    events = [Event(words, sits, 6.5, nth) for words in ("sit as before", "Sit as before") for nth in (1, 2, 3)]
    for hold in drawn["slips"]:
        events += [Event(hold, slips, 18.0, words="the phone slips"), Event(hold, held_again, 0.0, 2)]
    return events


def run_trial(mode: str, seed: int, out: Path, references: Path) -> dict:
    """In a process of its own, as `run_scenario` is. A trial already in `out` is read back, not run."""
    folder = out / f"{mode}-{seed}"
    if (folder / "trial.json").exists():
        return json.loads((folder / "trial.json").read_text())
    drawn = draw(seed)
    told = {**drawn, "ear_gain": {s: abs(g) for s, g in drawn["ear_gain"].items()}, "beside": None,
            "stalls": list(drawn["stalls"])}
    desk.BESIDE_PATHS = tuple(p * f for p, f in zip(desk.BESIDE_PATHS, drawn["beside"], strict=False))
    desk.BESIDE_NOISE *= drawn["beside"][2]
    SCENARIOS["trial"] = Scenario(mode, events=lambda: _events(drawn, seed), options=MODES[mode], retries=3)
    run.make_world = lambda scenario, seed, references: _world(drawn, seed, references)
    result = run.run_scenario("trial", folder, seed=seed, references=references)
    true = result["true_db"]
    result.update(mode=mode, seed=seed, drawn=told,
                  success=result["ended"] == "ran to the end" and len(true) == 2 and min(true.values()) >= GOAL_DB)
    (folder / "trial.json").write_text(json.dumps(result, indent=1))
    return result
