from __future__ import annotations

import io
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
    build_tone_anti_gate_envelope,
    build_tone_sweep_candidates,
    build_tone_lock_seed,
    estimate_secondary_path_ir,
    estimate_anti_phase_from_latency,
    estimate_dominant_tone_frequency,
    estimate_delay,
    derive_path_aware_tone_seed,
    parse_float_list,
    normalize_phase_deg,
    wait_for_phone_tone_reference,
    generate_secondary_path_probe_signal,
    estimate_path_aware_tone_coefficients,
    render_tone_summary_svg,
    render_and_write_tone_report,
    run_tone_repeatability,
    run_secondary_path_probe,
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


def test_build_tone_anti_gate_envelope_alternates_after_delay() -> None:
    envelope = build_tone_anti_gate_envelope(
        total_samples=8,
        sample_rate=1,
        start_sec=2.0,
        period_sec=2.0,
    )

    assert envelope.tolist() == [0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 1.0, 1.0]


def test_estimate_dominant_tone_frequency_finds_known_tone() -> None:
    sample_rate = 48_000
    frequency_hz = 1_000.0
    t = np.arange(sample_rate, dtype=np.float32) / sample_rate
    tone = 0.2 * np.sin(2.0 * np.pi * frequency_hz * t).astype(np.float32)

    estimate = estimate_dominant_tone_frequency(tone, sample_rate, min_hz=100.0, max_hz=2_000.0)

    assert abs(float(estimate["frequency_hz"]) - frequency_hz) < 5.0
    assert float(estimate["confidence"]) > 10.0


def test_build_tone_lock_seed_returns_scaled_initial_weights() -> None:
    sample_rate = 48_000
    frequency_hz = 1_000.0
    t = np.arange(sample_rate, dtype=np.float32) / sample_rate
    tone = 0.2 * np.sin(2.0 * np.pi * frequency_hz * t).astype(np.float32)

    seed = build_tone_lock_seed(
        tone,
        sample_rate,
        anti_amplitude=0.12,
        min_hz=100.0,
        max_hz=2_000.0,
    )

    assert abs(float(seed["frequency_hz"]) - frequency_hz) < 5.0
    assert abs(float(seed["initial_w_sin"])) <= 0.12 + 1e-6
    assert abs(float(seed["initial_w_cos"])) <= 0.12 + 1e-6


def test_build_tone_lock_seed_finds_tone_in_tail_window() -> None:
    sample_rate = 48_000
    frequency_hz = 1_000.0
    silence = np.zeros(sample_rate // 2, dtype=np.float32)
    t = np.arange(sample_rate // 2, dtype=np.float32) / sample_rate
    tone = 0.2 * np.sin(2.0 * np.pi * frequency_hz * t).astype(np.float32)
    signal = np.concatenate([silence, tone])

    seed = build_tone_lock_seed(
        signal[-(sample_rate // 4) :],
        sample_rate,
        anti_amplitude=0.12,
        min_hz=100.0,
        max_hz=2_000.0,
    )

    assert abs(float(seed["frequency_hz"]) - frequency_hz) < 5.0


def test_wait_for_phone_tone_reference_waits_for_server_and_command(monkeypatch) -> None:
    sample_rate = 48_000
    frequency_hz = 1_000.0
    t = np.arange(sample_rate // 10, dtype=np.float32) / sample_rate
    tone = (0.2 * np.sin(2.0 * np.pi * frequency_hz * t)).astype(np.float32)
    buf = io.BytesIO()
    wavfile.write(buf, sample_rate, tone)
    audio_bytes = buf.getvalue()

    states = iter(
        [
            ConnectionRefusedError("server not up yet"),
            {
                "revision": 7,
                "current_command": {
                    "kind": "play_tone",
                    "audio_url": "http://example.test/tone.wav",
                    "frequency_hz": frequency_hz,
                },
            },
        ]
    )

    def fake_fetch_json(_url: str, timeout_sec: float = 5.0) -> dict[str, object]:
        state = next(states)
        if isinstance(state, Exception):
            raise state
        return state

    class FakeResponse:
        def __init__(self, data: bytes):
            self._data = data

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self) -> bytes:
            return self._data

    monkeypatch.setattr("noise_canceller.fetch_json", fake_fetch_json)
    monkeypatch.setattr(
        "noise_canceller.urllib.request.urlopen",
        lambda url, timeout=10.0: FakeResponse(audio_bytes),
    )

    reference, phone_command, phone_state = wait_for_phone_tone_reference(
        "http://127.0.0.1:8765",
        timeout_sec=1.0,
        poll_sec=0.0,
    )

    assert reference.size == tone.size
    assert phone_command["kind"] == "play_tone"
    assert int(phone_state["revision"]) == 7


def test_update_tone_controller_moves_toward_cancellation() -> None:
    w_sin, w_cos = update_tone_controller(0.12, 0.0, 0.08, -0.04, 0.5)
    assert w_sin < 0.12
    assert w_cos > 0.0


def test_normalize_phase_and_probe_values() -> None:
    assert normalize_phase_deg(-45.0) == 315.0
    assert build_phase_probe_values(180.0, 15.0) == [180.0, 165.0, 195.0]
    assert build_amplitude_probe_values(0.1, 0.05) == [0.1, 0.05, 0.15000000000000002]


def test_generate_secondary_path_probe_signal_supports_noise_and_chirp() -> None:
    noise_a = generate_secondary_path_probe_signal(48000, 0.05, 0.1, probe_type="noise", seed=7)
    noise_b = generate_secondary_path_probe_signal(48000, 0.05, 0.1, probe_type="noise", seed=7)
    chirp = generate_secondary_path_probe_signal(48000, 0.05, 0.1, probe_type="chirp", seed=7)

    assert noise_a.shape == noise_b.shape == chirp.shape
    assert np.allclose(noise_a, noise_b)
    assert not np.allclose(noise_a, chirp)
    assert float(np.max(np.abs(noise_a))) > 0.0
    assert float(np.max(np.abs(chirp))) > 0.0


def test_estimate_secondary_path_ir_recovers_peak_delay() -> None:
    rng = np.random.default_rng(5)
    probe = rng.standard_normal(2048).astype(np.float32)
    ir = np.zeros(32, dtype=np.float32)
    ir[7] = 1.0
    ir[11] = 0.3
    response = np.convolve(probe, ir, mode="full")[: probe.size].astype(np.float32)

    estimate = estimate_secondary_path_ir(
        probe,
        response,
        sample_rate=48000,
        ir_len_samples=32,
    )

    assert abs(int(estimate["peak_index"]) - 7) <= 1
    assert float(estimate["confidence"]) > 1.0
    assert float(estimate["latency_samples"]) >= 0.0
    assert float(estimate["latency_ms"]) >= 0.0


def test_estimate_path_aware_tone_coefficients_uses_secondary_path_ir() -> None:
    mic = np.array([0.0, 0.0, 1.0, 0.0], dtype=np.float32)
    tone_sin = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32)
    tone_cos = np.array([0.0, 1.0, 0.0, 0.0], dtype=np.float32)
    ir = np.array([0.0, 1.0], dtype=np.float32)

    plain = estimate_path_aware_tone_coefficients(mic, tone_sin, tone_cos, None)
    aware = estimate_path_aware_tone_coefficients(mic, tone_sin, tone_cos, ir)

    assert plain["coeff_sin"] != aware["coeff_sin"] or plain["coeff_cos"] != aware["coeff_cos"]


def test_derive_path_aware_tone_seed_is_conservative() -> None:
    seed = derive_path_aware_tone_seed(
        {
            "latency_samples": 6815.0,
            "peak_strength": 0.0037,
            "probe_amplitude": 0.08,
        },
        sample_rate=48000,
        frequency_hz=120.0,
        default_anti_phase_deg=180.0,
        default_anti_amplitude=0.12,
    )

    assert 0.0 <= seed["anti_phase_deg"] < 360.0
    assert 0.02 <= seed["anti_amplitude"] <= 0.12
    assert seed["gain_scale"] <= 1.0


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


def test_run_secondary_path_probe_writes_artifacts(tmp_path: Path, monkeypatch) -> None:
    cfg = RunConfig(sample_rate=48000, duration_sec=1.0, frequency_hz=120.0, input_device=1, output_device=2)
    captured: dict[str, np.ndarray] = {}
    ir = np.zeros(48, dtype=np.float32)
    ir[9] = 1.0
    ir[14] = 0.25

    def fake_playrec(data, samplerate, channels, dtype, input_mapping, output_mapping, device):
        captured["probe"] = np.asarray(data, dtype=np.float32).reshape(-1)
        response = np.convolve(captured["probe"], ir, mode="full")[: captured["probe"].size].astype(np.float32)
        return response.reshape(-1, 1)

    monkeypatch.setattr("noise_canceller.sd.playrec", fake_playrec)
    monkeypatch.setattr("noise_canceller.sd.wait", lambda: None)

    report = run_secondary_path_probe(
        cfg,
        tmp_path,
        probe_type="chirp",
        duration_sec=0.05,
        amplitude=0.1,
        ir_len_sec=0.05,
        seed=11,
    )

    secondary = report["secondary_path"]
    assert secondary["probe_type"] == "chirp"
    assert secondary["speaker_probe_file"] == "speaker_probe.wav"
    assert secondary["mic_probe_file"] == "mic_probe.wav"
    assert secondary["ir_file"] == "secondary_path_ir.npy"
    assert secondary["report_file"] == "secondary_path_report.json"
    assert secondary["summary_svg"] == "secondary_path_summary.svg"
    assert (tmp_path / "speaker_probe.wav").exists()
    assert (tmp_path / "mic_probe.wav").exists()
    assert (tmp_path / "secondary_path_ir.npy").exists()
    assert (tmp_path / "secondary_path_report.json").exists()
    assert (tmp_path / "secondary_path_summary.svg").exists()
    assert secondary["sample_rate"] == 48000
    assert secondary["input_device"] == 1
    assert secondary["output_device"] == 2
    assert secondary["latency_samples"] >= 0.0
    assert secondary["latency_ms"] >= 0.0
    assert secondary["confidence"] > 0.0
    assert captured["probe"].size > 0
