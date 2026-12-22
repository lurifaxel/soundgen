from __future__ import annotations

import importlib.util
import json
import sys
from argparse import Namespace
from datetime import datetime, timezone, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_phone_source_recovery.py"

sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("run_phone_source_recovery", SCRIPT)
assert spec is not None and spec.loader is not None
source_recovery = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = source_recovery
spec.loader.exec_module(source_recovery)


class _FakeStream:
    def __init__(self, *args, **kwargs) -> None:  # noqa: ANN002, ANN003
        self.args = args
        self.kwargs = kwargs

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:  # noqa: ANN001, ANN002, ANN003
        return False


def _fresh_status() -> dict[str, object]:
    now = datetime.now(timezone.utc)
    return {
        "screen": "phone-noise-source",
        "connection_state": "connected",
        "audio_primed": True,
        "updated_utc": now.isoformat(),
        "mic_meter": {"ok": True, "rms_dbfs": -60.0},
    }


def test_run_candidate_accepts_raw_success_even_when_visibility_is_suspicious(monkeypatch, tmp_path: Path) -> None:
    visibility_report = {
        "initial_phone_status": _fresh_status(),
        "visible_amplitudes": [0.06],
        "results": [
                {
                    "visible": True,
                    "tone_delta_db": 8.5,
                    "candidate": {"frequency_hz": 180.0, "amplitude": 0.06},
                    "warmup_estimate": {"frequency_hz": 180.0},
                }
            ],
        "artifacts": {"report": str(tmp_path / "visibility" / "report.json")},
    }
    raw_scores = [
        {
            "raw_audio_score": {
                "tone_mag_dbfs": -40.0,
                "wideband_rms_dbfs": -42.0,
                "tone_bin_hz": 180.0,
            },
            "artifacts": {"wav_path": str(tmp_path / "ambient.wav"), "json_path": str(tmp_path / "ambient.json")},
            "status": _fresh_status(),
        },
        {
            "raw_audio_score": {
                "tone_mag_dbfs": -30.0,
                "wideband_rms_dbfs": -32.0,
                "tone_bin_hz": 180.0,
            },
            "artifacts": {"wav_path": str(tmp_path / "source.wav"), "json_path": str(tmp_path / "source.json")},
            "status": _fresh_status(),
        },
    ]

    monkeypatch.setattr(source_recovery, "run_source_visibility", lambda *_args, **_kwargs: visibility_report)
    monkeypatch.setattr(source_recovery, "capture_raw_score", lambda **_kwargs: raw_scores.pop(0))
    monkeypatch.setattr(source_recovery, "wait_for_phone_mic_meter_ready", lambda *_args, **_kwargs: _fresh_status())
    monkeypatch.setattr(source_recovery, "ensure_macos_output_volume", lambda volume: {"ok": True, "volume": volume})
    monkeypatch.setattr(source_recovery, "phone_server_run_dir_from_state", lambda *_args, **_kwargs: tmp_path / "phone_server")
    monkeypatch.setattr(source_recovery.sd, "OutputStream", _FakeStream)

    candidate = source_recovery._run_candidate(
        args=Namespace(
            server_url="http://127.0.0.1:8765",
            source_output_device="JBL Flip 5",
            source_sample_rate=44100,
            visibility_warmup_sec=0.0,
            visibility_measure_sec=0.0,
            poll_sec=0.0,
            min_tone_delta_db=6.0,
            min_confidence_db=6.0,
            max_frequency_error_hz=5.0,
            raw_warmup_sec=0.0,
            capture_sec=0.5,
            raw_retries=1,
        ),
        frequency_hz=180.0,
        mac_output_volume=90,
        source_amplitudes=[0.04, 0.06, 0.08],
        run_dir=tmp_path,
        source_device_index=3,
        source_device_name="JBL Flip 5",
        candidate_index=1,
        attempt_index=1,
    )

    assert candidate["passes"] is True
    assert candidate["source_over_ambient_db"] == 10.0
    assert candidate["target_frequency_error_hz"] == 0.0
    assert candidate["telemetry_freshness"]["all_fresh"] is True
    assert candidate["raw_capture_artifacts"]["ambient"]["wav_path"].endswith("ambient.wav")
    assert candidate["raw_capture_artifacts"]["source"]["wav_path"].endswith("source.wav")


def test_run_candidate_rejects_flat_zero_visibility(monkeypatch, tmp_path: Path) -> None:
    visibility_report = {
        "initial_phone_status": _fresh_status(),
        "visible_amplitudes": [],
        "results": [
            {"visible": False, "tone_delta_db": 0.0, "candidate": {"frequency_hz": 180.0, "amplitude": 0.04}},
            {"visible": False, "tone_delta_db": 0.0, "candidate": {"frequency_hz": 180.0, "amplitude": 0.06}},
        ],
        "artifacts": {"report": str(tmp_path / "visibility" / "report.json")},
    }
    raw_scores = [
        {
            "raw_audio_score": {
                "tone_mag_dbfs": -40.0,
                "wideband_rms_dbfs": -42.0,
                "tone_bin_hz": 180.0,
            },
            "artifacts": {"wav_path": str(tmp_path / "ambient.wav"), "json_path": str(tmp_path / "ambient.json")},
            "status": _fresh_status(),
        },
        {
            "raw_audio_score": {
                "tone_mag_dbfs": -40.0,
                "wideband_rms_dbfs": -42.0,
                "tone_bin_hz": 180.0,
            },
            "artifacts": {"wav_path": str(tmp_path / "source.wav"), "json_path": str(tmp_path / "source.json")},
            "status": _fresh_status(),
        },
    ]

    monkeypatch.setattr(source_recovery, "run_source_visibility", lambda *_args, **_kwargs: visibility_report)
    monkeypatch.setattr(source_recovery, "capture_raw_score", lambda **_kwargs: raw_scores.pop(0))
    monkeypatch.setattr(source_recovery, "wait_for_phone_mic_meter_ready", lambda *_args, **_kwargs: _fresh_status())
    monkeypatch.setattr(source_recovery, "ensure_macos_output_volume", lambda volume: {"ok": True, "volume": volume})
    monkeypatch.setattr(source_recovery, "phone_server_run_dir_from_state", lambda *_args, **_kwargs: tmp_path / "phone_server")
    monkeypatch.setattr(source_recovery.sd, "OutputStream", _FakeStream)

    candidate = source_recovery._run_candidate(
        args=Namespace(
            server_url="http://127.0.0.1:8765",
            source_output_device="JBL Flip 5",
            source_sample_rate=44100,
            visibility_warmup_sec=0.0,
            visibility_measure_sec=0.0,
            poll_sec=0.0,
            min_tone_delta_db=6.0,
            min_confidence_db=6.0,
            max_frequency_error_hz=5.0,
            raw_warmup_sec=0.0,
            capture_sec=0.5,
            raw_retries=1,
        ),
        frequency_hz=180.0,
        mac_output_volume=90,
        source_amplitudes=[0.04, 0.06, 0.08],
        run_dir=tmp_path,
        source_device_index=3,
        source_device_name="JBL Flip 5",
        candidate_index=1,
        attempt_index=1,
    )

    assert candidate["passes"] is False
    assert "visibility_contains_exact_zero" in candidate["reject_reasons"]
    assert "visibility_repeated_rounded_value" in candidate["reject_reasons"]
    assert "raw_tone_delta_exact_zero" in candidate["suspicious_patterns"]


def test_main_writes_report_schema_and_retry_history(monkeypatch, tmp_path: Path) -> None:
    args = Namespace(
        server_url="http://127.0.0.1:8765",
        public_base_url="http://127.0.0.1:8765",
        server_port=8765,
        source_output_device="JBL Flip 5",
        source_frequencies_hz="140,180",
        source_amplitudes="0.04,0.06",
        mac_output_volumes="70,90",
        source_sample_rate=44100,
        visibility_warmup_sec=0.0,
        visibility_measure_sec=0.0,
        raw_warmup_sec=0.0,
        capture_sec=0.5,
        poll_sec=0.0,
        min_tone_delta_db=6.0,
        min_confidence_db=6.0,
        max_frequency_error_hz=5.0,
        candidate_retries=1,
        raw_retries=1,
        phone_media_volume_steps_from_min=None,
        skip_phone_media_volume_calibration=False,
        wait_sec=1.0,
        output_dir=str(tmp_path / "runs" / "phone_source_recovery"),
        clear_phone_metro_cache=False,
    )
    candidate_fail = {
        "candidate_index": 1,
        "attempt_index": 1,
        "frequency_hz": 140.0,
        "source_amplitude": 0.06,
        "mac_output_volume": 70,
        "source_output_device": 3,
        "source_output_device_name": "JBL Flip 5",
        "selection_reason": "fallback",
        "mac_volume_result": {"ok": True},
        "visibility_report_path": "fail/report.json",
        "visibility_report": {"results": []},
        "source_over_ambient_db": 0.0,
        "target_frequency_error_hz": None,
        "telemetry_freshness": {"all_fresh": False},
        "raw_capture_artifacts": {},
        "clipping_or_saturation_status": {"detected": False},
        "retry_history": [],
        "passes": False,
        "reject_reasons": ["visibility_failed"],
        "source_tone_delta_db": 0.0,
        "raw_rms_delta_db": 0.0,
        "suspicious_patterns": ["visibility_contains_exact_zero"],
    }
    candidate_pass = {
        "candidate_index": 2,
        "attempt_index": 1,
        "frequency_hz": 180.0,
        "source_amplitude": 0.06,
        "mac_output_volume": 90,
        "source_output_device": 3,
        "source_output_device_name": "JBL Flip 5",
        "selection_reason": "fallback",
        "mac_volume_result": {"ok": True},
        "visibility_report_path": "pass/report.json",
        "visibility_report": {"results": []},
        "source_over_ambient_db": 8.5,
        "target_frequency_error_hz": 0.0,
        "telemetry_freshness": {"all_fresh": True},
        "raw_capture_artifacts": {"ambient": {}, "source": {}},
        "clipping_or_saturation_status": {"detected": False},
        "retry_history": [],
        "passes": True,
        "reject_reasons": [],
        "source_tone_delta_db": 8.5,
        "raw_rms_delta_db": 8.0,
        "suspicious_patterns": [],
    }
    candidate_results = [candidate_fail, candidate_pass]

    monkeypatch.setattr(source_recovery, "parse_args", lambda: args)
    monkeypatch.setattr(source_recovery, "run_command", lambda *a, **k: type("Proc", (), {"returncode": 0, "stdout": "", "stderr": ""})())
    monkeypatch.setattr(source_recovery, "resolve_sounddevice_output_device_spec", lambda *_args, **_kwargs: (3, "JBL Flip 5"))
    monkeypatch.setattr(source_recovery, "wait_for_phone_mic_meter_ready", lambda *_args, **_kwargs: _fresh_status())
    monkeypatch.setattr(source_recovery, "phone_server_run_dir_from_state", lambda *_args, **_kwargs: tmp_path / "runs" / "phone_source_recovery" / "prep")

    def fake_run_candidate(**_kwargs):
        return candidate_results.pop(0)

    monkeypatch.setattr(source_recovery, "_run_candidate", fake_run_candidate)

    exit_code = source_recovery.main()
    assert exit_code == 0

    report_path = Path(args.output_dir) / "latest_report.json"
    pointer = json.loads(report_path.read_text(encoding="utf-8"))
    final_report = json.loads(Path(pointer["report_path"]).read_text(encoding="utf-8"))
    assert final_report["decision"] == "pass"
    assert final_report["recommended_frequency_hz"] == 180.0
    assert final_report["recommended_mac_output_volume"] == 90
    assert final_report["pass_fail_decision"] == "pass"
    assert len(final_report["retry_history"]) == 2
    assert "prep_report_path" in final_report
    assert final_report["all_tested_candidates"][0]["frequency_hz"] == 140.0


def test_main_retries_after_candidate_failure(monkeypatch, tmp_path: Path) -> None:
    args = Namespace(
        server_url="http://127.0.0.1:8765",
        public_base_url="http://127.0.0.1:8765",
        server_port=8765,
        source_output_device="JBL Flip 5",
        source_frequencies_hz="140",
        source_amplitudes="0.04,0.06",
        mac_output_volumes="70",
        source_sample_rate=44100,
        visibility_warmup_sec=0.0,
        visibility_measure_sec=0.0,
        raw_warmup_sec=0.0,
        capture_sec=0.5,
        poll_sec=0.0,
        min_tone_delta_db=6.0,
        min_confidence_db=6.0,
        max_frequency_error_hz=5.0,
        candidate_retries=1,
        raw_retries=1,
        phone_media_volume_steps_from_min=None,
        skip_phone_media_volume_calibration=False,
        wait_sec=1.0,
        output_dir=str(tmp_path / "runs" / "phone_source_recovery"),
        clear_phone_metro_cache=False,
    )
    candidate_pass = {
        "candidate_index": 2,
        "attempt_index": 2,
        "frequency_hz": 140.0,
        "source_amplitude": 0.06,
        "mac_output_volume": 70,
        "source_output_device": 3,
        "source_output_device_name": "JBL Flip 5",
        "selection_reason": "fallback",
        "mac_volume_result": {"ok": True},
        "visibility_report_path": "pass/report.json",
        "visibility_report": {"results": []},
        "source_over_ambient_db": 7.0,
        "target_frequency_error_hz": 0.0,
        "telemetry_freshness": {"all_fresh": True},
        "raw_capture_artifacts": {"ambient": {}, "source": {}},
        "clipping_or_saturation_status": {"detected": False},
        "retry_history": [],
        "passes": True,
        "reject_reasons": [],
        "source_tone_delta_db": 7.0,
        "raw_rms_delta_db": 7.0,
        "suspicious_patterns": [],
    }

    monkeypatch.setattr(source_recovery, "parse_args", lambda: args)
    monkeypatch.setattr(source_recovery, "run_command", lambda *a, **k: type("Proc", (), {"returncode": 0, "stdout": "", "stderr": ""})())
    monkeypatch.setattr(source_recovery, "resolve_sounddevice_output_device_spec", lambda *_args, **_kwargs: (3, "JBL Flip 5"))
    monkeypatch.setattr(source_recovery, "wait_for_phone_mic_meter_ready", lambda *_args, **_kwargs: _fresh_status())
    monkeypatch.setattr(source_recovery, "phone_server_run_dir_from_state", lambda *_args, **_kwargs: tmp_path / "runs" / "phone_source_recovery" / "prep")

    calls = {"count": 0}

    def fake_run_candidate(**_kwargs):
        calls["count"] += 1
        if calls["count"] == 1:
            raise RuntimeError("candidate sweep failed")
        return candidate_pass

    monkeypatch.setattr(source_recovery, "_run_candidate", fake_run_candidate)

    exit_code = source_recovery.main()
    assert exit_code == 0

    report_path = Path(args.output_dir) / "latest_report.json"
    pointer = json.loads(report_path.read_text(encoding="utf-8"))
    final_report = json.loads(Path(pointer["report_path"]).read_text(encoding="utf-8"))
    assert final_report["decision"] == "pass"
    assert len(final_report["retry_history"]) == 2
    assert "candidate sweep failed" in final_report["retry_history"][0]["reject_reasons"][0]
    assert final_report["all_tested_candidates"][0]["passes"] is False
