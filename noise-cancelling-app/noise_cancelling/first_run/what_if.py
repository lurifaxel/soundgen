"""Try other settings on a recorded session's room, without the hardware.

    python -m noise_cancelling.first_run.what_if runs/sessions/<folder> --max-anti-amplitude 0.3

What the session measured (how the noise and both speakers reach the MacBook microphone and each
ear) is turned back into a room, and the same following code runs in it. The result with the
session's own settings, next to what was measured at the ears, says how far to trust the others: a
large gap means something the measurements do not hold, such as the head moving once the phone was
away. Compare the two predictions with each other rather than with the measurement.

The aim is worked out from the measurements with `--reading-error` added, in several draws, because
a session never knows the room exactly.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

from noise_cancelling.ear_session import follow, parse_args, start_following
from noise_cancelling.first_run.session_log import decode, read_events
from noise_cancelling.solve.ear_aim import EarResponse, Reference

SIDES = ("left", "right")
FOLLOW_SEC = 10.0
DRAWS = 10
READING_ERROR = 0.02  # of each level and phase measured at an ear, as a share of its size


class MeasuredRoom:
    """Has what following needs of an `ear_rig.Rig`."""

    def __init__(self, report: dict, *, seed: int = 1) -> None:
        self.references = [Reference(np.asarray(s["paths"]), 0.0) for s in report["speakers"]]
        self.ears = {side: [EarResponse(e["noise"], np.asarray(e["paths"])) for e in report["ear_responses"][side]]
                     for side in SIDES}
        self.noise = np.asarray(report["mac_noise"], dtype=float)
        self.drifts_of_noise = np.array([f["drift"] for f in report["followers"]])  # as last followed
        self.reading_error = report["mac_scatter"]
        self.rng = np.random.default_rng(seed)
        self.now = 0.0
        self.commands = np.zeros((self.noise.size, 2), dtype=complex)
        self.drifts = np.zeros(self.noise.size)

    def sleep(self, seconds: float) -> None:
        self.now += seconds

    def play(self, commands: np.ndarray, drifts: np.ndarray | None = None) -> None:
        self.commands = np.array(commands, dtype=complex)
        self.drifts = np.zeros(self.noise.size) if drifts is None else np.array(drifts)

    def mac_tones(self, seconds: float) -> tuple[np.ndarray, float]:
        played = self._playing()
        heard = np.array([self.noise[i] * self._turned(i) + r.paths @ played[i]
                          for i, r in enumerate(self.references)])
        wrong = self.rng.standard_normal(self.noise.size) + 1j * self.rng.standard_normal(self.noise.size)
        return heard + self.reading_error * self.noise * wrong / math.sqrt(2.0), self.now

    def reduction_db(self, side: str) -> float:
        """How much quieter all the tones are together at one ear, with what is playing now."""
        played = self._playing()
        off = [e.noise * self.noise[i] * self._turned(i) for i, e in enumerate(self.ears[side])]
        on = [quiet + e.paths @ played[i] for i, (quiet, e) in enumerate(zip(off, self.ears[side], strict=True))]
        return 20.0 * math.log10(np.linalg.norm(off) / max(float(np.linalg.norm(on)), 1e-12))

    def _playing(self) -> np.ndarray:
        return self.commands * np.exp(1j * self.drifts * self.now)[:, None]

    def _turned(self, tone: int) -> complex:
        return complex(np.exp(1j * self.drifts_of_noise[tone] * self.now))


def predict(report: dict, settings: argparse.Namespace, *, reading_error: float = READING_ERROR,
            step_size: float | None = None, drift_gain: float | None = None) -> dict[str, float]:
    """Each ear's reduction in the measured room, in dB: the median over several draws of the errors."""
    draws = [_run(report, settings, seed, reading_error, step_size, drift_gain) for seed in range(DRAWS)]
    return {side: float(np.median([draw[side] for draw in draws])) for side in SIDES}


def _run(report: dict, settings: argparse.Namespace, seed: int, reading_error: float, step_size: float | None,
         drift_gain: float | None) -> dict[str, float]:
    room = MeasuredRoom(report, seed=seed)
    ears = [[_misread(e, reading_error, room.rng) for e in tone]
            for tone in zip(*(room.ears[side] for side in SIDES), strict=True)]
    followers = start_following(settings, room, room.references, ears)
    for follower in followers:
        follower.step_size = follower.step_size if step_size is None else step_size
        follower.drift_gain = follower.drift_gain if drift_gain is None else drift_gain
    seen: dict[str, list[float]] = {side: [] for side in SIDES}

    def note(followers: list) -> None:
        for side in SIDES:
            seen[side].append(room.reduction_db(side))

    follow(room, followers, FOLLOW_SEC, note)
    return {side: float(np.median(values[len(values) // 2 :])) for side, values in seen.items()}


def _misread(ear: EarResponse, share: float, rng: np.random.Generator) -> EarResponse:
    def slip(values: np.ndarray) -> np.ndarray:
        wrong = rng.standard_normal(values.shape) + 1j * rng.standard_normal(values.shape)
        return values * (1.0 + share * wrong / math.sqrt(2.0))

    return EarResponse(complex(slip(np.asarray(ear.noise))), slip(ear.paths))


def what_if(folder: Path, changes: list[str], **tried) -> list[dict[str, object]]:
    """One line per ear: measured, predicted as the session was set, and predicted with `changes`."""
    report = decode(json.loads((folder / "report.json").read_text()))
    if "followers" not in report:
        raise SystemExit("the session stopped before it got as far as cancelling")
    settings = next(e for e in read_events(folder) if e["kind"] == "settings")["ear_args"]
    then = predict(report, parse_args(settings), reading_error=tried.get("reading_error", READING_ERROR))
    changed = predict(report, parse_args([*settings, *changes]), **tried)
    measured = {ear["side"]: ear["reduction_db"] for ear in report["ears"]}
    return [{"ear": side, "measured_db": measured[side], "predicted_db": then[side], "changed_db": changed[side]}
            for side in SIDES]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--step-size", type=float, help="how far each correction goes, 0 to 1")
    parser.add_argument("--drift-gain", type=float, help="how fast the followed pitch is corrected")
    parser.add_argument("--reading-error", type=float, default=READING_ERROR)
    args, changes = parser.parse_known_args(argv)  # the rest: settings of run_ears.py
    print("ear     measured  as set  changed  (dB quieter)")
    tried = {"step_size": args.step_size, "drift_gain": args.drift_gain, "reading_error": args.reading_error}
    for line in what_if(args.folder, changes, **tried):
        print(f"{line['ear']:<6}{line['measured_db']:>10.1f}{line['predicted_db']:>8.1f}{line['changed_db']:>9.1f}")


if __name__ == "__main__":
    main()
