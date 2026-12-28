"""Compare saved phone windows with nearby controller updates. Start at `main`.

    ./.venv/bin/python -m noise_cancelling.analyze_glide_windows

Window alignment uses controller elapsed time and reported capture duration.
The phone and controller clocks are not sample-synchronized.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.optimize import minimize_scalar

ROOT = Path("runs/two-mac-glide/20261228-133415")
REPORTS = {
    "steady": Path("runs/always-on/20261228-133437-739924/report.json"),
    "glide": Path("runs/always-on/20261228-133547-859885/report.json"),
}


def peak(path: Path, center: float) -> float:
    """Estimate the strongest nearby sinusoid using a Hann-weighted projection."""
    rate, sound = wavfile.read(path)
    sound = sound.astype(float)
    if sound.ndim > 1:
        sound = sound.mean(axis=1)
    times = np.arange(sound.size) / rate
    weighted = sound * np.hanning(sound.size)

    def loss(hz: float) -> float:
        return -abs(np.dot(weighted, np.exp(-2j * np.pi * hz * times)))

    fit = minimize_scalar(loss, bounds=(center - 0.3, center + 0.3), method="bounded")
    return float(fit.x)


def show_window(folder: Path, summary: dict, seconds: list[dict], label: str) -> None:
    """Print one phone window and the nearest controller updates."""
    window = summary["windows"][label]
    measured = peak(folder / window["file"], window["peak_hz"])
    if "completed_since_controller_sec" not in window:
        print(f"  {label}: phone peak {measured:.3f} Hz")
        return
    end = window["completed_since_controller_sec"]
    start = end - window["capture_sec"]
    # Include the last update before capture, then updates within it.
    prior = max((e for e in seconds if e["t"] <= start), key=lambda e: e["t"], default=None)
    updates = ([prior] if prior else []) + [e for e in seconds if start < e["t"] <= end]
    tones = [(e["t"], t) for e in updates for t in e["tones"] if 115 < t["hz"] < 125]
    extra = [(e["t"], t["hz"]) for e in updates for t in e["tones"] if 90 < t["hz"] < 96]
    pitches = [t["hz"] for _, t in tones]
    if not pitches:
        print(f"  {label}: no 120 Hz command logged")
        return
    commands = [complex(*t["command"]["complex"]) for _, t in tones]
    amplitudes = [abs(c) for c in commands]
    levels = [t["level"] for _, t in tones]
    extra_levels = [t["level"] for e in updates for t in e["tones"] if 90 < t["hz"] < 96]
    print(f"  {label}: {start:.1f}-{end:.1f}s, phone {measured:.3f} Hz, "
          f"controller {min(pitches):.3f}-{max(pitches):.3f} Hz, "
          f"|command| {min(amplitudes):.4f}-{max(amplitudes):.4f}, "
          f"level {min(levels):.5f}-{max(levels):.5f}, "
          f"extra 93 Hz updates {len(extra)}/{len(updates)}, "
          f"drop {summary['quieter_db'][label]:.2f} dB")
    if extra_levels:
        print(f"    93 Hz estimated level {min(extra_levels):.5f}-{max(extra_levels):.5f}")
    if len(levels) > 2 and np.std(levels) and np.std(amplitudes):
        print(f"    level/command correlation {np.corrcoef(levels, amplitudes)[0, 1]:.3f} "
              f"across {len(levels)} updates")


def main() -> None:
    for name, report in REPORTS.items():
        folder = ROOT / name
        summary = json.loads((folder / "summary.json").read_text())
        history = json.loads(report.read_text())["history"]
        seconds = [e for e in history if e["kind"] == "second"]
        print(name)
        for label in ("off_before", "early", "middle", "late", "off_after"):
            show_window(folder, summary, seconds, label)
        print("  events:", [(round(e["t"], 1), e["kind"], round(e.get("hz", 0), 2))
                              for e in history if e["kind"] in ("tested", "probe refused", "path", "spoiled")])


if __name__ == "__main__":
    main()
