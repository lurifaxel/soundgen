from __future__ import annotations

import importlib.util
import sys
from types import SimpleNamespace
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_phone_source_authority.py"

sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("run_phone_source_authority", SCRIPT)
assert spec is not None and spec.loader is not None
authority = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = authority
spec.loader.exec_module(authority)


def _score(rms: float, amplitude: float = 0.0) -> dict:
    return {
        "rms_mean_dbfs": rms,
        "candidate": {
            "frequency_hz": 80.0,
            "amplitude": amplitude,
            "phase_deg": 0.0,
        },
    }


def test_summarize_frequency_detects_enough_anti_authority() -> None:
    summary = authority.summarize_frequency(
        frequency_hz=80.0,
        ambient_score=_score(-60.0),
        source_score=_score(-30.0),
        anti_scores=[_score(-38.0, 0.09), _score(-34.0, 0.18)],
        allowed_anti_deficit_db=6.0,
    )

    assert summary["source_vs_ambient_db"] == 30.0
    assert summary["anti_vs_source_db"] == -4.0
    assert summary["best_anti_amplitude"] == 0.18
    assert summary["has_authority"] is True


def test_summarize_frequency_rejects_weak_anti_source() -> None:
    summary = authority.summarize_frequency(
        frequency_hz=80.0,
        ambient_score=_score(-60.0),
        source_score=_score(-30.0),
        anti_scores=[_score(-45.0, 0.18)],
        allowed_anti_deficit_db=6.0,
    )

    assert summary["anti_vs_source_db"] == -15.0
    assert summary["has_authority"] is False


def test_summarize_authority_requires_all_frequencies() -> None:
    summary = authority.summarize_authority([
        {"frequency_hz": 80.0, "has_authority": True},
        {"frequency_hz": 140.0, "has_authority": False},
    ])

    assert summary["frequency_count"] == 2
    assert summary["authority_count"] == 1
    assert summary["all_have_authority"] is False


def test_run_health_diagnostic_uses_resolved_output_indices(monkeypatch, tmp_path) -> None:
    devices: list[int] = []
    mic_commands: list[dict[str, object]] = []

    class DummyStream:
        def __init__(self, *, device, **_kwargs):
            devices.append(device)

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr(authority.sd, "OutputStream", DummyStream)
    monkeypatch.setattr(authority, "post_phone_command", lambda *args, **kwargs: None)
    monkeypatch.setattr(authority, "wait_for_phone_mic_meter_ready", lambda *_args, **_kwargs: {"screen": "phone-noise-source"})
    monkeypatch.setattr(authority, "mic_rms_dbfs", lambda _status: -60.0)
    monkeypatch.setattr(authority, "render_health_diagnostic_summary_svg", lambda *_args, **_kwargs: tmp_path / "health_diagnostic_summary.svg")
    monkeypatch.setattr(authority, "resolve_sounddevice_output_device_spec", lambda spec, role: (0 if role == "source" else 3, f"{spec}"))
    monkeypatch.setattr(
        authority,
        "build_mic_meter_command",
        lambda enabled, **kwargs: mic_commands.append({"enabled": enabled, **kwargs}) or {"enabled": enabled, **kwargs},
    )

    def fake_collect_score(**kwargs):
        candidate = kwargs["candidate"]
        return {
            "phase": kwargs["phase"],
            "candidate": {
                "frequency_hz": candidate.frequency_hz,
                "amplitude": candidate.amplitude,
                "phase_deg": candidate.phase_deg,
            },
            "duration_sec": kwargs["duration_sec"],
            "sample_count": 4,
            "rms_mean_dbfs": -40.0,
            "rms_min_dbfs": -41.0,
            "rms_max_dbfs": -39.0,
            "peak_max_dbfs": -30.0,
            "tone_mag_mean_dbfs": -70.0,
            "tone_mag_min_dbfs": -71.0,
            "tone_mag_max_dbfs": -69.0,
            "tone_confidence_mean_db": 10.0,
            "tone_phase_mean_deg": 0.0,
            "tone_stability_mean": 0.0,
            "tone_clipping_fraction": 0.0,
            "samples": [],
        }

    monkeypatch.setattr(authority, "collect_score", fake_collect_score)

    args = SimpleNamespace(
        health_diagnostic=True,
        frequencies_hz="140",
        server_url="http://127.0.0.1:8765",
        mic_source="default",
        source_output_device="JBL Flip 6",
        anti_output_device="MacBook Pro Speakers",
        source_amplitude=0.06,
        anti_amplitude=0.018,
        source_sample_rate=44100,
        anti_sample_rate=48000,
        settle_sec=0.2,
        health_segment_sec=2.0,
        health_gap_sec=1.0,
        poll_sec=0.25,
        health_frequency_hz=140.0,
        health_probe_repeats=1,
        health_round_gap_sec=0.25,
        health_visibility_gate_db=3.0,
        health_rms_visibility_gate_db=3.0,
        health_confidence_gate_db=3.0,
        allowed_anti_deficit_db=6.0,
        output_dir=str(tmp_path),
    )

    report = authority.run_health_diagnostic(args)

    assert devices == [0, 3]
    assert mic_commands[0]["target_tone_frequency_hz"] == 140.0
    assert report["config"]["source_output_device"] == 0
    assert report["config"]["anti_output_device"] == 3
    assert report["calibrated_anti_amplitude"] > 0.018


def test_build_latest_seed_payload_extracts_seed_candidate(tmp_path) -> None:
    report_path = tmp_path / "report.json"
    payload = {
        "config": {
            "source_amplitude": 0.04,
            "source_output_device_spec": "JBL Flip 6",
            "source_output_device_name": "Huset JBL Flip 6",
        },
        "frequencies": [
            {
                "frequency_hz": 180.0,
                "source_tone_mag_dbfs": -7.0,
                "source_tone_phase_deg": 25.0,
                "best_anti_tone_mag_dbfs": -5.5,
                "best_anti_tone_phase_deg": 110.0,
                "best_anti_amplitude": 0.05,
            }
        ],
    }

    seed_payload = authority.build_latest_seed_payload(report_path, payload)

    assert seed_payload is not None
    assert seed_payload["source_output_device_spec"] == "JBL Flip 6"
    assert seed_payload["seed_candidate"]["frequency_hz"] == 180.0


def test_run_uses_resolved_output_indices(monkeypatch, tmp_path) -> None:
    devices: list[int] = []
    mic_configs: list[dict[str, object] | None] = []

    class DummyStream:
        def __init__(self, *, device, **_kwargs):
            devices.append(device)

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr(authority.sd, "OutputStream", DummyStream)
    monkeypatch.setattr(authority, "post_phone_command", lambda *args, **kwargs: None)
    monkeypatch.setattr(authority, "wait_for_phone_mic_meter_ready", lambda *_args, **_kwargs: {"screen": "phone-noise-source"})
    monkeypatch.setattr(authority, "mic_rms_dbfs", lambda _status: -60.0)
    monkeypatch.setattr(authority, "resolve_sounddevice_output_device_spec", lambda spec, role: (0 if role == "source" else 3, f"{spec}"))
    monkeypatch.setattr(
        authority,
        "build_mic_meter_command",
        lambda enabled, **kwargs: mic_configs.append(kwargs) or {"enabled": enabled, **kwargs},
    )
    monkeypatch.setattr(authority.time, "sleep", lambda *_args, **_kwargs: None)

    def fake_collect_score(**kwargs):
        candidate = kwargs["candidate"]
        return {
            "phase": kwargs["phase"],
            "candidate": {
                "frequency_hz": candidate.frequency_hz,
                "amplitude": candidate.amplitude,
                "phase_deg": candidate.phase_deg,
            },
            "duration_sec": kwargs["duration_sec"],
            "sample_count": 4,
            "rms_mean_dbfs": -40.0,
            "rms_min_dbfs": -41.0,
            "rms_max_dbfs": -39.0,
            "peak_max_dbfs": -30.0,
            "tone_mag_mean_dbfs": -70.0,
            "tone_mag_min_dbfs": -71.0,
            "tone_mag_max_dbfs": -69.0,
            "tone_confidence_mean_db": 10.0,
            "tone_phase_mean_deg": 0.0,
            "tone_stability_mean": 0.0,
            "tone_clipping_fraction": 0.0,
            "samples": [],
        }

    monkeypatch.setattr(authority, "collect_score", fake_collect_score)

    args = SimpleNamespace(
        frequencies_hz="140",
        server_url="http://127.0.0.1:8765",
        source_output_device="JBL Flip 6",
        anti_output_device="MacBook Pro Speakers",
        source_amplitude=0.06,
        anti_amplitudes="0.018,0.03",
        source_sample_rate=44100,
        anti_sample_rate=48000,
        settle_sec=0.0,
        score_sec=0.25,
        poll_sec=0.01,
        allowed_anti_deficit_db=6.0,
        mic_source="default",
        output_dir=str(tmp_path),
    )

    report = authority.run(args)

    assert devices == [0, 3]
    assert mic_configs[0]["mic_config"] == {"audio_source": "default"}
    assert mic_configs[0]["target_tone_frequency_hz"] == 140.0
    assert report["config"]["source_output_device"] == 0
    assert report["config"]["anti_output_device"] == 3
    assert report["config"]["mic_source"] == "default"


def test_parse_args_widens_anti_amplitude_calibration(monkeypatch) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "run_phone_source_authority.py",
            "--source-output-device",
            "JBL Flip 5",
            "--anti-output-device",
            "MacBook Pro Speakers",
        ],
    )

    args = authority.parse_args()

    assert args.anti_amplitudes.endswith("0.24,0.30")
