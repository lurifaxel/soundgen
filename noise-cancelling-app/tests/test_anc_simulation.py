from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from anc_simulation import SimConfig, simulate_nlms_anc  # noqa: E402


def test_reduction_is_positive_for_blend_noise() -> None:
    cfg = SimConfig(duration_sec=3.0, seed=7, noise_mode="blend", filter_len=96, step_size=0.06)
    report = simulate_nlms_anc(cfg)
    assert report["metrics"]["estimated_reduction_db"] > 1.0


def test_repeatable_with_same_seed() -> None:
    cfg = SimConfig(duration_sec=2.5, seed=99, noise_mode="pink")
    r1 = simulate_nlms_anc(cfg)
    r2 = simulate_nlms_anc(cfg)
    assert r1["metrics"]["estimated_reduction_db"] == r2["metrics"]["estimated_reduction_db"]


def test_simulation_reports_detected_regime_and_features() -> None:
    cfg = SimConfig(duration_sec=2.0, seed=5, noise_mode="white")
    report = simulate_nlms_anc(cfg)
    assert report["detected_regime"] in {"broadband", "mixed", "transient", "narrowband"}
    assert "spectral_flatness" in report["signal_features"]
    assert "control_mic_reduction_db" in report["metrics"]
    assert "experience_mic_reduction_db" in report["metrics"]
    assert "lt_300hz_reduction_db" in report["metrics"]
    assert "speaker_clipping_count" in report["metrics"]
    assert "convergence_time_sec" in report["metrics"]


def test_new_noise_modes_are_repeatable() -> None:
    brown = SimConfig(duration_sec=2.0, seed=11, noise_mode="brown", step_size=0.06)
    burst = SimConfig(duration_sec=2.0, seed=11, noise_mode="burst", step_size=0.06)
    brown_1 = simulate_nlms_anc(brown)
    brown_2 = simulate_nlms_anc(brown)
    burst_1 = simulate_nlms_anc(burst)
    burst_2 = simulate_nlms_anc(burst)
    assert brown_1["metrics"]["estimated_reduction_db"] == brown_2["metrics"]["estimated_reduction_db"]
    assert burst_1["metrics"]["estimated_reduction_db"] == burst_2["metrics"]["estimated_reduction_db"]


def test_higher_step_size_adapts_faster_than_tiny_step() -> None:
    slow = SimConfig(duration_sec=2.0, seed=3, step_size=0.005)
    fast = SimConfig(duration_sec=2.0, seed=3, step_size=0.08)
    rslow = simulate_nlms_anc(slow)
    rfast = simulate_nlms_anc(fast)
    assert rfast["metrics"]["estimated_reduction_db"] > rslow["metrics"]["estimated_reduction_db"]


def test_no_signal_tail_decays_toward_silence() -> None:
    cfg = SimConfig(duration_sec=2.0, tail_sec=1.0, seed=17, noise_mode="blend")
    report = simulate_nlms_anc(cfg)
    assert report["metrics"]["control_tail_decay_db"] >= 0.0
    assert report["metrics"]["control_tail_rms_db"] < -20.0
