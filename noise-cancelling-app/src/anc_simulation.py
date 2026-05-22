#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from anc_profiles import choose_controller_profile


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
    primary_path_delay_samples: int = 24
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


def brown_like_noise(rng: np.random.Generator, n: int) -> np.ndarray:
    white = rng.standard_normal(n).astype(np.float32)
    out = np.zeros(n, dtype=np.float32)
    acc = 0.0
    for i in range(n):
        acc += float(white[i])
        out[i] = acc
    return out


def burst_noise(rng: np.random.Generator, n: int) -> np.ndarray:
    white = rng.standard_normal(n).astype(np.float32)
    out = np.zeros(n, dtype=np.float32)
    burst_len = max(32, n // 20)
    gap_len = max(64, n // 16)
    idx = 0
    active = True
    while idx < n:
        span = burst_len if active else gap_len
        end = min(n, idx + span)
        if active:
            ramp = np.linspace(0.25, 1.0, end - idx, dtype=np.float32)
            out[idx:end] = white[idx:end] * ramp
        idx = end
        active = not active
    return out


def build_noise(cfg: SimConfig, rng: np.random.Generator, n: int) -> np.ndarray:
    white = rng.standard_normal(n).astype(np.float32)
    pink = pink_like_noise(rng, n, poles=cfg.pink_pole)
    brown = brown_like_noise(rng, n)
    burst = burst_noise(rng, n)
    if cfg.noise_mode == "white":
        base = white
    elif cfg.noise_mode == "pink":
        base = pink
    elif cfg.noise_mode == "brown":
        base = brown
    elif cfg.noise_mode == "burst":
        base = burst
    else:
        w = float(np.clip(cfg.blend, 0.0, 1.0))
        harmonic = 0.5 * pink + 0.5 * brown
        transient = 0.6 * burst + 0.4 * white
        base = (1.0 - w) * transient + w * harmonic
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
    primary = np.zeros_like(ref)
    if cfg.primary_path_delay_samples <= 0:
        primary[:] = ref
    else:
        delay = min(int(cfg.primary_path_delay_samples), n - 1)
        primary[delay:] = ref[: n - delay]

    h_sec = make_secondary_path(cfg)
    sec_len = len(h_sec)
    sec_use = min(sec_len, cfg.filter_len)
    anti_at_mic = np.zeros(n, dtype=np.float32)
    speaker_out = np.zeros(n, dtype=np.float32)
    error = np.zeros(n, dtype=np.float32)

    w = np.zeros(cfg.filter_len, dtype=np.float32)
    ref_hist = np.zeros(cfg.filter_len, dtype=np.float32)
    filtered_hist = np.zeros(cfg.filter_len, dtype=np.float32)
    speaker_hist = np.zeros(sec_len, dtype=np.float32)

    for i in range(n):
        ref_hist[1:] = ref_hist[:-1]
        ref_hist[0] = ref[i]
        x_vec = ref_hist.copy()

        filtered_hist[1:] = filtered_hist[:-1]
        filtered_hist[0] = float(np.dot(h_sec[:sec_use], ref_hist[:sec_use]))

        y = float(np.dot(w, x_vec))
        y = float(np.clip(y, -cfg.output_limit, cfg.output_limit))
        speaker_out[i] = y

        speaker_hist[1:] = speaker_hist[:-1]
        speaker_hist[0] = y
        anti = float(np.dot(h_sec, speaker_hist))
        anti_at_mic[i] = anti

        e = primary[i] + anti
        error[i] = e

        norm = float(np.dot(filtered_hist, filtered_hist) + 1e-9)
        w = (1.0 - cfg.leak) * w - (cfg.step_size / norm) * e * filtered_hist

    features, profile = choose_controller_profile(ref, cfg.sample_rate)
    first = max(cfg.sample_rate // 2, n // 6)
    baseline = primary[:first]
    post = error[-first:]
    reduction = rms_db(baseline) - rms_db(post)
    return {
        "config": asdict(cfg),
        "detected_regime": profile.regime,
        "signal_features": asdict(features),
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
