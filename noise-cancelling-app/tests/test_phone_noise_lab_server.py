from __future__ import annotations

import importlib.util
import json
import threading
import time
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
                "app_marker": "phone-noise-source-pcm-lifecycle-2026-06-17_15-43",
                "pcm_mic_js_marker": "pcm-js-lifecycle-2026-06-17_15-43",
                "pcm_mic_native_marker": "pcm-native-lifecycle-2026-06-17_15-43",
                "pcm_mic_runtime": {
                    "native_marker": "pcm-native-lifecycle-2026-06-17_15-43",
                    "native_available": True,
                },
                "connection_state": "connected",
                "audio_primed": True,
                "playing": False,
                "current_command_kind": "enable_mic_meter",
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
        assert heartbeat["status"]["app_marker"] == "phone-noise-source-pcm-lifecycle-2026-06-17_15-43"
        assert heartbeat["status"]["pcm_mic_js_marker"] == "pcm-js-lifecycle-2026-06-17_15-43"
        assert heartbeat["status"]["pcm_mic_native_marker"] == "pcm-native-lifecycle-2026-06-17_15-43"
        assert heartbeat["status"]["pcm_mic_runtime"]["native_available"] is True
        assert heartbeat["status"]["current_command_kind"] == "enable_mic_meter"

        readback = _read_json(f"{base_url}/api/phone-heartbeat")
        assert readback["status"]["mic_meter"]["peak_dbfs"] == -20.0
        assert readback["status"]["app_marker"] == "phone-noise-source-pcm-lifecycle-2026-06-17_15-43"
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


def test_server_preserves_media_volume_command_and_heartbeat(tmp_path: Path) -> None:
    server, thread = _start_server(tmp_path)
    host, port = server.server_address
    base_url = f"http://{host}:{port}"
    try:
        command = _post_json(
            f"{base_url}/api/command",
            {
                "kind": "set_media_volume_steps_from_min",
                "steps_from_min": 10,
                "settle_ms": 150,
            },
        )
        assert command["command"]["kind"] == "set_media_volume_steps_from_min"
        assert command["command"]["steps_from_min"] == 10
        assert command["command"]["settle_ms"] == 150

        heartbeat = _post_json(
            f"{base_url}/api/phone-heartbeat",
            {
                "screen": "phone-noise-source",
                "connection_state": "connected",
                "audio_primed": True,
                "playing": False,
                "current_command_kind": "set_media_volume_steps_from_min",
                "media_volume": {
                    "ok": True,
                    "detail": "set",
                    "stream": "STREAM_MUSIC",
                    "requested_steps_from_min": 10,
                    "min_volume": 0,
                    "max_volume": 15,
                    "initial_volume": 7,
                    "target_volume": 10,
                    "final_volume": 10,
                    "settle_ms": 150,
                    "method": "AudioManager.setStreamVolume",
                    "method_detail": "direct",
                    "command_id": command["command"]["command_id"],
                },
            },
        )

        assert heartbeat["status"]["media_volume"]["ok"] is True
        assert heartbeat["status"]["media_volume"]["target_volume"] == 10
        assert heartbeat["status"]["media_volume"]["final_volume"] == 10
        assert heartbeat["status"]["media_volume"]["command_id"] == command["command"]["command_id"]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5.0)


# ---------------------------------------------------------------------------
# Tests for the /api/state-stream SSE endpoint
# ---------------------------------------------------------------------------


def _open_sse_raw(host: str, port: int, path: str, *, timeout_sec: float = 5.0) -> "socket.socket":
    import socket
    s = socket.create_connection((host, port), timeout=timeout_sec)
    s.sendall(f"GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\nConnection: keep-alive\r\n\r\n".encode("ascii"))
    # Read and discard the headers, one byte at a time so that no body bytes are
    # consumed when the first event arrives in the same packet.
    buf = b""
    while b"\r\n\r\n" not in buf:
        chunk = s.recv(1)
        if not chunk:
            break
        buf += chunk
    return s


def _read_sse_events(sock, *, max_events: int = 5, total_timeout_sec: float = 5.0) -> list[str]:
    """Read up to max_events snapshot payloads from an open SSE socket.
    
    Strips HTTP/1.1 chunked transfer encoding before parsing the SSE stream.
    """
    import socket
    import time

    chunks: list[str] = []
    body_buf = b""
    deadline = time.time() + total_timeout_sec
    sock.settimeout(0.5)
    while len(chunks) < max_events and time.time() < deadline:
        try:
            block = sock.recv(4096)
        except socket.timeout:
            continue
        if not block:
            break
        body_buf += block
        # Decode HTTP/1.1 chunked transfer encoding into the SSE body.
        decoded_body, consumed = _decode_chunked(body_buf)
        if consumed > 0:
            body_buf = body_buf[consumed:]
        if not decoded_body:
            continue
        for raw in decoded_body.split(b"\n\n"):
            if not raw:
                continue
            text = raw.decode("utf-8", errors="replace")
            if text.startswith("event: snapshot"):
                lines = text.splitlines()
                payload_parts: list[str] = []
                in_data = False
                for line in lines:
                    if line.startswith("data: "):
                        payload_parts.append(line[len("data: "):])
                        in_data = True
                    elif in_data:
                        # Continuation of the same JSON payload (server uses indent=2).
                        payload_parts.append(line)
                if payload_parts:
                    chunks.append("\n".join(payload_parts))
                    if len(chunks) >= max_events:
                        return chunks
    return chunks


def _decode_chunked(buf: bytes) -> tuple[bytes, int]:
    """Decode HTTP/1.1 chunked transfer encoding.
    Returns (decoded_body, bytes_consumed). Returns (b"", 0) if not enough data yet.
    """
    out = b""
    pos = 0
    while pos < len(buf):
        eol = buf.find(b"\r\n", pos)
        if eol < 0:
            return out, pos
        try:
            size = int(buf[pos:eol], 16)
        except ValueError:
            return out, pos
        if size == 0:
            # End of chunked stream.
            pos = eol + 4  # skip "0\r\n\r\n" if present
            return out, min(pos, len(buf))
        body_start = eol + 2
        body_end = body_start + size
        if body_end + 2 > len(buf):
            # Not enough data yet.
            return out, pos
        out += buf[body_start:body_end]
        pos = body_end + 2
    return out, pos


def test_state_stream_emits_initial_snapshot(tmp_path: Path) -> None:
    server, _thread = _start_server(tmp_path)
    host, port = server.server_address
    sock = None
    try:
        # Retry the open+read a few times to absorb server-thread scheduling.
        events: list[str] = []
        for attempt in range(3):
            sock = _open_sse_raw(host, port, "/api/state-stream", timeout_sec=3.0)
            events = _read_sse_events(sock, max_events=1, total_timeout_sec=5.0)
            if events:
                break
            sock.close()
            sock = None
            threading.Event().wait(0.5)
    finally:
        try:
            if sock is not None:
                sock.close()
        except Exception:
            pass
        server.shutdown()
        server.server_close()
    assert len(events) >= 1, f"expected at least 1 initial snapshot, got {len(events)}"
    payload = json.loads(events[0])
    assert payload["revision"] >= 0
    assert "current_command" in payload


def test_state_stream_pushes_on_command_change(tmp_path: Path) -> None:
    server, _thread = _start_server(tmp_path)
    host, port = server.server_address
    base = f"http://{host}:{port}"
    events: list[dict] = []
    stopped = threading.Event()
    sock_holder: list = [None]

    def consume():
        try:
            sock = _open_sse_raw(host, port, "/api/state-stream", timeout_sec=8.0)
            sock_holder.append(sock)
            while not stopped.is_set():
                try:
                    new_events = _read_sse_events(sock, max_events=10, total_timeout_sec=1.0)
                except Exception:
                    break
                for ev in new_events:
                    events.append(json.loads(ev))
                if new_events:
                    # Got events; continue immediately to fetch more.
                    continue
        except Exception:
            pass

    t = threading.Thread(target=consume, daemon=True)
    t.start()
    # Give the consumer a moment to subscribe.
    threading.Event().wait(0.5)
    # Trigger a command change.
    _post_json(f"{base}/api/command", {"kind": "enable_mic_meter", "command_id": "t1", "mic_config": {"audio_source": "unprocessed"}})
    _post_json(f"{base}/api/command", {"kind": "enable_mic_meter", "command_id": "t2", "mic_config": {"audio_source": "voice_performance"}})
    # Wait until we see at least 3 snapshots (initial + 2 commands) or timeout.
    deadline = threading.Event()
    timer = threading.Timer(5.0, deadline.set)
    timer.start()
    while not deadline.is_set() and len(events) < 3:
        threading.Event().wait(0.05)
    stopped.set()
    if sock_holder:
        try:
            sock_holder[0].close()
        except Exception:
            pass
    server.shutdown()
    server.server_close()
    timer.cancel()
    assert len(events) >= 3, f"expected >= 3 snapshots, got {len(events)}"
    revisions = [e["revision"] for e in events]
    assert revisions == sorted(revisions), f"revisions should be monotonic, got {revisions}"
    sources = [e["current_command"].get("mic_config", {}).get("audio_source") for e in events]
    assert "unprocessed" in sources
    assert "voice_performance" in sources


def test_state_stream_emits_initial_snapshot_and_pushes_on_command_change(tmp_path: Path) -> None:
    """Deterministic single-thread SSE test: subscribe, post two commands,
    verify the stream emits the initial snapshot plus one per command with
    monotonic revisions and the right mic_config payload.
    """
    server, _thread = _start_server(tmp_path)
    host, port = server.server_address
    base = f"http://{host}:{port}"
    sock = None
    try:
        # Retry the open until we see the initial event.
        first: list[str] = []
        for attempt in range(3):
            sock = _open_sse_raw(host, port, "/api/state-stream", timeout_sec=3.0)
            first = _read_sse_events(sock, max_events=1, total_timeout_sec=5.0)
            if first:
                break
            sock.close()
            sock = None
            threading.Event().wait(0.5)
        assert first, "did not receive initial SSE event"
        initial = json.loads(first[0])
        initial_revision = int(initial["revision"])
        # Post two commands and expect two more pushes.
        _post_json(f"{base}/api/command", {"kind": "enable_mic_meter", "command_id": "s1", "mic_config": {"audio_source": "unprocessed"}})
        more = _read_sse_events(sock, max_events=2, total_timeout_sec=5.0)
        assert more, "did not receive push after first command"
        snap1 = json.loads(more[-1])
        _post_json(f"{base}/api/command", {"kind": "enable_mic_meter", "command_id": "s2", "mic_config": {"audio_source": "voice_performance"}})
        more2 = _read_sse_events(sock, max_events=2, total_timeout_sec=5.0)
        assert more2, "did not receive push after second command"
        snap2 = json.loads(more2[-1])
    finally:
        try:
            sock.close()
        except Exception:
            pass
        server.shutdown()
        server.server_close()
    assert int(snap1["revision"]) > initial_revision
    assert int(snap2["revision"]) > int(snap1["revision"])
    assert snap1["current_command"]["mic_config"]["audio_source"] == "unprocessed"
    assert snap2["current_command"]["mic_config"]["audio_source"] == "voice_performance"
