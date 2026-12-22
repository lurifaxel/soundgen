"""Settings changed on the phone through the server."""

from __future__ import annotations

import time
from typing import Any

from noise_cancelling.phone.commands import build_media_volume_command, build_mic_meter_command
from noise_cancelling.phone.requests import fetch_phone_heartbeat, post_phone_command


def ensure_phone_mic_meter(server_url: str, enabled: bool = True) -> dict[str, Any]:
    try:
        response = post_phone_command(server_url, build_mic_meter_command(enabled))
    except Exception as exc:  # pragma: no cover - defensive setup path
        return {"ok": False, "detail": str(exc), "enabled": bool(enabled)}
    return {"ok": True, "detail": "mic meter command sent", "response": response}


def set_phone_media_volume(server_url: str, *, steps_from_min: int, settle_ms: int = 100,
                           timeout_sec: float = 10.0, poll_sec: float = 0.25) -> dict[str, Any]:
    """Set the phone's media volume, and wait for the phone to confirm it."""
    command = build_media_volume_command(steps_from_min, settle_ms=settle_ms)
    response = post_phone_command(server_url, command)
    deadline = time.time() + float(timeout_sec)
    last_status: dict[str, Any] | None = None
    while time.time() < deadline:
        heartbeat = fetch_phone_heartbeat(server_url, timeout_sec=min(2.0, max(0.5, float(poll_sec) * 2.0)))
        media_volume = heartbeat.get("media_volume")
        if isinstance(media_volume, dict):
            last_status = media_volume
            if media_volume.get("command_id") == command["command_id"]:
                return {"ok": bool(media_volume.get("ok")), "detail": media_volume.get("detail"),
                        "command": command, "response": response, "heartbeat": heartbeat,
                        "media_volume": media_volume}
        time.sleep(float(poll_sec))
    return {"ok": False, "detail": "timed out waiting for phone to confirm media volume",
            "command": command, "response": response, "media_volume": last_status}
