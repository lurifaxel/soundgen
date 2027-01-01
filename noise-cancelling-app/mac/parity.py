"""Does the Swift app do what the Python one does? Both run the same made-up scenarios. See `main`.

    python mac/parity.py -- swift run -c release --package-path mac quiet-replay
    python mac/parity.py -- docker run --rm -v "$PWD/mac:/src" -w /src swift:6.0-noble .build/release/quiet-replay
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "scripts")]

from noise_cancelling import ear_session  # noqa: E402
from noise_cancelling.always_on.decide import Context  # noqa: E402
from noise_cancelling.always_on.live import SLOTS, Live  # noqa: E402
from noise_cancelling.always_on.made_up_mac import WAYS, MadeUpRig  # noqa: E402
from noise_cancelling.always_on.saved import Store  # noqa: E402
from noise_cancelling.always_on.tune import Tuning  # noqa: E402
from noise_cancelling.play.mac_audio import SAMPLE_RATE  # noqa: E402

MODEL = "MacBookPro18,3"
CLOSE = 1e-4  # the two may differ by this share: their sums are not added up in the same order


class Noise:
    """The Gaussian noise of `MadeUp.swift`."""

    def __init__(self, seed: int = 1) -> None:
        self.state = seed

    def uniform(self) -> float:
        self.state = (self.state * 6364136223846793005 + 1442695040888963407) % 2**64
        return ((self.state >> 11) + 0.5) / 2**53

    def standard_normal(self, count: int) -> np.ndarray:
        pairs = [(self.uniform(), self.uniform()) for _ in range(count)]
        return np.array([math.sqrt(-2 * math.log(a)) * math.cos(2 * math.pi * b) for a, b in pairs])


def tones(listed: list[dict]):
    def sound(samples: np.ndarray) -> np.ndarray:
        return sum((t["level"] * np.cos(2 * np.pi * t["hz"] * samples / SAMPLE_RATE) for t in listed),
                   np.zeros(samples.size))
    return sound


def change(rig: MadeUpRig, live: Live, part: dict) -> None:
    """What happens to the room and the Mac as `part` begins."""
    if "hums" in part:
        rig.hums = {t["hz"]: t["level"] for t in part["hums"]}
    if "others" in part:
        rig.other = tones(part["others"])
    if "moved" in part:
        rig.moved = (part["moved"][0], int(part["moved"][1]))
    if "trouble" in part:
        rig.trouble = part["trouble"]
    if "ask" in part:
        live.app.asked.append(part["ask"])
    if "stall" in part:
        rig.stall(part["stall"])


def start(scenario: dict, said: list[str], saved: Path) -> tuple[MadeUpRig, Live, Tuning]:
    hums = {t["hz"]: t["level"] for t in scenario["hums"]}
    rig = MadeUpRig(hums, slots=SLOTS, dead_hz=scenario.get("deadHz"))
    rig.rng = Noise()
    live = Live(rig, ear_session.parse_args([]), MODEL, say=said.append)
    live.delay_sec = WAYS[0][1] / SAMPLE_RATE
    if "kept" in scenario and not saved.exists():
        saved.write_text(scenario["kept"])
    store = Store(saved, "desk", MODEL)
    live.known = store.speakers_at
    return rig, live, Tuning(live.app, store)


def run(scenario: dict) -> dict:
    said: list[str] = []
    history: list[dict] = []
    with tempfile.TemporaryDirectory() as folder:
        saved = Path(folder) / "settings.json"
        rig, live, tuning = start(scenario, said, saved)
        for part in scenario["parts"]:
            if part.get("restart"):
                history += live.history
                rig, live, tuning = start(scenario, said, saved)
            change(rig, live, part)
            go(live, tuning, part)
    history += live.history
    return {"name": scenario["name"], "said": said, "history": plain(history), "stopped": live.stopped}


def go(live: Live, tuning: Tuning, part: dict) -> None:
    presses = part.get("presses", [])
    for second in range(part["seconds"]):
        if second < len(presses):
            tuning.line(presses[second])
        first = second == 0
        live.step(Context(worse=first and part.get("worse", False), quieter=first and part.get("quieter", False),
                          off=part.get("off", False), away_m=part.get("away", 0.0)))
        if live.stopped:
            break


def plain(value):
    if isinstance(value, dict):
        return {key: plain(one) for key, one in value.items()}
    if isinstance(value, (list, tuple, np.ndarray)):
        return [plain(one) for one in value]
    if isinstance(value, (complex, np.complexfloating)):
        return [float(value.real), float(value.imag)]
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, np.generic):
        return value.item()
    return value


def size_of(value) -> float:
    return math.hypot(*value) if isinstance(value, list) else abs(value)


def differences(a, b, where: str, scale: float = 0.0):
    """Every place where Python's `a` and Swift's `b` differ."""
    if isinstance(a, dict) and isinstance(b, dict):
        yield from in_maps(a, b, where)
    elif isinstance(a, list) and isinstance(b, list):
        yield from in_lists(a, b, where)
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if abs(a - b) > CLOSE * max(abs(a), abs(b), scale) + 1e-9:
            yield f"{where}: {a!r} against {b!r}"
    elif a != b:
        yield f"{where}: {a!r} against {b!r}"


def in_maps(a: dict, b: dict, where: str):
    if a.keys() != b.keys():
        yield f"{where}: keys {sorted(a.keys() ^ b.keys())}"
    for key in a.keys() & b.keys():
        yield from differences(a[key], b[key], f"{where}.{key}")


def in_lists(a: list, b: list, where: str):
    if len(a) != len(b):
        yield f"{where}: {len(a)} against {len(b)} entries"
    # a complex number is near another by its size, not part by part
    scale = size_of(a) if len(a) == 2 and all(isinstance(x, float) for x in a) else 0.0
    for i, (one, other) in enumerate(zip(a, b, strict=False)):
        yield from differences(one, other, f"{where}[{i}]", scale)


def not_copied() -> int:
    """Whether the Swift copy of the per-model guess differs from Python's."""
    python = json.loads((HERE.parent / "noise_cancelling" / "solve" / "mac_profiles.json").read_text())
    swift = (HERE / "Sources" / "QuietCore" / "Profiles.swift").read_text().split('"""')[1]
    if json.loads(swift) != python:
        print("Profiles.swift differs from solve/mac_profiles.json")
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("swift", nargs="+", help="the command that runs quiet-replay")
    parser.add_argument("--scenarios", default=str(HERE / "parity_scenarios.json"))
    args = parser.parse_args()
    scenarios = json.loads(Path(args.scenarios).read_text())
    command = [*args.swift, "parity_scenarios.json"]
    done = subprocess.run(command, cwd=HERE, capture_output=True, check=True, text=True)
    failed = not_copied()
    for scenario, swift in zip(scenarios, json.loads(done.stdout), strict=True):
        python = run(scenario)
        for entry in python["history"]:
            entry.pop("slip", None)  # what a stall looked like to the sound system: the Swift core does not say
        found = []
        for key in ("said", "stopped", "history"):
            found += list(differences(python[key], swift[key], key))
        kinds = [entry["kind"] for entry in python["history"] if entry["kind"] != "second"]
        print(f"{scenario['name']}: {len(python['history'])} entries, "
              f"{ {kind: kinds.count(kind) for kind in sorted(set(kinds))} }: "
              + (f"{len(found)} differences" if found else "same"))
        for line in found[:8]:
            print("   ", line)
        failed += bool(found)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
