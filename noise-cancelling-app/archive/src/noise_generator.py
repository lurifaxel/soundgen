#!/usr/bin/env python3
from __future__ import annotations

import argparse
import time

import numpy as np
import sounddevice as sd


def pink_like_noise(rng: np.random.Generator, samples: int, poles: float = 0.985) -> np.ndarray:
    white = rng.standard_normal(samples).astype(np.float32)
    out = np.zeros(samples, dtype=np.float32)
    acc = 0.0
    for i in range(samples):
        acc = poles * acc + (1.0 - poles) * float(white[i])
        out[i] = acc
    return out


def make_envelope(block_len: int, sample_rate: int, lfo_hz: float, depth: float, phase: float) -> np.ndarray:
    t = np.arange(block_len, dtype=np.float32) / float(sample_rate)
    env = 1.0 + depth * np.sin(2.0 * np.pi * lfo_hz * t + phase)
    return np.clip(env, 0.05, 2.0)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Realtime noise generator for ANC testing")
    p.add_argument("--output-device", type=int)
    p.add_argument("--sample-rate", type=int, default=48000)
    p.add_argument("--block-size", type=int, default=512)
    p.add_argument("--duration", type=float, default=30.0)
    p.add_argument("--amplitude", type=float, default=0.2)
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--mode", choices=("white", "pink", "blend"), default="blend")
    p.add_argument("--pink-pole", type=float, default=0.985)
    p.add_argument("--blend", type=float, default=0.65, help="0=all white, 1=all pink")
    p.add_argument("--repeat-seconds", type=float, default=0.0, help="If >0, loops a deterministic noise segment")
    p.add_argument("--lfo-hz", type=float, default=0.2, help="Slow amplitude modulation rate")
    p.add_argument("--lfo-depth", type=float, default=0.35, help="Amplitude modulation depth")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    rng = np.random.default_rng(args.seed)
    total_samples = int(args.duration * args.sample_rate)
    played = {"n": 0}

    repeat_buf = None
    if args.repeat_seconds > 0:
        n_rep = max(1, int(args.repeat_seconds * args.sample_rate))
        white = rng.standard_normal(n_rep).astype(np.float32)
        pink = pink_like_noise(rng, n_rep, poles=args.pink_pole)
        if args.mode == "white":
            base = white
        elif args.mode == "pink":
            base = pink
        else:
            w = float(np.clip(args.blend, 0.0, 1.0))
            base = (1.0 - w) * white + w * pink
        repeat_buf = base / (np.max(np.abs(base)) + 1e-8)

    def callback(_indata, outdata, frames, time_info, status):
        if status:
            print(f"audio status: {status}")
        n0 = played["n"]
        n1 = min(n0 + frames, total_samples)
        n = n1 - n0
        if n <= 0:
            raise sd.CallbackStop

        if repeat_buf is not None:
            idx = (np.arange(n0, n1) % len(repeat_buf)).astype(np.int64)
            base = repeat_buf[idx]
        else:
            white = rng.standard_normal(n).astype(np.float32)
            pink = pink_like_noise(rng, n, poles=args.pink_pole)
            if args.mode == "white":
                base = white
            elif args.mode == "pink":
                base = pink
            else:
                w = float(np.clip(args.blend, 0.0, 1.0))
                base = (1.0 - w) * white + w * pink

        phase = 2.0 * np.pi * args.lfo_hz * (n0 / float(args.sample_rate))
        env = make_envelope(n, args.sample_rate, args.lfo_hz, args.lfo_depth, phase)
        y = args.amplitude * base * env
        y = np.clip(y, -0.95, 0.95).astype(np.float32)

        outdata[:n, 0] = y
        if n < len(outdata):
            outdata[n:, 0] = 0.0

        played["n"] += n
        if played["n"] >= total_samples:
            raise sd.CallbackStop

    print("Starting noise generator...")
    print(f"mode={args.mode}, duration={args.duration}s, amplitude={args.amplitude}, seed={args.seed}")
    if args.repeat_seconds > 0:
        print(f"looping repeat segment: {args.repeat_seconds}s")

    with sd.Stream(
        samplerate=args.sample_rate,
        blocksize=args.block_size,
        dtype="float32",
        channels=(1, 1),
        device=(None, args.output_device),
        callback=callback,
    ):
        while played["n"] < total_samples:
            time.sleep(0.05)

    print("Noise playback completed.")


if __name__ == "__main__":
    main()
