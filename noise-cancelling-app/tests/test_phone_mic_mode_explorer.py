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
    )

    assert calls[0]["kind"] == "enable_mic_meter"
    assert calls[0]["mic_config"] == {"audio_source": "default"}
    assert result["captured_status"]["active_mic_config"]["audio_source"] == "default"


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
