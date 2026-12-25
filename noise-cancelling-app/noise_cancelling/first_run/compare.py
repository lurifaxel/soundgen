"""Put what a session measured next to what the simulator assumed and predicted.

A line that does not agree points at the part of the simulator to fix first.
"""

from __future__ import annotations

import math

import numpy as np

from noise_cancelling.simulate_calibration import Trial
from noise_cancelling.simulate_calibration import compare as simulate

ROOMS = 40


def compare_with_simulator(report: dict, rooms: int = ROOMS) -> list[dict[str, object]]:
    """One line per assumption: what was assumed, what was seen, and whether that is close enough."""
    trial = Trial()
    moved = report.get("head_moved_check_m")
    scatter = float(np.median([ear["phone_scatter"] for ear in report["ears"]]))
    drift_hz = max(abs(s["drift"]) for s in report["speakers"]) / (2.0 * math.pi)
    limit_share = report["command_share_of_limit"]
    lines = [
        _line("noise between two MacBook readings (share)", trial.mic_noise, report["mac_scatter"],
              report["mac_scatter"] <= 2.0 * trial.mic_noise),
        _line("noise between two phone readings (share)", trial.mic_noise, scatter, scatter <= 2.0 * trial.mic_noise),
        _line("noise frequency against the Mac's clock (Hz)", trial.offset_hz, drift_hz, drift_hz < 0.25),
        _line("test tone at the phone, against the noise", trial.probe, _probe_share(report), None),
        _line("largest command, share of the speaker limit", "below 1", limit_share, limit_share < 0.99),
        _line("head movement from start to check (m)", trial.moved_m, moved,
              None if moved is None else moved <= 2.0 * trial.moved_m),
    ]
    if "noise_change" in report:  # missing if a stall or a volume change spoiled the last measurement
        change = report["noise_change"]
        lines.insert(3, _line("noise level change over the session (share)", 0.0, change, abs(change) < 0.1))
    return lines + _reductions(report, trial if moved is None else Trial(moved_m=moved), rooms)


def _probe_share(report: dict) -> float:
    """Median level of one speaker's test tone at an ear, as a share of the noise there."""
    probe, noise = report["probe_amplitude"], np.array(report["mac_noise"])
    shares = [float(np.abs(path) * probe / max(abs(ear["noise"]) * noise[i], 1e-12))
              for ears in report["ear_responses"].values() for i, ear in enumerate(ears) for path in ear["paths"]]
    return float(np.median(shares))


def _reductions(report: dict, trial: Trial, rooms: int) -> list[dict[str, object]]:
    predicted = simulate(trial, list(report["frequencies_hz"]), rooms)
    lines = []
    for ear in report["ears"]:
        weights = np.asarray(ear["off_levels"]) ** 2
        for name, key in (("median", "median_db"), ("worst tenth", "worst_tenth_db")):
            left = np.array([10.0 ** (-p[key] / 10.0) for p in predicted])
            total = -10.0 * math.log10(float(weights @ left / weights.sum()))
            agrees = ear["reduction_db"] >= total if name == "worst tenth" else None
            lines.append(_line(f"{ear['side']} ear reduction, simulated {name} (dB)", total, ear["reduction_db"],
                               agrees))
    return lines


def _line(name: str, assumed: object, seen: object, agrees: bool | None) -> dict[str, object]:
    return {"what": name, "simulator": _short(assumed), "seen": _short(seen), "agrees": agrees}


def _short(value: object) -> object:
    return round(float(value), 3) if isinstance(value, (int, float)) else value


def as_table(lines: list[dict[str, object]]) -> str:
    verdict = {True: "yes", False: "NO", None: ""}
    out = [f"{'':<52}{'simulator':>10}{'seen':>10}{'agrees':>8}"]
    out += [f"{r['what']:<52}{r['simulator']!s:>10}{r['seen']!s:>10}{verdict[r['agrees']]:>8}" for r in lines]
    return "\n".join(out)
