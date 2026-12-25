"""How loud can the MacBook's speakers play each low tone before they distort? Start at `main`.

Each speaker plays 50 to 200 Hz at rising levels, up to the cap the anti-tones have, while the MacBook's own
microphone listens. A level is clean while the harmonics stay small beside the tone and the tone grows as
much as what was asked for. No phone. Nothing is recorded to disk, only the levels.

    python -m noise_cancelling.speaker_floor            # about 3 minutes, plays tones

The Mac is set to its own speakers at volume 40, the same limit as a run. Ctrl-C stops the sound.
"""

from __future__ import annotations

import argparse
import json
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np
import sounddevice as sd

from noise_cancelling.listen.readings import demodulate
from noise_cancelling.play.devices import resolve_input_device, resolve_output_device
from noise_cancelling.testbed.mac_audio import ensure_macos_output_volume, route_macos_output

APP = Path(__file__).resolve().parents[1]
RATE = 48_000
VOLUME = 40
TONES_HZ = (50, 60, 70, 80, 90, 100, 120, 140, 160, 180, 200)
LEVELS = (0.0075, 0.015, 0.03, 0.06)  # the last is the most an anti-tone may play
TONE_SEC, FADE_SEC, LAG_SEC = 1.5, 0.05, 0.4  # the first LAG_SEC covers the way out and back, and the fade in
HARMONICS = (2, 3, 4, 5)
MOST_HARMONICS = 0.05  # of the tone, together
MOST_SQUEEZE = 0.1  # how much less the tone may grow than the level asked for
HEARD = 3.0  # times the room's own sound at that pitch, for the tone to be measured at all


def main(argv: list[str] | None = None, playrec: Callable[[np.ndarray], np.ndarray] | None = None) -> Path:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=APP / "runs" / "speaker_floor")
    args = parser.parse_args(argv)
    playrec = playrec or _mac()
    rows = []
    for side, name in enumerate(("left", "right")):
        for hz in TONES_HZ:
            rows.append(_one_tone(playrec, side, hz) | {"speaker": name})
            print(line(rows[-1]), flush=True)
    args.out.mkdir(parents=True, exist_ok=True)
    saved = args.out / f"{time.strftime('%Y%m%d-%H%M%S')}.json"
    saved.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print("saved in", saved)
    return saved


def _mac() -> Callable[[np.ndarray], np.ndarray]:
    """Play two channels on the MacBook's speakers while its microphone records, at the usual volume."""
    if not route_macos_output()["ok"] or not ensure_macos_output_volume(VOLUME).get("ok"):
        raise SystemExit(f"could not set the Mac to its own speakers at volume {VOLUME}, so nothing was played")
    devices = (resolve_input_device("MacBook Pro Microphone"),
               resolve_output_device("MacBook Pro Speakers", role="test")[0])

    def playrec(out: np.ndarray) -> np.ndarray:
        heard = sd.playrec(out, samplerate=RATE, channels=1, device=devices, dtype="float32")
        sd.wait()
        return heard[:, 0].astype(float)

    return playrec


def tone(side: int, hz: float, level: float) -> np.ndarray:
    """One speaker's tone, faded in and out, as two channels."""
    n = np.arange(int(TONE_SEC * RATE))
    ramp = np.minimum(1.0, np.minimum(n, n[::-1]) / (FADE_SEC * RATE))
    out = np.zeros((n.size, 2), dtype=np.float32)
    out[:, side] = level * ramp * np.sin(2 * np.pi * hz * n / RATE)
    return out


def _sizes(heard: np.ndarray, hz: float) -> np.ndarray:
    """The size of the tone and of each harmonic, over the steady part."""
    part = heard[int(LAG_SEC * RATE): int((TONE_SEC - FADE_SEC) * RATE)]
    return np.array([abs(demodulate(part, RATE, hz * k, 0)) for k in (1, *HARMONICS)])


def _one_tone(playrec, side: int, hz: float) -> dict:
    """Up the levels until one distorts. The room alone is heard first."""
    room = _sizes(playrec(tone(side, hz, 0.0)), hz)
    steps, clean = [], None
    for level in LEVELS:
        heard = _sizes(playrec(tone(side, hz, level)), hz)
        step = judge(level, heard, room, steps)
        steps.append(step)
        if step["verdict"] == "distorted":
            break
        if step["verdict"] == "clean":
            clean = level
    return {"hz": hz, "clean_up_to": clean, "steps": steps}


def judge(level: float, heard: np.ndarray, room: np.ndarray, earlier: list[dict]) -> dict:
    """Whether one level came out as asked. A harmonic counts only by what it adds to the room's own sound."""
    size = float(heard[0])
    step = {"level": level, "heard": size, "over_room": size / max(float(room[0]), 1e-12)}
    if step["over_room"] < HEARD:
        return step | {"verdict": "not heard"}
    added = np.sqrt(np.maximum(heard[1:] ** 2 - 4.0 * room[1:] ** 2, 0.0))
    step["harmonics"] = float(np.linalg.norm(added) / size)
    measured = [s for s in earlier if s["verdict"] == "clean"]
    step["squeeze"] = 1.0 - (size / level) / (measured[-1]["heard"] / measured[-1]["level"]) if measured else 0.0
    bad = step["harmonics"] > MOST_HARMONICS or step["squeeze"] > MOST_SQUEEZE
    return step | {"verdict": "distorted" if bad else "clean"}


def line(row: dict) -> str:
    clean = row["clean_up_to"]
    worst = row["steps"][-1]
    said = "not heard or distorted at every level" if clean is None else f"clean up to {clean:g}"
    if worst["verdict"] == "distorted":
        said += f", distorts at {worst['level']:g} (harmonics {worst['harmonics']:.0%})"
    return f"{row['speaker']:>5} {row['hz']:>3} Hz: {said}; {worst['over_room']:.0f} times the room at the top"


if __name__ == "__main__":
    main()
