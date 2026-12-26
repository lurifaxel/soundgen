"""What the server remembers, and writes into its run folder."""

from __future__ import annotations

import json
import threading
import weakref
from pathlib import Path

from noise_cancelling.phone.files import utc_timestamp, write_json
from noise_cancelling.phone.server.feed import AudioFeed
from noise_cancelling.phone.server.incoming import phone_status, save_raw_audio, unknown_phone_status
from noise_cancelling.phone.server.requested import build_command


class PhoneNoiseLabState:
    """Shared by all requests: the current command, the phone's status, and the run folder."""

    def __init__(self, run_dir: Path, base_url: str, sample_rate: int) -> None:
        self.run_dir = run_dir
        self.base_url = base_url
        self.sample_rate = int(sample_rate)
        self.lock = threading.RLock()
        self.feed = AudioFeed()
        self.revision = 0
        self.command_count = 0
        self.phone_client_status: dict[str, object] = unknown_phone_status()
        self.current_command: dict[str, object] = {
            "command_id": "idle",
            "kind": "idle",
            "created_utc": utc_timestamp(),
        }
        self.command_log_path = self.run_dir / "phone_command_log.jsonl"
        self.state_path = self.run_dir / "server_state.json"
        self.condition = threading.Condition(self.lock)
        self.subscribers: list[weakref.ref] = []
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
                "run_dir_path": str(self.run_dir.resolve()),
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

    def register_subscriber(self, handler_ref: weakref.ref) -> None:
        with self.lock:
            self.subscribers.append(handler_ref)

    def unregister_subscriber(self, handler_ref: weakref.ref) -> None:
        with self.lock:
            try:
                self.subscribers.remove(handler_ref)
            except ValueError:
                pass

    def record_command(self, payload: dict[str, object]) -> dict[str, object]:
        command = build_command(payload, run_dir=self.run_dir, base_url=self.base_url, sample_rate=self.sample_rate)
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
        status = phone_status(payload)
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
        with open(self.command_log_path, encoding="utf-8") as f:
            for line in f:
                raw = line.strip()
                if not raw:
                    continue
                entries.append(json.loads(raw))
        return entries

    def record_raw_audio_capture(self, payload: dict[str, object]) -> dict[str, object]:
        metadata, wav_path, meta_path = save_raw_audio(self.run_dir, payload, self.sample_rate)
        with self.lock:
            self.append_log({"revision": int(self.revision), "created_utc": utc_timestamp(),
                             "raw_audio_capture": metadata})
            self.write_state()
        self._notify_subscribers()
        return {**metadata, "wav_path": str(wav_path), "metadata_path": str(meta_path)}
