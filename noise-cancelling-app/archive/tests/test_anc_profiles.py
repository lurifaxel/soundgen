from __future__ import annotations

import numpy as np
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from anc_profiles import choose_controller_profile  # noqa: E402
from anc_simulation import SimConfig, build_noise  # noqa: E402


def test_white_noise_routes_to_broadband_profile() -> None:
    cfg = SimConfig(seed=1, noise_mode="white", duration_sec=2.0)
    noise = build_noise(cfg, np.random.default_rng(cfg.seed), int(cfg.duration_sec * cfg.sample_rate))
    features, profile = choose_controller_profile(noise, cfg.sample_rate)
    assert profile.regime == "broadband"
    assert features.spectral_flatness > 0.4


def test_burst_noise_routes_to_transient_profile() -> None:
    cfg = SimConfig(seed=21, noise_mode="burst", duration_sec=2.0)
    noise = build_noise(cfg, np.random.default_rng(cfg.seed), int(cfg.duration_sec * cfg.sample_rate))
    features, profile = choose_controller_profile(noise, cfg.sample_rate)
    assert profile.regime == "transient"
    assert features.crest_factor > 6.0


def test_narrowband_profile_tracks_simulation_winner() -> None:
    cfg = SimConfig(seed=5, noise_mode="white", duration_sec=2.0)
    sample_count = int(cfg.duration_sec * cfg.sample_rate)
    t = np.arange(sample_count, dtype=np.float32) / cfg.sample_rate
    noise = np.sin(2.0 * np.pi * 180.0 * t).astype(np.float32)
    features, profile = choose_controller_profile(noise, cfg.sample_rate)
    assert profile.regime == "narrowband"
    assert profile.filter_len == 48
    assert profile.step_size == 0.02812
    assert profile.leak == 1e-5
    assert profile.output_limit == 1.0
