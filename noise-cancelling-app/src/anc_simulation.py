#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np


@dataclass
class SimConfig:
    sample_rate: int = 48000
    duration_sec: float = 6.0
    filter_len: int = 128
    step_size: float = 0.08
    leak: float = 1e-4
    output_limit: float = 0.7
    seed: int = 123
    noise_mode: str = "blend"
    blend: float = 0.65
    pink_pole: float = 0.985
    secondary_path_taps: int = 24
    secondary_decay: float = 0.88


def pink_like_noise(rng: np.random.Generator, n: int, poles: float) -> np.ndarray:
    white = rng.standard_normal(n).astype(np.float32)
    out = np.zeros(n, dtype=np.float32)
    acc = 0.0
    for i in range(n):
        acc = poles * acc + (1.0 - poles) * float(white[i])
        out[i] = acc
    return out


def build_noise(cfg: SimConfig, rng: np.random.Generator, n: int) -> np.ndarray:
    white = rng.standard_normal(n).astype(np.float32)
    pink = pink_like_noise(rng, n, poles=cfg.pink_pole)
    if cfg.noise_mode == "white":
        base = white
    elif cfg.noise_mode == "pink":
        base = pink
    else:
        w = float(np.clip(cfg.blend, 0.0, 1.0))
        base = (1.0 - w) * white + w * pink
    return base / (np.max(np.abs(base)) + 1e-8)


def make_secondary_path(cfg: SimConfig) -> np.ndarray:
    taps = cfg.secondary_path_taps
    h = np.zeros(taps, dtype=np.float32)
    delay = max(1, min(6, taps // 4))
    for i in range(delay, taps):
        h[i] = (cfg.secondary_decay ** (i - delay))
    h /= np.sqrt(np.sum(h * h) + 1e-12)
    return h


def rms_db(x: np.ndarray) -> float:
    return float(20 * np.log10(np.sqrt(np.mean(np.square(x)) + 1e-12) + 1e-12))


def simulate_nlms_anc(cfg: SimConfig) -> dict:
    rng = np.random.default_rng(cfg.seed)
    n = int(cfg.duration_sec * cfg.sample_rate)
    ref = build_noise(cfg, rng, n)
    primary = ref.copy()

    h_sec = make_secondary_path(cfg)
    anti_at_mic = np.zeros(n, dtype=np.float32)
    speaker_out = np.zeros(n, dtype=np.float32)
    error = np.zeros(n, dtype=np.float32)

    w = np.zeros(cfg.filter_len, dtype=np.float32)
    x_hist = np.zeros(cfg.filter_len - 1, dtype=np.float32)

    for i in range(n):
        x_hist = np.append(x_hist, ref[i])[-(cfg.filter_len - 1) :]
        x_vec = np.concatenate(([ref[i]], x_hist[::-1]))[: cfg.filter_len].astype(np.float32)

        y = -float(np.dot(w, x_vec))
        y = float(np.clip(y, -cfg.output_limit, cfg.output_limit))
        speaker_out[i] = y

        # secondary path from speaker to mic
        sec_start = max(0, i - len(h_sec) + 1)
        sec_seg = speaker_out[sec_start : i + 1][::-1]
        h_seg = h_sec[: len(sec_seg)]
        anti = float(np.dot(sec_seg, h_seg))
        anti_at_mic[i] = anti

        e = primary[i] + anti
        error[i] = e

        norm = float(np.dot(x_vec, x_vec) + 1e-9)
        w = (1.0 - cfg.leak) * w - (cfg.step_size / norm) * e * x_vec

    first = max(cfg.sample_rate // 2, n // 6)
    baseline = primary[:first]
    post = error[-first:]
    reduction = rms_db(baseline) - rms_db(post)
    return {
        "config": asdict(cfg),
        "metrics": {
            "baseline_rms_db": rms_db(baseline),
            "post_rms_db": rms_db(post),
            "estimated_reduction_db": float(reduction),
            "final_weight_rms": float(np.sqrt(np.mean(np.square(w)) + 1e-12)),
        },
    }


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Offline ANC simulation runner")
    p.add_argument("--config", type=str)
    p.add_argument("--output", type=str, default="")
    p.add_argument("--seed", type=int, default=123)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    cfg = SimConfig(seed=args.seed)
    if args.config:
        payload = json.loads(Path(args.config).read_text(encoding="utf-8"))
        cfg = SimConfig(**payload)

    report = simulate_nlms_anc(cfg)
    if args.output:
        Path(args.output).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
