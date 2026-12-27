"""The listener of `simulate_by_ear`, and two guesses with no listener, on ears measured in real runs.

    python -m noise_cancelling.replay_by_ear RUN_FOLDER...

Give runs in which the phone was at a person's ear. From each run's saved measurement:

- by ear: the made-up listener answers `KnobSearch` against the measured noise and speaker paths, `TRIALS`
  listeners for each tone. The search is given what the app would know: the setting that cancels at the MacBook
  microphone. Runs that reused a saved speaker test are left out.
- Mac mic only: cancel at the MacBook microphone and hope the ears follow.
- from the other runs: what one ear needs, as against cancelling at the Mac microphone, taken from the same ear
  and pitch in every other run. That is free of the system's delay, which changes from start to start.

The others need the speaker test in the run's events, so runs that reused a saved one are left out.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from noise_cancelling.simulate_by_ear import MONO, left, search, summary
from noise_cancelling.solve.ear_aim import Readings, measure_reference

TRIALS = 50
BUDGETS = (5, 10, 20, 40)
SAME_PITCH_HZ = 3.0


def unpack(value) -> np.ndarray:
    pairs = np.array(value["complex"])
    return pairs[..., 0] + 1j * pairs[..., 1]


def measurements(folder: Path) -> list[tuple[float, np.ndarray, np.ndarray]]:
    """Each tone's pitch, the noise at the two ears and the speakers' paths there, from the first measurement."""
    history = json.loads((folder / "report.json").read_text()).get("history", [])
    for event in history:
        if event.get("kind") == "measured":
            return [(hz, np.array([unpack(ear["noise"]) for ear in ears]),
                     np.array([unpack(ear["paths"]) for ear in ears]))
                    for hz, ears in zip(event["frequencies_hz"], event["ears"][0], strict=False)]
    return []


def mac_paths(folder: Path, tones: int) -> list[np.ndarray] | None:
    """Each speaker's path to the MacBook microphone, from the speaker test that the run began with."""
    events = [json.loads(line) for line in (folder / "events.jsonl").read_text().splitlines()]
    command, windows = None, []
    for event in events:
        if event["kind"] == "retune":
            break
        if event["kind"] == "play":
            command = unpack(event["commands"])
        elif event["kind"] == "mac_tones" and command is not None:
            windows.append((event["time_sec"], unpack(event["phasors"]), command))
    if sum(bool(np.any(c)) for _, _, c in windows) < 4:
        return None
    times, heard, commands = (np.array(part) for part in zip(*windows, strict=True))
    return [measure_reference(Readings(times, heard[:, i], commands[:, i])).paths for i in range(tones)]


def by_ear(noise: np.ndarray, paths: np.ndarray, scale: float, args) -> list[np.ndarray]:
    """What is left at each ear: rows of listeners, for each budget of answers."""
    found = []
    for budget in BUDGETS:
        rows = []
        for trial in range(TRIALS):
            rng = np.random.default_rng((budget, trial))
            command, crept = search(noise, paths, scale, 30.0 * scale, budget, args, rng)
            rows.append(left(crept, paths, command))
        found.append(np.array(rows))
    return found


def guesses(found: dict) -> dict[str, list[np.ndarray]]:
    """What is left at each ear without a listener. `found`: run to (pitch, what each ear needs)."""
    rows = {"Mac mic only": [], "from the other runs": []}
    for run, tones in found.items():
        for hz, needs in tones:
            others = [n for other, theirs in found.items() if other != run
                      for pitch, n in theirs if abs(pitch - hz) <= SAME_PITCH_HZ]
            rows["Mac mic only"].append(np.abs(1.0 - 1.0 / needs))
            if others:
                rows["from the other runs"].append(np.abs(1.0 - np.median(np.real(others), axis=0)
                                                          / needs - 1j * np.median(np.imag(others), axis=0) / needs))
    return rows


def replay(args) -> tuple[dict, dict]:
    """By pitch and budget, what is left after the listener; by run, what each ear needs."""
    ears, needs = {}, {}
    for folder in args.runs:
        if not (tones := measurements(folder)) or not (macs := mac_paths(folder, len(tones))):
            continue
        for i, (hz, noise, paths) in enumerate(tones):
            scale = float(1.0 / abs(np.sum(macs[i])))  # the app's: what would cancel at the Mac microphone
            for budget, rows in zip(BUDGETS, by_ear(noise, paths, scale, args), strict=True):
                ears.setdefault((round(hz, -1), budget), []).extend(rows)
            needs.setdefault(folder.name, []).append((hz, noise * np.sum(macs[i]) / (paths @ MONO)[:, 0]))
    return ears, needs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", type=Path, nargs="+")
    parser.add_argument("--judge-db", type=float, default=1.0)
    parser.add_argument("--floor-db", type=float, default=30.0)
    parser.add_argument("--creep-deg", type=float, default=2.0)
    args = parser.parse_args()
    ears, needs = replay(args)
    print("dB at the worse ear, median (share with 6 dB at both ears)")
    for (hz, budget), rows in sorted(ears.items()):
        print(f"by ear, {hz:g} Hz, {budget} answers: {summary(np.array(rows))}   {len(rows) // TRIALS} pairs of ears")
    for name, rows in guesses(needs).items():
        if rows:
            print(f"{name}: {summary(np.array(rows))}   {len(rows)} tones of {len(needs)} runs")


if __name__ == "__main__":
    main()
