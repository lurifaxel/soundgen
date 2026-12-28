"""Estimate phase drift across the saved speaker-test gap without playback.

Run with `python -m scripts.observe_glide_gap` from the app directory.
The source start relative to the controller is unknown, so report several offsets.
"""

import json
from pathlib import Path

import numpy as np
from scipy.io import wavfile

ROOT = Path("runs/always-on")
REPORTS = (
    "20261228-133437-739924/report.json",
    "20261228-133547-859885/report.json",
)


def main() -> None:
    rate, sound = wavfile.read("sounds/glide-120-to-120.2Hz.wav", mmap=True)
    stride = max(1, rate // 2000)

    def phasor(center: float, hz: float) -> complex:
        indices = np.arange(int((center - 0.25) * rate), int((center + 0.25) * rate), stride)
        samples = sound[indices].astype(float)
        if samples.ndim > 1:
            samples = samples.mean(axis=1)
        return complex(np.sum(samples * np.hanning(samples.size) * np.exp(-2j * np.pi * hz * indices / rate)))

    for name in REPORTS:
        history = json.loads((ROOT / name).read_text())["history"]
        tested = next(e for e in history if e["kind"] == "tested" and 90 < e["hz"] < 96)
        seconds = [e for e in history if e["kind"] == "second" and e["t"] < tested["t"]]
        before = seconds[-1]
        tone = next(t for t in before["tones"] if 115 < t["hz"] < 125)
        gap = tested["t"] - before["t"]
        print(f"{name}: last update {before['t']:.3f}s, test ends {tested['t']:.3f}s, gap {gap:.3f}s")
        print(f"  held pitch {tone['hz']:.3f} Hz")
        if "133437" in name:
            print("  steady control: zero phase drift for an exact 120 Hz estimate")
            continue
        for offset in (6, 9, 12):
            first = before["t"] + offset - 0.25
            last = tested["t"] + offset - 0.25
            old = phasor(first, tone["hz"])
            new = phasor(last, tone["hz"])
            turn = np.angle(new / old)
            blend = abs((1 + np.exp(1j * turn)) / 2)
            polar = (1 + abs(new / old)) / 2
            print(f"  source offset {offset}s: turn {np.degrees(turn):.1f} deg, equal blend {blend:.3f} of level, "
                  f"separate amplitude blend {polar:.3f}")


if __name__ == "__main__":
    main()
