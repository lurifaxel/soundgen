"""Talk to the phone server over HTTP."""

from __future__ import annotations

import json
import urllib.request


def post_phone_command(server_url: str, payload: dict[str, object], timeout_sec: float = 10.0) -> dict[str, object]:
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        f"{server_url.rstrip('/')}/api/command",
        data=data,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout_sec) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_phone_heartbeat(server_url: str, timeout_sec: float = 1.0) -> dict[str, object]:
    with urllib.request.urlopen(f"{server_url.rstrip('/')}/api/phone-heartbeat", timeout=timeout_sec) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not payload.get("ok"):
        raise RuntimeError(f"phone heartbeat was not ok: {payload}")
    status = payload.get("status")
    if not isinstance(status, dict):
        raise RuntimeError(f"unexpected phone heartbeat payload: {payload!r}")
    return status
