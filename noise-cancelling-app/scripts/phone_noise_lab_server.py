#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import mimetypes
import threading
import sys
import weakref
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.phone_noise_lab import (
    build_mic_meter_command,
    build_phone_tone_command,
    build_media_volume_command,
    build_stop_command,
    guess_public_base_url,
    utc_timestamp,
    write_json,
)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run the local Mac phone-noise control server")
    p.add_argument("--run-dir", default="runs/phone_noise_lab")
    p.add_argument("--host", default="0.0.0.0")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument(
        "--public-base-url",
        default=None,
        help="base URL advertised to the phone app, e.g. http://192.168.1.42:8765",
    )
    p.add_argument("--sample-rate", type=int, default=48000)
    return p.parse_args()


class PhoneNoiseLabState:
    def __init__(self, run_dir: Path, base_url: str, sample_rate: int) -> None:
        self.run_dir = run_dir
        self.base_url = base_url
        self.sample_rate = int(sample_rate)
        self.lock = threading.RLock()
        self.revision = 0
        self.command_count = 0
        self.phone_client_status: dict[str, object] = {
            "screen": "unknown",
            "connection_state": "unknown",
            "audio_primed": False,
            "playing": False,
            "media_volume": {
                "ok": False,
                "detail": "unknown",
                "stream": "STREAM_MUSIC",
                "requested_steps_from_min": 0,
                "min_volume": None,
                "max_volume": None,
                "initial_volume": None,
                "target_volume": None,
                "final_volume": None,
                "settle_ms": None,
                "method": None,
                "method_detail": None,
                "command_id": None,
            },
            "mic_meter": {
                "ok": False,
                "rms_dbfs": -120.0,
                "peak_dbfs": -120.0,
                "sample_rate": None,
                "is_streaming": False,
                "detail": "unknown",
            },
            "server_url": None,
            "revision": None,
            "updated_utc": None,
        }
        self.current_command: dict[str, object] = {
            "command_id": "idle",
            "kind": "idle",
            "created_utc": utc_timestamp(),
        }
        self.command_log_path = self.run_dir / "phone_command_log.jsonl"
        self.state_path = self.run_dir / "server_state.json"
        self.condition = threading.Condition(self.lock)
        self.subscribers: list[weakref.ref[PhoneNoiseLabHandler]] = []
        self.write_state()

    def write_state(self) -> None:
        payload = self.snapshot()
        write_json(self.state_path, payload)

    def snapshot(self) -> dict[str, object]:
        with self.lock:
            return {
                "revision": int(self.revision),
                "command_count": int(self.command_count),
                "base_url": self.base_url,
                "run_dir": self.run_dir.name,
                "run_dir_path": str(self.run_dir),
                "sample_rate": int(self.sample_rate),
                "current_command": self.current_command,
                "phone_client_status": self.phone_client_status,
                "command_log_file": self.command_log_path.name,
            }

    def append_log(self, entry: dict[str, object]) -> None:
        with open(self.command_log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")

    def _notify_subscribers(self) -> None:
        """Wake up any handlers blocked in the SSE stream loop."""
        with self.lock:
            self.condition.notify_all()

    def register_subscriber(self, handler_ref: "weakref.ref[PhoneNoiseLabHandler]") -> None:
        with self.lock:
            self.subscribers.append(handler_ref)

    def unregister_subscriber(self, handler_ref: "weakref.ref[PhoneNoiseLabHandler]") -> None:
        with self.lock:
            try:
                self.subscribers.remove(handler_ref)
            except ValueError:
                pass

    def record_command(self, payload: dict[str, object]) -> dict[str, object]:
        kind = str(payload.get("kind", "")).strip().lower()
        if kind == "play_tone":
            command = build_phone_tone_command(
                self.run_dir,
                base_url=self.base_url,
                frequency_hz=float(payload.get("frequency_hz", 120.0)),
                amplitude=float(payload.get("amplitude", 0.2)),
                duration_sec=float(payload.get("duration_sec", 6.0)),
                sample_rate=int(payload.get("sample_rate", self.sample_rate)),
                command_id=str(payload.get("command_id") or ""),
            )
        elif kind == "stop":
            command = build_stop_command()
        elif kind == "enable_mic_meter":
            command = build_mic_meter_command(
                True,
                mic_config=payload.get("mic_config") if isinstance(payload.get("mic_config"), dict) else None,
                raw_capture=payload.get("raw_capture") if isinstance(payload.get("raw_capture"), dict) else None,
                target_tone_frequency_hz=payload.get("target_tone_frequency_hz"),
                target_tone_frequencies_hz=payload.get("target_tone_frequencies_hz"),
            )
        elif kind == "disable_mic_meter":
            command = build_mic_meter_command(False)
        elif kind == "set_media_volume_steps_from_min":
            command = build_media_volume_command(
                int(payload.get("steps_from_min", 0)),
                settle_ms=int(payload.get("settle_ms", 100)),
                command_id=str(payload.get("command_id") or ""),
            )
        else:
            raise ValueError(f"unsupported command kind: {kind!r}")

        with self.lock:
            self.revision += 1
            self.command_count += 1
            self.current_command = command
            entry = {
                "revision": int(self.revision),
                "created_utc": utc_timestamp(),
                "command": command,
            }
            self.append_log(entry)
            self.write_state()
        self._notify_subscribers()
        return command

    def update_phone_client_status(self, payload: dict[str, object]) -> dict[str, object]:
        status = {
            "app_marker": str(payload.get("app_marker", "") or ""),
            "pcm_mic_js_marker": str(payload.get("pcm_mic_js_marker", "") or ""),
            "pcm_mic_native_marker": str(payload.get("pcm_mic_native_marker", "") or ""),
            "pcm_mic_runtime": payload.get("pcm_mic_runtime") if isinstance(payload.get("pcm_mic_runtime"), dict) else {},
            "screen": str(payload.get("screen", "unknown") or "unknown"),
            "connection_state": str(payload.get("connection_state", "unknown") or "unknown"),
            "audio_primed": bool(payload.get("audio_primed", False)),
            "playing": bool(payload.get("playing", False)),
            "media_volume": payload.get("media_volume") if isinstance(payload.get("media_volume"), dict) else {},
            "current_command_kind": str(payload.get("current_command_kind", "unknown") or "unknown"),
            "mic_meter": payload.get("mic_meter") if isinstance(payload.get("mic_meter"), dict) else {},
            "server_url": str(payload.get("server_url", "") or ""),
            "revision": payload.get("revision"),
            "updated_utc": utc_timestamp(),
        }
        with self.lock:
            self.revision += 1
            status["revision"] = int(self.revision)
            self.phone_client_status = status
            self.write_state()
        self._notify_subscribers()
        return status

    def read_phone_client_status(self) -> dict[str, object]:
        with self.lock:
            return dict(self.phone_client_status)

    def read_command_log(self) -> list[dict[str, object]]:
        if not self.command_log_path.exists():
            return []
        entries: list[dict[str, object]] = []
        with open(self.command_log_path, "r", encoding="utf-8") as f:
            for line in f:
                raw = line.strip()
                if not raw:
                    continue
                entries.append(json.loads(raw))
        return entries

    def record_raw_audio_capture(self, payload: dict[str, object]) -> dict[str, object]:
        capture_id = str(payload.get("capture_id", "") or "").strip()
        if not capture_id:
            raise ValueError("capture_id is required")
        label = str(payload.get("label", "") or "raw_capture").strip()
        sample_rate = int(payload.get("sample_rate", self.sample_rate))
        samples = payload.get("samples")
        if not isinstance(samples, list) or not samples:
            raise ValueError("samples must be a non-empty list")
        frames = np.asarray([float(sample) for sample in samples], dtype=np.float32)
        capture_dir = self.run_dir / "phone_raw_audio"
        capture_dir.mkdir(parents=True, exist_ok=True)
        safe_label = "".join(ch if ch.isalnum() or ch in {"-", "_"} else "_" for ch in label)[:48] or "raw_capture"
        wav_path = capture_dir / f"{capture_id}_{safe_label}.wav"
        meta_path = capture_dir / f"{capture_id}_{safe_label}.json"
        wavfile.write(wav_path, sample_rate, frames.astype(np.float32))
        metadata = {
            "capture_id": capture_id,
            "label": label,
            "sample_rate": sample_rate,
            "sample_count": int(frames.size),
            "duration_sec": float(frames.size / max(sample_rate, 1)),
            "artifact": wav_path.name,
            "created_utc": utc_timestamp(),
        }
        meta_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
        with self.lock:
            self.append_log(
                {
                    "revision": int(self.revision),
                    "created_utc": utc_timestamp(),
                    "raw_audio_capture": metadata,
                }
            )
            self.write_state()
        self._notify_subscribers()
        return {
            **metadata,
            "wav_path": str(wav_path),
            "metadata_path": str(meta_path),
        }


class PhoneNoiseLabServer(ThreadingHTTPServer):
    tone_bank: dict[str, object] | None = None  # the phone's latest cancellation reading

    def __init__(self, address: tuple[str, int], handler, state: PhoneNoiseLabState) -> None:
        super().__init__(address, handler)
        self.state = state


class PhoneNoiseLabHandler(BaseHTTPRequestHandler):
    server: PhoneNoiseLabServer
    # HTTP/1.1 is required for chunked transfer encoding, which SSE relies on.
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        print(f"[phone-noise-lab] {self.address_string()} - {format % args}")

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

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/api/health":
            self._send_json(HTTPStatus.OK, {"status": "ok", "server_time_utc": utc_timestamp()})
            return
        if parsed.path == "/api/state":
            self._send_json(HTTPStatus.OK, self.server.state.snapshot())
            return
        if parsed.path == "/api/state-stream":
            self._stream_state()
            return
        if parsed.path == "/api/tone-bank":
            self._send_json(HTTPStatus.OK, {"ok": True, "telemetry": self.server.tone_bank})
            return
        if parsed.path == "/api/phone-heartbeat":
            self._send_json(HTTPStatus.OK, {"ok": True, "status": self.server.state.read_phone_client_status()})
            return
        if parsed.path == "/api/command-log":
            self._send_json(
                HTTPStatus.OK,
                {
                    "entries": self.server.state.read_command_log(),
                    "count": int(self.server.state.command_count),
                },
            )
            return
        if parsed.path.startswith("/artifacts/"):
            filename = Path(parsed.path.removeprefix("/artifacts/")).name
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
            return
        self.send_error(HTTPStatus.NOT_FOUND, "unknown endpoint")

    @staticmethod
    def _chunked(body: bytes) -> bytes:
        # HTTP/1.1 chunked transfer encoding: hex-size CRLF body CRLF, terminated by a zero-size chunk.
        return f"{len(body):x}\r\n".encode("ascii") + body + b"\r\n"

    def _stream_state(self) -> None:
        """Server-sent events stream of state snapshots, pushed on every revision change."""
        try:
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache, no-transform")
            self.send_header("Connection", "keep-alive")
            self.send_header("Transfer-Encoding", "chunked")
            self.send_header("X-Accel-Buffering", "no")
            self.end_headers()
        except (BrokenPipeError, ConnectionResetError):
            return
        handler_ref = weakref.ref(self)
        state = self.server.state
        state.register_subscriber(handler_ref)
        last_revision = -1
        try:
            while True:
                snapshot = state.snapshot()
                if snapshot["revision"] != last_revision:
                    last_revision = snapshot["revision"]
                    payload = json.dumps(snapshot, indent=2).encode("utf-8")
                    event = b"event: snapshot\ndata: " + payload + b"\n\n"
                    try:
                        self.wfile.write(self._chunked(event))
                        self.wfile.flush()
                    except (BrokenPipeError, ConnectionResetError, ValueError, OSError):
                        return
                with state.lock:
                    state.condition.wait(timeout=15.0)
                if self.wfile.closed:
                    return
        finally:
            state.unregister_subscriber(handler_ref)

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path != "/api/command":
            if parsed.path not in {"/api/phone-heartbeat", "/api/tone-bank"}:
                if parsed.path != "/api/phone-raw-audio":
                    self.send_error(HTTPStatus.NOT_FOUND, "unknown endpoint")
                    return
        if parsed.path == "/api/tone-bank":
            # Kept in memory only: it arrives ten times a second.
            self.server.tone_bank = self._read_json()
            self._send_json(HTTPStatus.OK, {"ok": True})
            return
        if parsed.path == "/api/phone-heartbeat":
            payload = self._read_json()
            try:
                status = self.server.state.update_phone_client_status(payload)
            except Exception as exc:  # pragma: no cover - defensive HTTP path
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc)})
                return
            self._send_json(HTTPStatus.OK, {"ok": True, "status": status})
            return
        if parsed.path == "/api/phone-raw-audio":
            payload = self._read_json()
            try:
                capture = self.server.state.record_raw_audio_capture(payload)
            except Exception as exc:  # pragma: no cover - defensive HTTP path
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc)})
                return
            self._send_json(HTTPStatus.OK, {"ok": True, "capture": capture})
            return
        payload = self._read_json()
        try:
            command = self.server.state.record_command(payload)
        except Exception as exc:  # pragma: no cover - defensive HTTP path
            self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc)})
            return
        self._send_json(
            HTTPStatus.OK,
            {
                "ok": True,
                "command": command,
                "state": self.server.state.snapshot(),
            },
        )


def main() -> int:
    args = parse_args()
    run_dir = Path(args.run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    base_url = args.public_base_url or guess_public_base_url(args.port, args.host)
    state = PhoneNoiseLabState(run_dir, base_url, args.sample_rate)
    server = PhoneNoiseLabServer((args.host, args.port), PhoneNoiseLabHandler, state)
    print(f"phone noise lab server listening on {base_url}")
    print(f"artifacts: {run_dir}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
