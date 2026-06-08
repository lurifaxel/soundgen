from __future__ import annotations

import importlib.util
import json
import threading
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "phone_noise_lab_server.py"

spec = importlib.util.spec_from_file_location("phone_noise_lab_server", SCRIPT)
assert spec is not None and spec.loader is not None
server_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server_mod)


def _start_server(tmp_path: Path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    state = server_mod.PhoneNoiseLabState(run_dir, "http://127.0.0.1:0", 48_000)
    server = server_mod.PhoneNoiseLabServer(("127.0.0.1", 0), server_mod.PhoneNoiseLabHandler, state)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def _read_json(url: str) -> dict[str, object]:
    with urllib.request.urlopen(url, timeout=5.0) as response:
        assert response.status == 200
        return json.loads(response.read().decode("utf-8"))


def _post_json(url: str, payload: dict[str, object]) -> dict[str, object]:
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=data, method="POST", headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=5.0) as response:
        assert response.status == 200
        return json.loads(response.read().decode("utf-8"))


def test_server_exposes_state_command_log_and_artifacts(tmp_path: Path) -> None:
    server, thread = _start_server(tmp_path)
    host, port = server.server_address
    base_url = f"http://{host}:{port}"
    try:
        health = _read_json(f"{base_url}/api/health")
        assert health["status"] == "ok"

        state = _read_json(f"{base_url}/api/state")
        assert state["revision"] == 0
        assert state["command_count"] == 0
        assert state["current_command"]["kind"] == "idle"

        first = _post_json(
            f"{base_url}/api/command",
            {
                "kind": "play_tone",
                "frequency_hz": 120.0,
                "amplitude": 0.2,
                "duration_sec": 0.25,
                "sample_rate": 48_000,
                "command_id": "tone_1",
            },
        )
        assert first["ok"] is True
        assert first["command"]["kind"] == "play_tone"
        assert first["state"]["revision"] == 1
        assert first["state"]["command_count"] == 1

        command = first["command"]
        audio_path = tmp_path / "run" / command["audio_file"]
        assert audio_path.exists()

        log = _read_json(f"{base_url}/api/command-log")
        assert log["count"] == 1
        assert len(log["entries"]) == 1
        assert log["entries"][0]["command"]["kind"] == "play_tone"

        with urllib.request.urlopen(f"{base_url}/artifacts/{command['audio_file']}", timeout=5.0) as response:
            assert response.status == 200
            assert response.headers["Content-Type"].startswith("audio/")
            assert response.read()

        second = _post_json(f"{base_url}/api/command", {"kind": "stop"})
        assert second["command"]["kind"] == "stop"
        assert second["state"]["revision"] == 2
        assert second["state"]["command_count"] == 2

        state_after = _read_json(f"{base_url}/api/state")
        assert state_after["current_command"]["kind"] == "stop"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5.0)


def test_server_preserves_phone_mic_meter_heartbeat(tmp_path: Path) -> None:
    server, thread = _start_server(tmp_path)
    host, port = server.server_address
    base_url = f"http://{host}:{port}"
    try:
        heartbeat = _post_json(
            f"{base_url}/api/phone-heartbeat",
            {
                "screen": "phone-noise-source",
                "connection_state": "connected",
                "audio_primed": True,
                "playing": False,
                "mic_meter": {
                    "ok": True,
                    "rms_dbfs": -42.5,
                    "peak_dbfs": -20.0,
                    "sample_rate": 48000,
                    "is_streaming": True,
                    "detail": "Mic meter active",
                },
            },
        )

        assert heartbeat["status"]["mic_meter"]["ok"] is True
        assert heartbeat["status"]["mic_meter"]["rms_dbfs"] == -42.5
        assert heartbeat["status"]["mic_meter"]["is_streaming"] is True

        readback = _read_json(f"{base_url}/api/phone-heartbeat")
        assert readback["status"]["mic_meter"]["peak_dbfs"] == -20.0
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5.0)

def test_server_preserves_mic_meter_probe_frequency(tmp_path: Path) -> None:
    server, thread = _start_server(tmp_path)
    host, port = server.server_address
    base_url = f"http://{host}:{port}"
    try:
        enabled = _post_json(
            f"{base_url}/api/command",
            {
                "kind": "enable_mic_meter",
                "target_tone_frequency_hz": 180.0,
            },
        )

        assert enabled["command"]["kind"] == "enable_mic_meter"
        assert enabled["command"]["target_tone_frequency_hz"] == 180.0

        readback = _read_json(f"{base_url}/api/state")
        assert readback["current_command"]["target_tone_frequency_hz"] == 180.0
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5.0)


def test_server_preserves_mic_meter_audio_source(tmp_path: Path) -> None:
    server, thread = _start_server(tmp_path)
    host, port = server.server_address
    base_url = f"http://{host}:{port}"
    try:
        enabled = _post_json(
            f"{base_url}/api/command",
            {
                "kind": "enable_mic_meter",
                "mic_config": {"audio_source": "unprocessed"},
            },
        )

        assert enabled["command"]["kind"] == "enable_mic_meter"
        assert enabled["command"]["mic_config"] == {"audio_source": "unprocessed"}

        readback = _read_json(f"{base_url}/api/state")
        assert readback["current_command"]["mic_config"] == {"audio_source": "unprocessed"}
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5.0)
