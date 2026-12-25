"""Run one scenario from start to finish and say how it went."""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import tempfile
from pathlib import Path

import numpy as np

from noise_cancelling.first_run.run import main
from noise_cancelling.paths import APP_ROOT
from noise_cancelling.practice import measured
from noise_cancelling.practice.hardware import install
from noise_cancelling.practice.person import Person
from noise_cancelling.practice.phone_app import PhoneApp
from noise_cancelling.practice.scenarios import SCENARIOS
from noise_cancelling.practice.world import Noise, World

REFERENCES = APP_ROOT / "runs" / "reference_sounds"
HUM_RECORDING = "2026-12-24_2202Z_room_with_a_hum_of_unknown_origin/mac.wav"
FAN_RECORDING = "2026-12-24_fan_axel_second_room/mac.wav"
# The fan's strongest tones, with their amplitudes at the MacBook microphone.
FAN_TONES = ((100.012, 4.4e-4), (124.713, 1.6e-4), (166.298, 1.4e-4))


def make_world(scenario, seed: int, references: Path) -> World:
    rng = np.random.default_rng(seed)
    if scenario.noise == "fan":
        noises = [Noise(hz, level, rng, references / FAN_RECORDING) for hz, level in FAN_TONES]
    else:
        noises = [Noise(measured.HUM_HZ, measured.HUM_AT_MAC, rng, references / HUM_RECORDING)]
    world = World(noises, seed=seed, ears=scenario.ears)
    for side in world.gain:
        world.gain[side] *= 10 ** (scenario.speakers_db / 20)
    world.gain["right"] *= 10 ** (scenario.right_ear_db / 20)
    return world


class _Screen(io.TextIOBase):
    """Collects what the run prints."""

    def __init__(self, person) -> None:
        self.person, self.line = person, ""

    def write(self, words: str) -> int:
        self.line += words
        while "\n" in self.line:
            done, self.line = self.line.split("\n", 1)
            self.person.show(done)
        return len(words)


def run_scenario(name: str, out: Path, *, seed: int = 1, references: Path = REFERENCES) -> dict:
    """In a process of its own: this replaces the clock and the hardware."""
    scenario = SCENARIOS[name]
    work = Path(tempfile.mkdtemp(prefix="practice-"))
    world = make_world(scenario, seed, references)
    phone = PhoneApp(world, work / "server")
    person = Person(world, phone, scenario.events(), retries=scenario.retries, quits=scenario.quits,
                    presses=list(scenario.presses))
    install(world, phone)
    crashed, folder = "", None
    camera = [] if scenario.camera else ["--no-camera"]
    argv = [*camera, "--sessions", str(work / "sessions"), "--server-root", str(work), *scenario.options]
    with contextlib.redirect_stdout(_Screen(person)):
        try:
            folder = main(argv, ask=person.ask, key=person.key)
        except (Exception, SystemExit) as problem:  # a crash is a finding
            crashed = f"{type(problem).__name__}: {problem}"
    folder = folder or next((work / "sessions").iterdir())
    report = json.loads((folder / "report.json").read_text())
    result = summarize(name, scenario, world, report, crashed)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{name}.screen.txt").write_text("\n".join(person.screen) + "\n")
    shutil.copy(folder / "report.json", out / f"{name}.report.json")
    shutil.copy(folder / "events.jsonl", out / f"{name}.events.jsonl")
    shutil.rmtree(work, ignore_errors=True)
    (out / f"{name}.json").write_text(json.dumps(result, indent=2))
    return result


def summarize(name: str, scenario, world: World, report: dict, crashed: str) -> dict:
    ears = {ear["side"]: round(ear["reduction_db"], 1) for ear in report.get("ears", [])}
    heard = report.get("listening")
    return {
        **({"listening": f"{heard['right']}/{heard['of']}", "switches": heard["switches"]} if heard else {}),
        "scenario": name,
        "about": scenario.about,
        "reached_cancelling": bool(ears),
        "app_db": ears,
        "true_db": {side: round(db, 1) for side, db in world.reductions().items()},
        "run_sec": round(world.now),
        "volume_at_end": world.volume,
        "ended": crashed or report.get("stopped", "ran to the end"),
    }


def as_table(results: list[dict]) -> str:
    def both(found: dict) -> str:
        return "/".join(f"{found[s]:.0f}" for s in ("left", "right") if s in found) or "-"

    lines = [f"{'scenario':28}{'cancel':>7}{'app dB L/R':>12}{'true dB L/R':>13}{'seconds':>9}  ended"]
    lines += [f"{r['scenario']:28}{'yes' if r['reached_cancelling'] else 'no':>7}{both(r['app_db']):>12}"
              f"{both(r['true_db']):>13}{r['run_sec']:>9}  {r['ended'][:90]}" for r in results]
    return "\n".join(lines)
