from __future__ import annotations

import json
import importlib.util
import sys
from types import SimpleNamespace
from pathlib import Path

import numpy as np
import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_phone_quiet_spot_search.py"

spec = importlib.util.spec_from_file_location("run_phone_quiet_spot_search", SCRIPT)
assert spec is not None and spec.loader is not None
quiet = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = quiet
spec.loader.exec_module(quiet)


def test_build_refinement_candidates_clamps_and_wraps() -> None:
    center = quiet.Candidate(frequency_hz=45.0, amplitude=0.02, phase_deg=350.0)

    candidates = quiet.build_refinement_candidates(
        center,
        frequency_step_hz=10.0,
        amplitude_step=0.03,
        phase_step_deg=45.0,
        min_frequency_hz=40.0,
        max_frequency_hz=260.0,
        min_amplitude=0.0,
        max_amplitude=0.18,
    )

    assert quiet.Candidate(frequency_hz=40.0, amplitude=0.0, phase_deg=305.0) in candidates
    assert quiet.Candidate(frequency_hz=55.0, amplitude=0.05, phase_deg=35.0) in candidates
    assert all(40.0 <= candidate.frequency_hz <= 260.0 for candidate in candidates)
    assert all(0.0 <= candidate.amplitude <= 0.18 for candidate in candidates)
    assert all(0.0 <= candidate.phase_deg < 360.0 for candidate in candidates)


def test_should_replace_best_uses_reduction_db() -> None:
    assert quiet.should_replace_best({"reduction_db": 0.2}, None) is True
    assert quiet.should_replace_best({"reduction_db": 0.1}, {"reduction_db": 0.2}) is False
    assert quiet.should_replace_best({"reduction_db": 0.3}, {"reduction_db": 0.2}) is True
    assert quiet.should_replace_best({"reduction_db": None}, {"reduction_db": 0.2}) is False


def test_should_replace_best_prefers_quieter_candidate_on_tie() -> None:
    louder = {
        "candidate": {"frequency_hz": 180.0, "amplitude": 0.09, "phase_deg": 354.15},
        "reduction_db": 0.0,
        "tone_reduction_db": 0.0,
        "priority_score": 0.0009673600230762247,
    }
    quieter = {
        "candidate": {"frequency_hz": 180.0, "amplitude": 0.045, "phase_deg": 354.15},
        "reduction_db": 0.0,
        "tone_reduction_db": 0.0,
        "priority_score": 0.0009673600230762247,
    }

    assert quiet.should_replace_best(quieter, louder) is True
    assert quiet.should_replace_best(louder, quieter) is False


def test_top_unique_scores_keeps_best_per_candidate() -> None:
    scores = [
        {"candidate": {"frequency_hz": 80.0, "amplitude": 0.09, "phase_deg": 0.0}, "reduction_db": 2.0},
        {"candidate": {"frequency_hz": 80.0, "amplitude": 0.09, "phase_deg": 360.0}, "reduction_db": 8.0},
        {"candidate": {"frequency_hz": 75.0, "amplitude": 0.09, "phase_deg": 0.0}, "reduction_db": 4.0},
        {"candidate": {"frequency_hz": 90.0, "amplitude": 0.09, "phase_deg": 0.0}, "reduction_db": None},
    ]

    selected = quiet.top_unique_scores(scores, 2)

    assert [score["reduction_db"] for score in selected] == [8.0, 4.0]


def test_top_unique_scores_prefers_quieter_ties() -> None:
    scores = [
        {
            "candidate": {"frequency_hz": 180.0, "amplitude": 0.09, "phase_deg": 354.15},
            "reduction_db": 0.0,
            "tone_reduction_db": 0.0,
            "priority_score": 0.0009673600230762247,
        },
        {
            "candidate": {"frequency_hz": 180.0, "amplitude": 0.045, "phase_deg": 354.15},
            "reduction_db": 0.0,
            "tone_reduction_db": 0.0,
            "priority_score": 0.0009673600230762247,
        },
    ]

    selected = quiet.top_unique_scores(scores, 1)

    assert selected[0]["candidate"]["amplitude"] == 0.045


def test_source_visibility_self_calibration_uses_cached_report(monkeypatch, tmp_path) -> None:
    run_dir = tmp_path / "runs" / "phone_quiet_spot_search" / "20260607-130000_phone_quiet_spot_search"
    calibration_run_dir = run_dir / "source_visibility_calibration" / "20260607-130010_phone_source_visibility"
    calibration_run_dir.mkdir(parents=True, exist_ok=True)
    (calibration_run_dir / "report.json").write_text(
        json.dumps(
            {
                "config": {
                    "source_output_device_spec": "JBL Flip 6",
                    "source_output_device_name": "Huset JBL Flip 6",
                    "source_amplitudes": [0.04, 0.08],
                },
                "visible_amplitudes": [0.08, 0.04],
                "results": [],
            }
        ),
        encoding="utf-8",
    )

    def fail_if_called(*_args, **_kwargs):  # noqa: ANN001, ANN201
        raise AssertionError("source visibility calibration should use the cached report")

    monkeypatch.setattr(quiet.subprocess, "run", fail_if_called)

    selected, calibration = quiet.run_source_visibility_self_calibration(
        args=SimpleNamespace(
            server_url="http://127.0.0.1:8765",
            source_output_device="JBL Flip 6",
            source_frequency_hz=180.0,
            calibration_source_amplitudes="0.00,0.01,0.02,0.04,0.06,0.08",
        ),
        run_dir=run_dir,
    )

    assert selected == 0.04
    assert calibration is not None
    assert calibration["seed_source"] == "cached_source_visibility"
    assert calibration["calibration_report"] == str(calibration_run_dir / "report.json")


def test_summarize_confirmation_uses_valid_reductions() -> None:
    candidate = quiet.Candidate(frequency_hz=80.0, amplitude=0.09, phase_deg=0.0)

    summary = quiet.summarize_confirmation(
        candidate,
        [
            {"reduction_db": 1.0, "rms_mean_dbfs": -30.0},
            {"reduction_db": 3.0, "rms_mean_dbfs": -32.0},
            {"reduction_db": None, "rms_mean_dbfs": None},
        ],
    )

    assert summary["candidate"] == candidate.__dict__
    assert summary["repeat_count"] == 3
    assert summary["valid_reduction_count"] == 2
    assert summary["reduction_mean_db"] == 2.0
    assert summary["reduction_min_db"] == 1.0
    assert summary["reduction_max_db"] == 3.0
    assert summary["rms_mean_dbfs"] == -31.0


def test_resolve_search_frequencies_from_phone_estimate() -> None:
    args = SimpleNamespace(
        search_frequencies_hz="auto",
        auto_frequency_half_width_hz=20.0,
        auto_frequency_step_hz=10.0,
        auto_frequency_min_confidence_db=1.0,
        min_search_frequency_hz=40.0,
        max_search_frequency_hz=260.0,
    )
    status = {
        "mic_meter": {
            "low_frequency_estimate": {
                "frequency_hz": 82.0,
                "confidence_db": 4.0,
            },
        },
    }

    assert quiet.resolve_search_frequencies(args, status) == [62.0, 72.0, 82.0, 92.0, 102.0]


def test_resolve_search_frequencies_rejects_weak_auto_estimate() -> None:
    args = SimpleNamespace(
        search_frequencies_hz="auto",
        auto_frequency_half_width_hz=20.0,
        auto_frequency_step_hz=10.0,
        auto_frequency_min_confidence_db=3.0,
        min_search_frequency_hz=40.0,
        max_search_frequency_hz=260.0,
    )
    status = {
        "mic_meter": {
            "low_frequency_estimate": {
                "frequency_hz": 82.0,
                "confidence_db": 1.0,
            },
        },
    }

    try:
        quiet.resolve_search_frequencies(args, status)
    except RuntimeError as exc:
        assert "confidence" in str(exc)
    else:
        raise AssertionError("expected weak auto estimate to fail")


def test_success_gate_requires_reduction_duration_and_safety() -> None:
    final_score = {
        "duration_sec": 10.0,
        "reduction_db": 10.5,
        "rms_max_dbfs": -30.0,
        "peak_max_dbfs": -12.0,
        "local_control_score": {
            "rms_max_dbfs": -28.0,
        },
    }

    result = quiet.evaluate_success_gate(
        final_score,
        target_reduction_db=10.0,
        required_duration_sec=10.0,
        max_instant_worsening_db=1.0,
        max_peak_dbfs=-3.0,
    )

    assert result["ok"] is True
    assert result["failed_checks"] == []


def test_success_gate_rejects_loud_or_short_candidate() -> None:
    final_score = {
        "duration_sec": 4.0,
        "reduction_db": 10.5,
        "rms_max_dbfs": -20.0,
        "peak_max_dbfs": -1.0,
        "local_control_score": {
            "rms_max_dbfs": -28.0,
        },
    }

    result = quiet.evaluate_success_gate(
        final_score,
        target_reduction_db=10.0,
        required_duration_sec=10.0,
        max_instant_worsening_db=1.0,
        max_peak_dbfs=-3.0,
    )

    assert result["ok"] is False
    assert result["failed_checks"] == ["duration", "instant_worsening", "peak"]


def test_success_gate_names_missing_final_control_capture() -> None:
    final_score = {
        "duration_sec": 5.0,
        "reduction_db": None,
        "tone_reduction_db": None,
        "rms_max_dbfs": -20.0,
        "peak_max_dbfs": -10.0,
        "local_control_score": {
            "sample_count": 0,
            "rms_max_dbfs": None,
        },
    }

    result = quiet.evaluate_success_gate(
        final_score,
        target_reduction_db=10.0,
        required_duration_sec=10.0,
        max_instant_worsening_db=1.0,
        max_peak_dbfs=-3.0,
    )

    assert result["ok"] is False
    assert result["reason"] == "missing final control capture"
    assert result["failed_checks"][0] == "control_capture"


def test_build_final_hold_raw_capture_config_uses_bounded_capture_window() -> None:
    candidate = quiet.Candidate(frequency_hz=180.0, amplitude=0.012, phase_deg=144.0)

    config = quiet.build_final_hold_raw_capture_config(
        phase_label="final_hold_predictive",
        candidate=candidate,
        settle_sec=0.8,
        score_sec=30.0,
        poll_sec=0.25,
    )

    assert config["enabled"] is True
    assert config["label"] == "final_hold_predictive_180hz"
    assert config["sample_rate"] == 48000
    assert config["capture_id"].startswith("raw_")
    assert config["target_duration_sec"] == 0.5


def test_final_hold_raw_capture_wait_timeout_is_bounded() -> None:
    assert quiet.final_hold_raw_capture_wait_timeout_sec(settle_sec=1.5, hold_sec=10.0) == 90.0
    assert quiet.final_hold_raw_capture_wait_timeout_sec(settle_sec=4.0, hold_sec=50.0) == 90.0


def test_collect_final_hold_control_score_uses_separate_control_window(monkeypatch, tmp_path) -> None:
    calls: list[dict[str, object]] = []

    class DummyToneState:
        def __init__(self) -> None:
            self.state = quiet.Candidate(frequency_hz=180.0, amplitude=0.0, phase_deg=0.0)

        def set(self, frequency_hz: float, amplitude: float, phase_deg: float) -> None:
            self.state = quiet.Candidate(frequency_hz=frequency_hz, amplitude=amplitude, phase_deg=phase_deg)

        def snapshot(self) -> quiet.Candidate:
            return self.state

    def fake_collect_phase_score(**kwargs):
        calls.append(kwargs)
        return {"phase": kwargs["phase"], "samples": [], "tone_mag_mean_dbfs": -50.0, "rms_mean_dbfs": -60.0}

    monkeypatch.setattr(quiet, "collect_phase_score", fake_collect_phase_score)

    args = SimpleNamespace(
        final_control_sec=10.0,
        final_hold_raw_capture=True,
        settle_sec=0.8,
        poll_sec=0.25,
        server_url="http://127.0.0.1:8765",
    )
    candidate = quiet.Candidate(frequency_hz=180.0, amplitude=0.004167, phase_deg=28.247771)
    anti_state = DummyToneState()

    score = quiet.collect_final_hold_control_score(
        args=args,
        best_candidate=candidate,
        anti_state=anti_state,
        phone_server_run_dir=tmp_path,
        all_samples=[],
    )

    assert score is not None
    assert len(calls) == 1
    call = calls[0]
    assert call["phase"] == "final_control"
    assert float(call["duration_sec"]) == 10.0
    assert call["raw_capture_label"] == "final_control"
    assert call["raw_capture_frequency_hz"] == 180.0
    assert call["raw_capture_enabled"] is True
    assert anti_state.snapshot().amplitude == 0.0
    assert anti_state.snapshot().phase_deg == 28.247771


def test_collect_phase_score_arms_raw_capture_after_settle(monkeypatch, tmp_path) -> None:
    events: list[str] = []

    monkeypatch.setattr(quiet.time, "sleep", lambda seconds: events.append(f"sleep:{seconds}"))

    def fake_post_phone_command(server_url, command):
        events.append(f"post:{command['kind']}")
        return {"command": command}

    def fake_collect_score(**kwargs):
        events.append(f"collect:{kwargs['phase']}")
        return {"phase": kwargs["phase"], "samples": [], "tone_mag_mean_dbfs": -50.0, "rms_mean_dbfs": -60.0}

    monkeypatch.setattr(quiet, "post_phone_command", fake_post_phone_command)
    monkeypatch.setattr(quiet, "collect_score", fake_collect_score)
    monkeypatch.setattr(
        quiet,
        "wait_for_raw_capture_artifacts",
        lambda *args, **kwargs: {
            "status": {"capture_id": args[2]["capture_id"], "uploaded": True, "error": None},
            "artifacts": quiet.raw_capture_artifact_paths(args[1], args[2]),
            "artifacts_present": True,
            "missing_artifacts": [],
            "timed_out": False,
        },
    )
    monkeypatch.setattr(
        quiet,
        "raw_audio_score_from_capture",
        lambda raw_capture, frequency_hz, window_duration_sec=0.2: {
            "band_source": "raw_audio",
            "wav_path": str((raw_capture or {}).get("wav_path") or ""),
            "frequency_hz": frequency_hz,
            "tone_mag_dbfs": -40.0,
            "wideband_rms_dbfs": -50.0,
        },
    )

    candidate = quiet.Candidate(frequency_hz=180.0, amplitude=0.01, phase_deg=30.0)
    score = quiet.collect_phase_score(
        server_url="http://127.0.0.1:8765",
        phase="candidate",
        candidate=candidate,
        duration_sec=1.0,
        settle_sec=0.5,
        poll_sec=0.25,
        all_samples=[],
        raw_capture_enabled=True,
        phone_server_run_dir=tmp_path,
        raw_capture_frequency_hz=180.0,
        raw_capture_label="candidate",
    )

    assert score["raw_audio_score"]["tone_mag_dbfs"] == -40.0
    assert events[:3] == ["sleep:0.5", "post:enable_mic_meter", "collect:candidate"]
    assert score["raw_capture"]["artifacts"]["wav_path"].endswith("candidate_180hz.wav")


def test_wait_for_raw_capture_artifacts_waits_for_files(monkeypatch, tmp_path) -> None:
    raw_capture = {
        "capture_id": "raw_20260626_deadbeef",
        "label": "source_180hz",
    }
    phone_server_run_dir = tmp_path
    heartbeat_wav = tmp_path / "phone_raw_audio" / "raw_20260626_deadbeef_source_180hz.wav"
    heartbeat_json = tmp_path / "phone_raw_audio" / "raw_20260626_deadbeef_source_180hz.json"
    artifacts = {"wav_path": str(heartbeat_wav), "json_path": str(heartbeat_json)}
    wav_path = Path(artifacts["wav_path"])
    json_path = Path(artifacts["json_path"])
    calls: list[int] = []

    def fake_fetch_heartbeat(server_url: str, timeout_sec: float = 1.0):  # noqa: ARG001
        calls.append(1)
        if len(calls) == 1:
            return {
                "mic_meter": {
                    "raw_audio_capture": {
                        "capture_id": raw_capture["capture_id"],
                        "uploaded": True,
                        "error": None,
                        "wav_path": str(heartbeat_wav),
                        "metadata_path": str(heartbeat_json),
                    }
                }
            }
        wav_path.parent.mkdir(parents=True, exist_ok=True)
        wav_path.write_bytes(b"RIFF")
        json_path.write_text("{}", encoding="utf-8")
        return {
            "mic_meter": {
                "raw_audio_capture": {
                    "capture_id": raw_capture["capture_id"],
                    "uploaded": True,
                    "error": None,
                    "wav_path": str(heartbeat_wav),
                    "metadata_path": str(heartbeat_json),
                }
            }
        }

    monkeypatch.setattr(quiet, "fetch_heartbeat", fake_fetch_heartbeat)
    monkeypatch.setattr(quiet.time, "sleep", lambda *_args, **_kwargs: None)

    result = quiet.wait_for_raw_capture_artifacts(
        "http://127.0.0.1:8765",
        phone_server_run_dir,
        raw_capture,
        timeout_sec=1.0,
        poll_sec=0.0,
    )

    assert result["timed_out"] is False
    assert result["artifacts_present"] is True
    assert result["artifact_source"] == "heartbeat"
    assert result["missing_artifacts"] == []
    assert wav_path.exists()
    assert json_path.exists()
    assert len(calls) >= 2


def test_wait_for_raw_capture_artifacts_times_out_when_files_never_land(monkeypatch, tmp_path) -> None:
    raw_capture = {
        "capture_id": "raw_20260626_deadbeef",
        "label": "source_180hz",
    }
    phone_server_run_dir = tmp_path

    monkeypatch.setattr(
        quiet,
        "fetch_heartbeat",
        lambda *_args, **_kwargs: {
            "mic_meter": {
                "raw_audio_capture": {
                    "capture_id": raw_capture["capture_id"],
                    "uploaded": True,
                    "error": None,
                    "wav_path": None,
                    "metadata_path": None,
                }
            }
        },
    )
    monkeypatch.setattr(quiet.time, "sleep", lambda *_args, **_kwargs: None)

    result = quiet.wait_for_raw_capture_artifacts(
        "http://127.0.0.1:8765",
        phone_server_run_dir,
        raw_capture,
        timeout_sec=0.01,
        poll_sec=0.0,
    )

    assert result["timed_out"] is True
    assert result["artifacts_present"] is False
    assert result["artifact_source"] == "derived"
    assert set(result["missing_artifacts"]) == {"wav_path", "json_path"}


def test_raw_capture_artifact_paths_match_server_layout(tmp_path) -> None:
    raw_capture = {
        "capture_id": "raw_20260604_deadbeef",
        "label": "final_hold_predictive_180hz",
    }

    paths = quiet.raw_capture_artifact_paths(tmp_path, raw_capture)

    assert paths["wav_path"].endswith("phone_raw_audio/raw_20260604_deadbeef_final_hold_predictive_180hz.wav")
    assert paths["json_path"].endswith("phone_raw_audio/raw_20260604_deadbeef_final_hold_predictive_180hz.json")


@pytest.mark.recordings(
    "runs/phone_predictive_180hz/20260604-170914_phone_quiet_spot_search/report.json",
)
def test_raw_audio_score_from_capture_prefers_a_centered_short_window() -> None:
    report_path = ROOT / "runs" / "phone_predictive_180hz" / "20260604-170914_phone_quiet_spot_search" / "report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    wav_path = report["final_score"]["raw_audio_score"]["wav_path"]

    score = quiet.raw_audio_score_from_capture({"wav_path": wav_path}, frequency_hz=180.0)

    assert score is not None
    assert score["band_source"] == "raw_audio"
    assert score["window_duration_sec"] is not None
    assert 0.19 <= float(score["window_duration_sec"]) <= 0.21
    assert float(score["window_start_sec"]) > 1.0
    assert np.isfinite(score["tone_mag_dbfs"])
    assert np.isfinite(score["tone_complex_real"])
    assert np.isfinite(score["tone_complex_imag"])


def test_phone_server_run_dir_prefers_server_state_path(monkeypatch, tmp_path) -> None:
    fallback = tmp_path / "fallback"
    server_dir = tmp_path / "server_state"
    server_dir.mkdir()

    monkeypatch.setattr(
        quiet,
        "fetch_json",
        lambda url, timeout_sec=3.0: {"run_dir_path": str(server_dir)} if url.endswith("/api/state") else {},
    )

    assert quiet.phone_server_run_dir_from_state("http://127.0.0.1:8765", fallback) == server_dir


def test_phone_server_run_dir_falls_back_when_server_state_missing(monkeypatch, tmp_path) -> None:
    fallback = tmp_path / "fallback"
    fallback.mkdir()

    monkeypatch.setattr(quiet, "fetch_json", lambda url, timeout_sec=3.0: {})

    assert quiet.phone_server_run_dir_from_state("http://127.0.0.1:8765", fallback) == fallback


def test_score_helpers_prefer_raw_audio_scores_when_available() -> None:
    score = {
        "tone_mag_mean_dbfs": -50.0,
        "rms_mean_dbfs": -60.0,
        "raw_audio_score": {
            "tone_mag_dbfs": -42.5,
            "wideband_rms_dbfs": -51.25,
        },
    }

    assert quiet.score_tone_mag_dbfs(score) == -42.5
    assert quiet.score_rms_dbfs(score) == -51.25


@pytest.mark.recordings(
    "runs/phone_predictive_180hz/20260604-170914_phone_quiet_spot_search/phone_mic_samples.jsonl",
)
def test_continuous_predictive_tracker_uses_complex_step_on_real_180hz_sample() -> None:
    report_path = ROOT / "runs" / "phone_predictive_180hz" / "20260604-170914_phone_quiet_spot_search" / "phone_mic_samples.jsonl"
    sample = None
    for line in report_path.read_text(encoding="utf-8").splitlines():
        candidate = json.loads(line)
        if candidate.get("phase") == "final_hold_predictive":
            sample = candidate
            break
    assert sample is not None

    candidate = quiet.Candidate(frequency_hz=180.0, amplitude=0.006713, phase_deg=212.527897)
    tracker = quiet.ContinuousPredictiveTracker(
        initial_candidate=candidate,
        horizon_sec=0.5,
        amplitude_step=0.0025,
        min_amplitude=0.0,
        max_amplitude=0.18,
        source_frequency_hz=180.0,
        min_confidence_db=0.5,
        min_stability_score=0.0,
        use_complex_step=True,
        complex_step_gain=0.25,
        complex_step_max_update_magnitude=0.01,
    )

    next_candidate = tracker.update(sample, elapsed_sec=float(sample["elapsed_sec"]), current_candidate=candidate)

    assert next_candidate is not None
    assert tracker.last_update_reason == "complex_step"
    assert tracker.update_count == 1
    assert quiet.candidate_key(next_candidate) != quiet.candidate_key(candidate)
    current_complex = complex(
        candidate.amplitude * np.cos(np.deg2rad(candidate.phase_deg)),
        candidate.amplitude * np.sin(np.deg2rad(candidate.phase_deg)),
    )
    next_complex = complex(
        next_candidate.amplitude * np.cos(np.deg2rad(next_candidate.phase_deg)),
        next_candidate.amplitude * np.sin(np.deg2rad(next_candidate.phase_deg)),
    )
    assert 0.0 < abs(next_complex - current_complex) <= 0.00250001
    summary = tracker.summary()
    assert summary["use_complex_step"] is True
    assert summary["normalize_complex_step"] is True
    assert summary["complex_step_gain"] == 0.25
    assert summary["complex_step_max_update_magnitude"] == 0.01


def test_build_continuous_predictive_tracker_uses_normalized_complex_step() -> None:
    candidate = quiet.Candidate(frequency_hz=180.0, amplitude=0.004, phase_deg=30.0)
    tracker = quiet.build_continuous_predictive_tracker(
        initial_candidate=candidate,
        horizon_sec=0.5,
        amplitude_step=0.0025,
        min_amplitude=0.0,
        max_amplitude=0.18,
        source_frequency_hz=180.0,
        min_confidence_db=0.5,
        min_stability_score=0.0,
        complex_step_config=quiet.ComplexStepConfig(gain=0.25),
    )

    summary = tracker.summary()

    assert summary["use_complex_step"] is True
    assert summary["normalize_complex_step"] is True
    assert summary["complex_step_gain"] == 0.25
    assert summary["complex_step_max_update_magnitude"] == 0.0025


@pytest.mark.recordings(
    "runs/phone_predictive_180hz/20260606-154817_phone_quiet_spot_search/report.json",
)
def test_continuous_predictive_tracker_replay_updates_without_amplitude_saturation() -> None:
    run_dir = ROOT / "runs" / "phone_predictive_180hz" / "20260606-154817_phone_quiet_spot_search"
    report = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
    seed = quiet.Candidate(**report["final_score"]["candidate"])
    samples = [
        json.loads(line)
        for line in (run_dir / "phone_mic_samples.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    samples = [sample for sample in samples if sample.get("phase") == "final_hold_predictive"]
    tracker = quiet.build_continuous_predictive_tracker(
        initial_candidate=seed,
        horizon_sec=0.2,
        amplitude_step=0.003,
        min_amplitude=0.0,
        max_amplitude=0.18,
        source_frequency_hz=180.0,
        min_confidence_db=0.5,
        min_stability_score=0.0,
        complex_step_config=quiet.ComplexStepConfig(gain=0.25),
    )
    current_candidate = seed

    for sample in samples:
        next_candidate = tracker.update(
            sample,
            elapsed_sec=float(sample["elapsed_sec"]),
            current_candidate=current_candidate,
        )
        if next_candidate is not None:
            current_candidate = next_candidate

    summary = tracker.summary()

    assert summary["update_count"] == 1
    assert summary["fallback_count"] == len(samples) - 1
    assert summary["stale_sample_count"] == len(samples) - 1
    assert current_candidate.amplitude < 0.18


def test_continuous_predictive_tracker_rejects_repeated_telemetry_key() -> None:
    candidate = quiet.Candidate(frequency_hz=180.0, amplitude=0.004, phase_deg=30.0)
    tracker = quiet.build_continuous_predictive_tracker(
        initial_candidate=candidate,
        horizon_sec=0.2,
        amplitude_step=0.003,
        min_amplitude=0.0,
        max_amplitude=0.18,
        source_frequency_hz=180.0,
        min_confidence_db=0.5,
        min_stability_score=0.0,
        complex_step_config=quiet.ComplexStepConfig(gain=0.25),
    )
    sample = {
        "phone_updated_utc": "2026-06-06T15:48:15Z",
        "low_frequency_telemetry": {
            "updated_at_ms": 1780760860425,
            "frequency_hz": 180.0,
            "magnitude_dbfs": -70.0,
            "phase_deg": 41.0,
            "confidence_db": 1.0,
        },
    }

    first = tracker.update(sample, elapsed_sec=0.0, current_candidate=candidate)
    second = tracker.update(sample, elapsed_sec=0.5, current_candidate=first or candidate)

    assert first is not None
    assert second is None
    assert tracker.summary()["stale_sample_count"] == 1
    assert tracker.summary()["last_update_reason"] == "stale_telemetry"


def test_continuous_predictive_tracker_allows_bounded_repeated_telemetry_key() -> None:
    candidate = quiet.Candidate(frequency_hz=180.0, amplitude=0.004, phase_deg=30.0)
    tracker = quiet.ContinuousPredictiveTracker(
        initial_candidate=candidate,
        horizon_sec=0.2,
        amplitude_step=0.003,
        min_amplitude=0.0,
        max_amplitude=0.18,
        source_frequency_hz=180.0,
        min_confidence_db=0.5,
        min_stability_score=0.0,
        use_complex_step=True,
        complex_step_gain=0.25,
        complex_step_max_update_magnitude=0.01,
        stale_telemetry_repeat_limit=3,
    )
    sample = {
        "phone_updated_utc": "2026-06-06T15:48:15Z",
        "low_frequency_telemetry": {
            "updated_at_ms": 1780760860425,
            "frequency_hz": 180.0,
            "magnitude_dbfs": -70.0,
            "phase_deg": 41.0,
            "confidence_db": 1.0,
        },
    }

    first = tracker.update(sample, elapsed_sec=0.0, current_candidate=candidate)
    second = tracker.update(sample, elapsed_sec=0.5, current_candidate=first or candidate)
    third = tracker.update(sample, elapsed_sec=1.0, current_candidate=second or first or candidate)
    fourth = tracker.update(sample, elapsed_sec=1.5, current_candidate=third or second or first or candidate)

    assert first is not None
    assert second is not None
    assert third is not None
    assert fourth is None
    assert tracker.summary()["stale_sample_count"] == 3
    assert tracker.summary()["last_update_reason"] == "stale_telemetry"


def test_continuous_predictive_tracker_relocks_to_best_candidate_on_tone_worsening() -> None:
    candidate = quiet.Candidate(frequency_hz=180.0, amplitude=0.004, phase_deg=30.0)
    tracker = quiet.ContinuousPredictiveTracker(
        initial_candidate=candidate,
        horizon_sec=0.5,
        amplitude_step=0.0025,
        min_amplitude=0.0,
        max_amplitude=0.18,
        source_frequency_hz=180.0,
        min_confidence_db=0.0,
        min_stability_score=0.0,
        use_complex_step=True,
        complex_step_gain=0.25,
        complex_step_max_update_magnitude=0.01,
    )
    first_sample = {
        "phone_updated_utc": "2026-06-07T12:52:00Z",
        "low_frequency_telemetry": {
            "updated_at_ms": 1780841520000,
            "frequency_hz": 180.0,
            "magnitude_dbfs": -70.0,
            "phase_deg": 41.0,
            "confidence_db": 1.0,
        },
    }
    second_sample = {
        "phone_updated_utc": "2026-06-07T12:52:01Z",
        "low_frequency_telemetry": {
            "updated_at_ms": 1780841521000,
            "frequency_hz": 180.0,
            "magnitude_dbfs": -60.0,
            "phase_deg": 61.0,
            "confidence_db": 1.0,
        },
    }

    first = tracker.update(first_sample, elapsed_sec=0.0, current_candidate=candidate)
    second = tracker.update(second_sample, elapsed_sec=0.5, current_candidate=first or candidate)

    assert first is not None
    assert second is not None
    assert second.amplitude < candidate.amplitude
    assert second.phase_deg == quiet.normalize_phase_deg(first.phase_deg)
    assert quiet.candidate_key(second) != quiet.candidate_key(first or candidate)
    assert tracker.summary()["last_update_reason"] == "tone_above_best_relock"
    assert tracker.summary()["best_candidate"] == candidate.__dict__


def test_continuous_predictive_tracker_relock_clamps_to_min_amplitude() -> None:
    candidate = quiet.Candidate(frequency_hz=180.0, amplitude=0.004, phase_deg=30.0)
    tracker = quiet.ContinuousPredictiveTracker(
        initial_candidate=candidate,
        horizon_sec=0.5,
        amplitude_step=0.0025,
        min_amplitude=0.003,
        max_amplitude=0.18,
        source_frequency_hz=180.0,
        min_confidence_db=0.0,
        min_stability_score=0.0,
        use_complex_step=True,
        complex_step_gain=0.25,
        complex_step_max_update_magnitude=0.01,
    )
    first_sample = {
        "phone_updated_utc": "2026-06-07T12:52:00Z",
        "low_frequency_telemetry": {
            "updated_at_ms": 1780841520000,
            "frequency_hz": 180.0,
            "magnitude_dbfs": -70.0,
            "phase_deg": 41.0,
            "confidence_db": 1.0,
        },
    }
    second_sample = {
        "phone_updated_utc": "2026-06-07T12:52:01Z",
        "low_frequency_telemetry": {
            "updated_at_ms": 1780841521000,
            "frequency_hz": 180.0,
            "magnitude_dbfs": -60.0,
            "phase_deg": 61.0,
            "confidence_db": 1.0,
        },
    }

    tracker.update(first_sample, elapsed_sec=0.0, current_candidate=candidate)
    tracker.best_candidate = quiet.Candidate(frequency_hz=180.0, amplitude=0.001, phase_deg=30.0)
    tracker.best_tone_mag_dbfs = -71.0

    next_candidate = tracker.update(second_sample, elapsed_sec=0.5, current_candidate=tracker.current_candidate)

    assert tracker.current_candidate.amplitude == 0.003
    assert next_candidate is None or next_candidate.amplitude == 0.003


def test_continuous_predictive_tracker_blends_candidate_transitions() -> None:
    current = quiet.Candidate(frequency_hz=180.0, amplitude=0.010, phase_deg=350.0)
    target = quiet.Candidate(frequency_hz=180.0, amplitude=0.020, phase_deg=10.0)
    tracker = quiet.ContinuousPredictiveTracker(
        initial_candidate=current,
        horizon_sec=0.5,
        amplitude_step=0.0025,
        min_amplitude=0.0,
        max_amplitude=0.18,
        source_frequency_hz=180.0,
        min_confidence_db=0.0,
        min_stability_score=0.0,
        use_complex_step=True,
        complex_step_gain=0.25,
        complex_step_max_update_magnitude=0.01,
        transition_blend=0.25,
    )

    blended = tracker._blend_candidate_transition(current, target)

    assert blended.amplitude == 0.0125
    assert blended.phase_deg == 355.0


def test_continuous_predictive_tracker_blends_only_on_steady_hold() -> None:
    candidate = quiet.Candidate(frequency_hz=180.0, amplitude=0.004, phase_deg=30.0)
    sample = {
        "phone_updated_utc": "2026-06-07T12:52:00Z",
        "low_frequency_telemetry": {
            "updated_at_ms": 1780841520000,
            "frequency_hz": 180.0,
            "magnitude_dbfs": -70.0,
            "phase_deg": 41.0,
            "confidence_db": 1.0,
        },
        "tone_mag_dbfs": -70.0,
        "tone_confidence_db": 1.0,
        "tone_stability_score": 1.0,
    }
    sample_next = {
        **sample,
        "phone_updated_utc": "2026-06-07T12:52:01Z",
        "low_frequency_telemetry": {
            **sample["low_frequency_telemetry"],
            "updated_at_ms": 1780841521000,
        },
    }

    blended_tracker = quiet.ContinuousPredictiveTracker(
        initial_candidate=candidate,
        horizon_sec=0.5,
        amplitude_step=0.0025,
        min_amplitude=0.0,
        max_amplitude=0.18,
        source_frequency_hz=180.0,
        min_confidence_db=0.5,
        min_stability_score=0.0,
        use_complex_step=True,
        complex_step_gain=0.25,
        complex_step_max_update_magnitude=0.01,
        transition_blend=0.25,
    )
    direct_tracker = quiet.ContinuousPredictiveTracker(
        initial_candidate=candidate,
        horizon_sec=0.5,
        amplitude_step=0.0025,
        min_amplitude=0.0,
        max_amplitude=0.18,
        source_frequency_hz=180.0,
        min_confidence_db=0.5,
        min_stability_score=0.0,
        use_complex_step=True,
        complex_step_gain=0.25,
        complex_step_max_update_magnitude=0.01,
        transition_blend=0.0,
    )

    first_blended = blended_tracker.update(sample, elapsed_sec=0.0, current_candidate=candidate)
    first_direct = direct_tracker.update(sample, elapsed_sec=0.0, current_candidate=candidate)
    assert first_blended is not None
    assert first_direct is not None

    blended_tracker.update(sample_next, elapsed_sec=0.5, current_candidate=candidate)
    direct_tracker.update(sample_next, elapsed_sec=0.5, current_candidate=candidate)
    start_complex = complex(
        candidate.amplitude * np.cos(np.deg2rad(candidate.phase_deg)),
        candidate.amplitude * np.sin(np.deg2rad(candidate.phase_deg)),
    )
    blended_complex = complex(
        blended_tracker.current_candidate.amplitude * np.cos(np.deg2rad(blended_tracker.current_candidate.phase_deg)),
        blended_tracker.current_candidate.amplitude * np.sin(np.deg2rad(blended_tracker.current_candidate.phase_deg)),
    )
    direct_complex = complex(
        direct_tracker.current_candidate.amplitude * np.cos(np.deg2rad(direct_tracker.current_candidate.phase_deg)),
        direct_tracker.current_candidate.amplitude * np.sin(np.deg2rad(direct_tracker.current_candidate.phase_deg)),
    )

    assert abs(blended_complex - direct_complex) <= 1e-12


def test_continuous_predictive_tracker_updates_on_marginal_confidence() -> None:
    candidate = quiet.Candidate(frequency_hz=180.0, amplitude=0.004, phase_deg=30.0)
    tracker = quiet.ContinuousPredictiveTracker(
        initial_candidate=candidate,
        horizon_sec=0.5,
        amplitude_step=0.0025,
        min_amplitude=0.0,
        max_amplitude=0.18,
        source_frequency_hz=180.0,
        min_confidence_db=0.5,
        min_stability_score=0.0,
        use_complex_step=True,
        complex_step_gain=0.25,
        complex_step_max_update_magnitude=0.01,
    )
    sample = {
        "phone_updated_utc": "2026-06-07T12:52:00Z",
        "low_frequency_telemetry": {
            "updated_at_ms": 1780841520000,
            "frequency_hz": 180.0,
            "magnitude_dbfs": -70.0,
            "phase_deg": 41.0,
            "confidence_db": 0.54,
        },
    }

    next_candidate = tracker.update(sample, elapsed_sec=0.0, current_candidate=candidate)

    assert next_candidate is not None
    assert tracker.freeze_reason != "low_confidence_backoff"


def test_continuous_predictive_tracker_prefers_target_band_over_nearby_peak() -> None:
    tracker = quiet.build_continuous_predictive_tracker(
        initial_candidate=quiet.Candidate(frequency_hz=180.0, amplitude=0.004, phase_deg=30.0),
        horizon_sec=0.2,
        amplitude_step=0.003,
        min_amplitude=0.0,
        max_amplitude=0.18,
        source_frequency_hz=180.0,
        min_confidence_db=0.5,
        min_stability_score=0.0,
        complex_step_config=quiet.ComplexStepConfig(gain=0.25),
    )
    sample = {
        "low_frequency_telemetry": {
            "frequency_hz": 190.0,
            "magnitude_dbfs": -56.0,
            "phase_deg": 304.0,
            "confidence_db": 2.0,
        },
        "raw_low_frequency_telemetry": {
            "updated_at_ms": 1780760860425,
            "step_hz": 5.0,
            "band_levels": [
                {"frequency_hz": 180.0, "magnitude_dbfs": -70.0, "phase_deg": 41.0},
                {"frequency_hz": 190.0, "magnitude_dbfs": -56.0, "phase_deg": 304.0},
            ],
        },
    }

    selected = tracker._target_frequency_telemetry(sample)

    assert selected is not None
    assert selected["source"] == "target_band"
    assert selected["frequency_hz"] == 180.0
    assert selected["phase_deg"] == 41.0
    assert selected["updated_at_ms"] == 1780760860425


def test_continuous_predictive_tracker_freezes_below_confidence_gate() -> None:
    candidate = quiet.Candidate(frequency_hz=180.0, amplitude=0.004, phase_deg=30.0)
    tracker = quiet.ContinuousPredictiveTracker(
        initial_candidate=candidate,
        horizon_sec=0.5,
        amplitude_step=0.0025,
        min_amplitude=0.0,
        max_amplitude=0.18,
        source_frequency_hz=180.0,
        min_confidence_db=5.0,
        min_stability_score=0.0,
        use_complex_step=True,
        complex_step_gain=0.25,
        complex_step_max_update_magnitude=0.01,
    )

    sample = {
        "low_frequency_telemetry": {"phase_deg": 90.0},
        "tone_mag_dbfs": -60.0,
        "tone_confidence_db": 1.0,
        "tone_stability_score": 1.0,
    }

    next_candidate = tracker.update(sample, elapsed_sec=0.75, current_candidate=candidate)

    assert next_candidate is None
    assert tracker.update_count == 0
    assert tracker.fallback_count == 1
    assert tracker.freeze_reason == "low_confidence"
    assert tracker.last_update_reason == "low_confidence"


def test_score_candidate_uses_raw_audio_scores_when_enabled(monkeypatch, tmp_path) -> None:
    calls: list[str] = []

    class DummyToneState:
        def __init__(self) -> None:
            self.state = quiet.Candidate(frequency_hz=180.0, amplitude=0.0, phase_deg=0.0)

        def set(self, frequency_hz: float, amplitude: float, phase_deg: float) -> None:
            self.state = quiet.Candidate(frequency_hz=frequency_hz, amplitude=amplitude, phase_deg=phase_deg)

        def snapshot(self) -> quiet.Candidate:
            return self.state

    control_score = {
        "phase": "phase_control",
        "candidate": {"frequency_hz": 180.0, "amplitude": 0.0, "phase_deg": 0.0},
        "rms_mean_dbfs": -60.0,
        "tone_mag_mean_dbfs": -40.0,
        "raw_audio_score": {
            "wideband_rms_dbfs": -75.0,
            "tone_mag_dbfs": -50.0,
        },
    }
    candidate_score = {
        "phase": "phase_candidate",
        "candidate": {"frequency_hz": 180.0, "amplitude": 0.01, "phase_deg": 10.0},
        "rms_mean_dbfs": -55.0,
        "tone_mag_mean_dbfs": -35.0,
        "raw_audio_score": {
            "wideband_rms_dbfs": -80.0,
            "tone_mag_dbfs": -58.0,
        },
    }
    phase_scores = [control_score, candidate_score]

    monkeypatch.setattr(quiet, "collect_phase_score", lambda **kwargs: phase_scores.pop(0))

    score = quiet.score_candidate(
        candidate=quiet.Candidate(frequency_hz=180.0, amplitude=0.01, phase_deg=10.0),
        anti_state=DummyToneState(),
        server_url="http://127.0.0.1:8765",
        settle_sec=0.0,
        score_sec=1.0,
        poll_sec=0.25,
        baseline_rms=-70.0,
        baseline_tone_mag=-60.0,
        interleave_control=True,
        all_samples=[],
        phase_prefix="test",
        raw_capture_enabled=True,
        phone_server_run_dir=tmp_path,
    )

    assert score["reduction_db"] == 5.0
    assert score["tone_reduction_db"] == 8.0
    assert score["priority_score"] == 8.0
    assert score["local_control_score"]["raw_audio_score"]["tone_mag_dbfs"] == -50.0
    assert score["raw_audio_score"]["tone_mag_dbfs"] == -58.0


def test_score_candidate_does_not_penalize_raw_audio_priority_for_low_telemetry_confidence(monkeypatch, tmp_path) -> None:
    calls: list[str] = []

    class DummyToneState:
        def __init__(self) -> None:
            self.state = quiet.Candidate(frequency_hz=180.0, amplitude=0.0, phase_deg=0.0)

        def set(self, frequency_hz: float, amplitude: float, phase_deg: float) -> None:
            self.state = quiet.Candidate(frequency_hz=frequency_hz, amplitude=amplitude, phase_deg=phase_deg)

        def snapshot(self) -> quiet.Candidate:
            return self.state

    control_score = {
        "phase": "phase_control",
        "candidate": {"frequency_hz": 180.0, "amplitude": 0.0, "phase_deg": 0.0},
        "rms_mean_dbfs": -60.0,
        "tone_mag_mean_dbfs": -40.0,
        "tone_confidence_mean_db": 12.0,
        "tone_stability_mean": 0.9,
        "tone_clipping_fraction": 0.0,
        "raw_audio_score": {
            "wideband_rms_dbfs": -75.0,
            "tone_mag_dbfs": -50.0,
        },
    }
    candidate_score = {
        "phase": "phase_candidate",
        "candidate": {"frequency_hz": 180.0, "amplitude": 0.01, "phase_deg": 10.0},
        "rms_mean_dbfs": -55.0,
        "tone_mag_mean_dbfs": -35.0,
        "tone_confidence_mean_db": 0.1,
        "tone_stability_mean": 0.0,
        "tone_clipping_fraction": 0.0,
        "raw_audio_score": {
            "wideband_rms_dbfs": -80.0,
            "tone_mag_dbfs": -58.0,
        },
    }
    phase_scores = [control_score, candidate_score]

    monkeypatch.setattr(quiet, "collect_phase_score", lambda **kwargs: phase_scores.pop(0))

    score = quiet.score_candidate(
        candidate=quiet.Candidate(frequency_hz=180.0, amplitude=0.01, phase_deg=10.0),
        anti_state=DummyToneState(),
        server_url="http://127.0.0.1:8765",
        settle_sec=0.0,
        score_sec=1.0,
        poll_sec=0.25,
        baseline_rms=-70.0,
        baseline_tone_mag=-60.0,
        interleave_control=True,
        all_samples=[],
        phase_prefix="test",
        raw_capture_enabled=True,
        phone_server_run_dir=tmp_path,
    )

    assert score["tone_reduction_db"] == 8.0
    assert score["priority_score"] == 8.0
