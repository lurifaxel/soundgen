#!/usr/bin/env python3
"""How short can this Mac's delay from speaker to microphone be made? Plays a few quiet sweeps. Start at `main`.

    python scripts/delay_probe.py                          # built-in speakers and microphone
    python scripts/delay_probe.py --mic "USB"              # a wired microphone, by part of its name

For each block size it plays the quiet test's sweep three times and finds it in the recording. About 30 s.
Note the Mac's volume: the sweeps are quiet, at 4% of full scale.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.quiet_test.sounds import SAMPLE_RATE, sweep

BLOCKS = (32, 64, 128, 256, 512)
REPEATS = 3
GAP_SEC = 0.6  # longer than any delay expected


def signal_to_play() -> tuple[np.ndarray, list[int]]:
    """The sweeps with silence around them, and where each starts."""
    chirp, gap = sweep(), np.zeros(int(GAP_SEC * SAMPLE_RATE))
    starts = [gap.size + n * (chirp.size + gap.size) for n in range(REPEATS)]
    return np.concatenate([gap, *[part for _ in range(REPEATS) for part in (chirp, gap)]]), starts


def delays_ms(recorded: np.ndarray, starts: list[int]) -> list[float]:
    """For each sweep, how long after it was handed to the sound system it came back; nan if not found."""
    chirp = sweep()
    found = []
    for start in starts:
        part = recorded[start : start + chirp.size + int(GAP_SEC * SAMPLE_RATE)]
        size = part.size + chirp.size
        match = np.fft.irfft(np.fft.rfft(part, size) * np.conj(np.fft.rfft(chirp, size)), size)
        match = np.abs(match[: part.size - chirp.size])
        peak = int(np.argmax(match))
        clear = match[peak] > 8 * np.median(match)
        found.append(1000.0 * peak / SAMPLE_RATE if clear else float("nan"))
    return found


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--speakers", default="MacBook")
    parser.add_argument("--mic", default="MacBook")
    args = parser.parse_args(argv)

    import sounddevice as sd

    from noise_cancelling.play.devices import resolve_input_device, resolve_output_device

    mic = resolve_input_device(args.mic)
    speakers, name = resolve_output_device(args.speakers, role="test")
    print(f"speakers: {name}; microphone: {sd.query_devices(mic)['name']}")
    out, starts = signal_to_play()
    print("block   round trip ms (three sweeps)   dropouts")
    for block in BLOCKS:
        dropouts = []
        recorded = sd.playrec(out.astype("float32"), SAMPLE_RATE, channels=1, device=(mic, speakers),
                              blocksize=block, latency=0.0, dtype="float32")
        status = sd.wait()
        if status:
            dropouts.append(str(status))
        found = delays_ms(recorded[:, 0], starts)
        print(f"{block:5d}   " + " ".join(f"{ms:8.1f}" for ms in found) + "      " + (", ".join(dropouts) or "none"))


if __name__ == "__main__":
    main()
