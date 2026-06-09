from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_phone_mic_mode_explorer.py"
sys.path.insert(0, str(ROOT / "scripts"))

spec = importlib.util.spec_from_file_location("run_phone_mic_mode_explorer", SCRIPT)
assert spec is not None and spec.loader is not None
explorer = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = explorer
spec.loader.exec_module(explorer)


def test_explore_mode_handles_null_active_mic_config(tmp_path: Path, monkeypatch) -> None:
    heartbeats = [
        {"status": {"mic_meter": {"ok": False, "active_mic_config": None, "raw_audio_capture": None}}},
        {"status": {"mic_meter": {"active_mic_config": None, "raw_audio_capture": {"capture_id": "raw_default", "uploaded": False}}}},
        {"status": {"mic_meter": {"active_mic_config": {"audio_source": "default"}, "raw_audio_capture": {"capture_id": "raw_default", "uploaded": True}}}},
    ]
    last_heartbeat = heartbeats[-1]
    calls: list[dict[str, object]] = []

    def fake_post_phone_command(server_url: str, payload: dict[str, object], timeout_sec: float = 10.0) -> dict[str, object]:  # noqa: ARG001
        calls.append(payload)
        return {"ok": True}

    def fake_fetch_json(url: str, timeout_sec: float = 3.0) -> dict[str, object]:  # noqa: ARG001
        nonlocal last_heartbeat
        if url.endswith("/api/state"):
            return {"current_command": {"kind": "disable_mic_meter"}}
        if heartbeats:
            last_heartbeat = heartbeats.pop(0)
        return last_heartbeat

    monkeypatch.setattr(explorer, "post_phone_command", fake_post_phone_command)
    monkeypatch.setattr(explorer, "fetch_json", fake_fetch_json)
    monkeypatch.setattr(explorer, "make_command_id", lambda prefix: f"{prefix}_123")
    monkeypatch.setattr(explorer.time, "sleep", lambda *_args, **_kwargs: None)

    result = explorer.explore_mode(
        "default",
        server_url="http://127.0.0.1:8765",
        sample_rate=48_000,
        capture_sec=0.5,
        wait_sec=1.0,
        tone_output_device="MacBook Pro Speakers",
        tone_frequency_hz=180.0,
        tone_amplitude=0.04,
        tone_sample_rate=44_100,
        tone_mac_output_volume=70,
        tone_warmup_sec=0.0,
        tone_measure_sec=0.25,
        tone_poll_sec=0.0,
        min_tone_delta_db=6.0,
    )

    assert calls[0]["kind"] == "disable_mic_meter"
    assert calls[1]["kind"] == "enable_mic_meter"
    assert calls[1]["mic_config"] == {"audio_source": "default"}
    assert result["captured_status"]["active_mic_config"]["audio_source"] == "default"


def test_explore_mode_handles_null_raw_audio_capture(tmp_path: Path, monkeypatch) -> None:
    heartbeats = [
        {"status": {"mic_meter": {"ok": False, "active_mic_config": None, "raw_audio_capture": None}}},
        {"status": {"mic_meter": {"active_mic_config": {"audio_source": "default"}, "raw_audio_capture": None}}},
        {"status": {"mic_meter": {"active_mic_config": {"audio_source": "default"}, "raw_audio_capture": {"capture_id": "raw_default", "uploaded": True}}}},
    ]
    last_heartbeat = heartbeats[-1]

    def fake_post_phone_command(server_url: str, payload: dict[str, object], timeout_sec: float = 10.0) -> dict[str, object]:  # noqa: ARG001
        return {"ok": True}

    def fake_fetch_json(url: str, timeout_sec: float = 3.0) -> dict[str, object]:  # noqa: ARG001
        nonlocal last_heartbeat
        if url.endswith("/api/state"):
            return {"current_command": {"kind": "disable_mic_meter"}}
        if heartbeats:
            last_heartbeat = heartbeats.pop(0)
        return last_heartbeat

    monkeypatch.setattr(explorer, "post_phone_command", fake_post_phone_command)
    monkeypatch.setattr(explorer, "fetch_json", fake_fetch_json)
    monkeypatch.setattr(explorer, "make_command_id", lambda prefix: f"{prefix}_123")
    monkeypatch.setattr(explorer.time, "sleep", lambda *_args, **_kwargs: None)

    result = explorer.explore_mode(
        "default",
        server_url="http://127.0.0.1:8765",
        sample_rate=48_000,
        capture_sec=0.5,
        wait_sec=1.0,
        tone_output_device="MacBook Pro Speakers",
        tone_frequency_hz=180.0,
        tone_amplitude=0.04,
        tone_sample_rate=44_100,
        tone_mac_output_volume=70,
        tone_warmup_sec=0.0,
        tone_measure_sec=0.25,
        tone_poll_sec=0.0,
        min_tone_delta_db=6.0,
    )

    assert result["captured_status"]["raw_audio_capture"]["capture_id"] == "raw_default"


def test_wait_for_phone_state_command_kind(monkeypatch) -> None:
    states = [
        {"current_command": {"kind": "enable_mic_meter"}},
        {"current_command": {"kind": "disable_mic_meter"}},
    ]

    def fake_fetch_json(url: str, timeout_sec: float = 3.0) -> dict[str, object]:  # noqa: ARG001
        return states.pop(0)

    monkeypatch.setattr(explorer, "fetch_json", fake_fetch_json)
    monkeypatch.setattr(explorer.time, "sleep", lambda *_args, **_kwargs: None)

    status = explorer.wait_for_phone_state_command_kind(
        "http://127.0.0.1:8765",
        "disable_mic_meter",
        timeout_sec=1.0,
        poll_sec=0.0,
    )

    assert status["current_command"]["kind"] == "disable_mic_meter"


def test_build_prepare_command_requests_phone_server_restart(tmp_path: Path) -> None:
    args = type(
        "Args",
        (),
        {
            "server_url": "http://127.0.0.1:8765",
            "public_base_url": "http://127.0.0.1:8765",
            "server_port": 8765,
        },
    )()

    cmd = explorer.build_prepare_command(args, tmp_path / "prep")

    assert "--restart-phone-server" in cmd
    assert str(tmp_path / "prep") in cmd


def test_wait_for_requested_mic_source_requires_requested_source(monkeypatch) -> None:
    heartbeats = [
        {"status": {"mic_meter": {"active_mic_config": {"audio_source": "default"}}}},
        {"status": {"mic_meter": {"active_mic_config": {"audio_source": "mic"}}}},
    ]

    def fake_fetch_json(url: str, timeout_sec: float = 3.0) -> dict[str, object]:  # noqa: ARG001
        return heartbeats.pop(0)

    monkeypatch.setattr(explorer, "fetch_json", fake_fetch_json)
    monkeypatch.setattr(explorer.time, "sleep", lambda *_args, **_kwargs: None)

    status = explorer.wait_for_requested_mic_source(
        "http://127.0.0.1:8765",
        "mic",
        timeout_sec=1.0,
        poll_sec=0.0,
    )

    assert status["active_mic_config"]["audio_source"] == "mic"


def test_measure_tone_response_uses_requested_mic_source(monkeypatch) -> None:
    posts: list[dict[str, object]] = []
    collect_phases: list[str] = []

    class DummyStream:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr(explorer, "resolve_sounddevice_output_device_spec", lambda device, role: (2, "MacBook Pro Speakers"))
    monkeypatch.setattr(explorer, "ensure_macos_output_volume", lambda volume: {"ok": True, "current_volume": volume})
    monkeypatch.setattr(explorer, "post_phone_command", lambda server_url, payload: posts.append(payload) or {"ok": True})
    monkeypatch.setattr(explorer, "wait_for_phone_app_ready", lambda server_url, **kwargs: {"ok": True})  # noqa: ARG005
    monkeypatch.setattr(explorer.sd, "OutputStream", lambda **kwargs: DummyStream())
    monkeypatch.setattr(
        explorer,
        "collect_score",
        lambda **kwargs: collect_phases.append(kwargs["phase"]) or {
            "rms_mean_dbfs": -60.0 if "ambient" in kwargs["phase"] else -50.0,
            "tone_mag_mean_dbfs": -80.0 if "ambient" in kwargs["phase"] else -65.0,
        },
    )
    monkeypatch.setattr(explorer, "low_frequency_estimate_from_status", lambda status: {"frequency_hz": 50, "magnitude_dbfs": -72.0})
    monkeypatch.setattr(explorer, "fetch_json", lambda url: {"status": {"mic_meter": {"active_mic_config": {"audio_source": "mic"}}}})
    monkeypatch.setattr(explorer.time, "sleep", lambda *_args, **_kwargs: None)

    result = explorer.measure_tone_response(
        "mic",
        server_url="http://127.0.0.1:8765",
        tone_output_device="MacBook Pro Speakers",
        tone_frequency_hz=180.0,
        tone_amplitude=0.04,
        tone_sample_rate=44100,
        tone_mac_output_volume=70,
        tone_warmup_sec=0.0,
        tone_measure_sec=0.25,
        tone_poll_sec=0.0,
        min_tone_delta_db=6.0,
    )

    assert posts[0]["mic_config"] == {"audio_source": "mic"}
    assert posts[0]["target_tone_frequency_hz"] == 180.0
    assert collect_phases == ["mic_tone_ambient", "mic_tone_0.04"]
    assert result["tone_delta_db"] == 15.0
    assert result["tone_visible"] is True
