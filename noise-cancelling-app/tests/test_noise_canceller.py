from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from noise_canceller import (  # noqa: E402
    append_ring_buffer,
    build_amplitude_probe_values,
    build_phase_probe_values,
    build_tone_sweep_candidates,
    estimate_anti_phase_from_latency,
    estimate_delay,
    parse_float_list,
    normalize_phase_deg,
    render_tone_summary_svg,
    render_and_write_tone_report,
    run_tone_repeatability,
    snapshot_ring_buffer,
    score_tone_probe_windows,
    RunConfig,
    summarize_tone_repeatability,
    update_tone_controller,
)


def test_estimate_delay_detects_simple_lag() -> None:
    reference = np.zeros(128, dtype=np.float32)
    reference[16] = 1.0
    response = np.zeros(128, dtype=np.float32)
    response[22] = 1.0
    assert estimate_delay(reference, response, max_lag=32) == 6


def test_estimate_anti_phase_from_latency_changes_with_delay() -> None:
    phase_a = estimate_anti_phase_from_latency(0, 44100, 120.0)
    phase_b = estimate_anti_phase_from_latency(3000, 44100, 120.0)
    assert phase_a == 180.0
    assert phase_b != phase_a


def test_tone_sweep_candidates_cover_phase_and_amplitude_grid() -> None:
    candidates = build_tone_sweep_candidates(180.0, 0.1, [-15.0, 0.0, 15.0], [0.5, 1.0])
    assert candidates[0] == (165.0, 0.05)
    assert candidates[-1] == (195.0, 0.1)
    assert len(candidates) == 6


def test_parse_float_list_handles_commas_and_spaces() -> None:
    assert parse_float_list(" -15, 0, 15 ") == [-15.0, 0.0, 15.0]


def test_update_tone_controller_moves_toward_cancellation() -> None:
    w_sin, w_cos = update_tone_controller(0.12, 0.0, 0.08, -0.04, 0.5)
    assert w_sin < 0.12
    assert w_cos > 0.0


def test_normalize_phase_and_probe_values() -> None:
    assert normalize_phase_deg(-45.0) == 315.0
    assert build_phase_probe_values(180.0, 15.0) == [180.0, 165.0, 195.0]
    assert build_amplitude_probe_values(0.1, 0.05) == [0.1, 0.05, 0.15000000000000002]


def test_ring_buffer_snapshot_preserves_order_across_wrap() -> None:
    buffer = np.zeros(5, dtype=np.float32)
    write_pos, filled = append_ring_buffer(buffer, 0, 0, np.array([1, 2, 3], dtype=np.float32))
    write_pos, filled = append_ring_buffer(buffer, write_pos, filled, np.array([4, 5, 6], dtype=np.float32))
    assert (write_pos, filled) == (1, 5)
    assert snapshot_ring_buffer(buffer, write_pos, filled).tolist() == [2.0, 3.0, 4.0, 5.0, 6.0]


def test_render_tone_summary_svg_writes_artifact(tmp_path: Path) -> None:
    report = {
        "report": {
            "before": {"tone_mag_db": 40.0},
            "after": {"tone_mag_db": 35.0},
            "estimated_reduction_db": 5.0,
            "tone_online_trace": [
                {"time_sec": 0.5, "residual_mag": 0.02, "w_sin": 0.1, "w_cos": 0.0},
                {"time_sec": 1.0, "residual_mag": 0.01, "w_sin": 0.08, "w_cos": 0.01},
            ],
        }
    }
    path = render_tone_summary_svg(report, tmp_path)
    assert path is not None
    assert path.exists()
    assert path.suffix == ".svg"


def test_render_tone_summary_svg_supports_hillclimb_report(tmp_path: Path) -> None:
    report = {
        "tone_hillclimb": {
            "trace": [
                {"iteration": 1, "stage": "phase", "action": "move", "phase_step_deg": 15.0, "best_phase_deg": 180.0, "anti_amplitude": 0.1, "estimated_reduction_db": 1.0},
                {"iteration": 2, "stage": "phase", "action": "shrink", "phase_step_deg": 7.5, "best_phase_deg": 180.0, "anti_amplitude": 0.1, "estimated_reduction_db": 1.0},
            ],
        },
        "report": {
            "before": {"tone_mag_db": 42.0},
            "after": {"tone_mag_db": 36.0},
            "estimated_reduction_db": 6.0,
        },
    }
    path = render_tone_summary_svg(report, tmp_path)
    assert path is not None
    assert path.exists()


def test_render_tone_summary_svg_supports_plain_report(tmp_path: Path) -> None:
    report = {
        "config": {
            "frequency_hz": 120.0,
            "anti_phase_deg": 180.0,
            "anti_amplitude": 0.12,
        },
        "report": {
            "before": {"tone_mag_db": 42.0},
            "after": {"tone_mag_db": 38.0},
            "estimated_reduction_db": 4.0,
        },
    }
    path = render_tone_summary_svg(report, tmp_path)
    assert path is not None
    assert path.exists()


def test_score_tone_probe_windows_prefers_repeated_better_windows(tmp_path: Path) -> None:
    sample_rate = 48000
    frequency_hz = 120.0
    settle_seconds = 1.0
    window_sec = 0.5
    before = np.sin(2 * np.pi * frequency_hz * np.arange(sample_rate * 2) / sample_rate).astype(np.float32) * 0.2
    after = np.concatenate(
        [
            np.sin(2 * np.pi * frequency_hz * np.arange(sample_rate // 2) / sample_rate).astype(np.float32) * 0.1,
            np.sin(2 * np.pi * frequency_hz * np.arange(sample_rate // 2) / sample_rate).astype(np.float32) * 0.08,
            np.sin(2 * np.pi * frequency_hz * np.arange(sample_rate // 2) / sample_rate).astype(np.float32) * 0.12,
        ]
    )
    mic = np.concatenate([before[: sample_rate], after])
    wavfile.write(tmp_path / "mic_recording.wav", sample_rate, mic.astype(np.float32))

    result = score_tone_probe_windows(
        tmp_path,
        sample_rate=sample_rate,
        frequency_hz=frequency_hz,
        settle_seconds=settle_seconds,
        window_sec=window_sec,
        window_count=3,
    )

    assert result["score_mode"] == "median_window_reduction"
    assert len(result["window_reductions_db"]) == 3
    assert result["estimated_reduction_db"] > 0.0


def test_summarize_tone_repeatability_reports_pass_fail() -> None:
    attempts = [
        {"attempt": 1, "run_dir": "run_1", "summary_svg": "a.svg", "estimated_reduction_db": 6.5},
        {"attempt": 2, "run_dir": "run_2", "summary_svg": "b.svg", "estimated_reduction_db": 7.0},
        {"attempt": 3, "run_dir": "run_3", "summary_svg": "c.svg", "estimated_reduction_db": 5.5},
    ]

    summary = summarize_tone_repeatability(attempts, target_reduction_db=6.0)

    assert summary["attempt_count"] == 3
    assert summary["passes_target"] is False
    assert summary["reduction_db"]["median"] == 6.5
    assert summary["attempts"][0]["summary_svg"] == "a.svg"


def test_run_tone_repeatability_writes_attempt_reports(tmp_path: Path, monkeypatch) -> None:
    cfg = RunConfig(sample_rate=48000, duration_sec=1.0, frequency_hz=120.0)
    initial_report = {
        "summary_svg": "initial.svg",
        "report": {"estimated_reduction_db": 6.5},
    }
    call_count = {"count": 0}

    def fake_run_cancellation(_cfg, run_dir):
        call_count["count"] += 1
        (run_dir / "mic_recording.wav").write_bytes(b"data")
        (run_dir / "speaker_output.wav").write_bytes(b"data")
        return {
            "before": {"tone_mag_db": 40.0},
            "after": {"tone_mag_db": 33.0},
            "estimated_reduction_db": 7.0 + call_count["count"],
        }

    def fake_render_and_write_tone_report(report, run_dir):
        (run_dir / "tone_summary.svg").write_text("<svg />", encoding="utf-8")
        (run_dir / "report.json").write_text("{}", encoding="utf-8")
        report["summary_svg"] = "tone_summary.svg"
        return report

    monkeypatch.setattr("noise_canceller.run_cancellation", fake_run_cancellation)
    monkeypatch.setattr("noise_canceller.render_and_write_tone_report", fake_render_and_write_tone_report)

    summary = run_tone_repeatability(cfg, tmp_path, initial_report, repeat_count=3)

    assert call_count["count"] == 2
    assert summary["attempt_count"] == 3
    assert (tmp_path / "tone_repeatability" / "attempt_02" / "tone_summary.svg").exists()
    assert (tmp_path / "tone_repeatability" / "attempt_03" / "tone_summary.svg").exists()
    assert (tmp_path / "tone_repeatability" / "summary.json").exists()
