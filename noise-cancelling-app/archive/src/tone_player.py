#!/usr/bin/env python3
from __future__ import annotations

import argparse
import math
import time

import numpy as np
import sounddevice as sd


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Realtime sine tone player for manual cancellation experiments")
    p.add_argument("--output-device", type=int)
    p.add_argument("--frequency-hz", type=float, default=140.0)
    p.add_argument("--amplitude", type=float, default=0.1)
    p.add_argument("--phase-deg", type=float, default=0.0)
    p.add_argument("--sample-rate", type=int, default=48000)
    p.add_argument("--block-size", type=int, default=256)
    p.add_argument("--duration", type=float, default=3600.0)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    played = {"n": 0}
    total_samples = max(1, int(float(args.duration) * int(args.sample_rate)))
    phase_offset = math.radians(float(args.phase_deg))

    def callback(_indata, outdata, frames, _time_info, status):
        if status:
            print(f"audio status: {status}")
        n0 = played["n"]
        n1 = min(n0 + frames, total_samples)
        n = n1 - n0
        if n <= 0:
            raise sd.CallbackStop
        t = np.arange(n0, n1, dtype=np.float64) / float(args.sample_rate)
        y = float(args.amplitude) * np.sin((2.0 * np.pi * float(args.frequency_hz) * t) + phase_offset)
        y = np.clip(y, -0.95, 0.95).astype(np.float32)
        outdata[:n, 0] = y
        if n < len(outdata):
            outdata[n:, 0] = 0.0
        played["n"] = n1
        if played["n"] >= total_samples:
            raise sd.CallbackStop

    print(
        f"Starting tone: freq={float(args.frequency_hz):.3f} Hz, "
        f"amp={float(args.amplitude):.4f}, phase={float(args.phase_deg):.2f} deg"
    )
    with sd.Stream(
        samplerate=int(args.sample_rate),
        blocksize=int(args.block_size),
        dtype="float32",
        channels=(1, 1),
        device=(None, args.output_device),
        callback=callback,
    ):
        while played["n"] < total_samples:
            time.sleep(0.05)
    print("Tone playback completed.")


if __name__ == "__main__":
    main()
