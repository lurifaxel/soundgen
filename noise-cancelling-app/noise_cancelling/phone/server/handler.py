"""The server's HTTP endpoints."""

from __future__ import annotations

import json
import mimetypes
import weakref
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from noise_cancelling.phone.files import utc_timestamp


class PhoneNoiseLabHandler(BaseHTTPRequestHandler):
    # HTTP/1.1 is required for chunked transfer encoding, which SSE relies on.
    protocol_version = "HTTP/1.1"

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path.startswith("/artifacts/"):
            self._send_artifact(Path(path.removeprefix("/artifacts/")).name)
        elif path == "/api/state-stream":
            self._stream_state()
        elif path == "/api/stream":
            self._send_audio()
        elif path in self._READS:
            self._send_json(HTTPStatus.OK, self._READS[path](self))
        else:
            self.send_error(HTTPStatus.NOT_FOUND, "unknown endpoint")

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/api/tone-bank":
            # Kept in memory only: it arrives ten times a second.
            self.server.tone_bank = self._read_json()
            self._send_json(HTTPStatus.OK, {"ok": True})
            return
        if path == "/api/stream":
            self._take_audio()
            return
        write = self._WRITES.get(path)
        if write is None:
            self.send_error(HTTPStatus.NOT_FOUND, "unknown endpoint")
            return
        payload = self._read_json()
        try:
            reply = write(self, payload)
        except Exception as exc:  # pragma: no cover - defensive HTTP path
            self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc)})
            return
        self._send_json(HTTPStatus.OK, {"ok": True, **reply})

    def _take_audio(self) -> None:
        """A block of the phone's sound: raw float32, its place given in the address."""
        query = {name: values[0] for name, values in parse_qs(urlparse(self.path).query).items()}
        body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        self.server.state.feed.put(query["clock"], float(query["rate"]), int(query["start"]), body)
        self._send_json(HTTPStatus.OK, {"ok": True})

    def _send_audio(self) -> None:
        query = {name: values[0] for name, values in parse_qs(urlparse(self.path).query).items()}
        clock, rate, start, body = self.server.state.feed.after(
            query.get("clock", ""), int(query.get("after", 0)), 0.2)
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        for name, value in (("X-Clock", clock), ("X-Rate", rate), ("X-Start", start)):
            self.send_header(name, str(value))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        print(f"[phone-noise-lab] {self.address_string()} - {format % args}")

    # What can be read

    def _health(self) -> dict:
        return {"status": "ok", "server_time_utc": utc_timestamp()}

    def _snapshot(self) -> dict:
        return self.server.state.snapshot()

    def _tone_bank(self) -> dict:
        return {"ok": True, "telemetry": self.server.tone_bank}

    def _heartbeat(self) -> dict:
        return {"ok": True, "status": self.server.state.read_phone_client_status()}

    def _command_log(self) -> dict:
        return {"entries": self.server.state.read_command_log(), "count": int(self.server.state.command_count)}

    _READS = {
        "/api/health": _health,
        "/api/state": _snapshot,
        "/api/tone-bank": _tone_bank,
        "/api/phone-heartbeat": _heartbeat,
        "/api/command-log": _command_log,
    }

    # What can be written

    def _write_heartbeat(self, payload: dict) -> dict:
        return {"status": self.server.state.update_phone_client_status(payload)}

    def _write_raw_audio(self, payload: dict) -> dict:
        return {"capture": self.server.state.record_raw_audio_capture(payload)}

    def _write_command(self, payload: dict) -> dict:
        command = self.server.state.record_command(payload)
        return {"command": command, "state": self.server.state.snapshot()}

    _WRITES = {
        "/api/phone-heartbeat": _write_heartbeat,
        "/api/phone-raw-audio": _write_raw_audio,
        "/api/command": _write_command,
    }

    # The stream of state changes

    def _stream_state(self) -> None:
        """Server-sent events stream of state snapshots, pushed on every revision change."""
        try:
            self._send_stream_headers()
        except (BrokenPipeError, ConnectionResetError):
            return
        handler_ref = weakref.ref(self)
        state = self.server.state
        state.register_subscriber(handler_ref)
        try:
            self._push_snapshots(state)
        finally:
            state.unregister_subscriber(handler_ref)

    def _send_stream_headers(self) -> None:
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache, no-transform")
        self.send_header("Connection", "keep-alive")
        self.send_header("Transfer-Encoding", "chunked")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()

    def _push_snapshots(self, state) -> None:
        last_revision = -1
        while True:
            snapshot = state.snapshot()
            if snapshot["revision"] != last_revision:
                last_revision = snapshot["revision"]
                payload = json.dumps(snapshot).encode("utf-8")  # one line: each line of an event needs its own "data:"
                if not self._write_event(b"event: snapshot\ndata: " + payload + b"\n\n"):
                    return
            with state.lock:
                state.condition.wait(timeout=15.0)
            if self.wfile.closed:
                return

    def _write_event(self, event: bytes) -> bool:
        # HTTP/1.1 chunked transfer encoding: hex size, CRLF, body, CRLF.
        try:
            self.wfile.write(f"{len(event):x}\r\n".encode("ascii") + event + b"\r\n")
            self.wfile.flush()
        except (ValueError, OSError):
            return False
        return True

    # Plumbing

    def _send_artifact(self, filename: str) -> None:
        file_path = self.server.state.run_dir / filename
        if not file_path.exists():
            self.send_error(HTTPStatus.NOT_FOUND, "artifact not found")
            return
        mime_type, _ = mimetypes.guess_type(str(file_path))
        data = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Content-Type", mime_type or "application/octet-stream")
        self.end_headers()
        self.wfile.write(data)

    def _send_json(self, status: int, payload: dict[str, object]) -> None:
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict[str, object]:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(raw.decode("utf-8"))
