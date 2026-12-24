"""Choose the Mac's output and set its volume."""

from __future__ import annotations

import shutil
from typing import Any

from noise_cancelling.testbed.results import attempt, run


def route_macos_output(device_name: str = "MacBook Pro Speakers") -> dict[str, Any]:
    tool = shutil.which("SwitchAudioSource")
    if tool is None:
        return {"ok": False, "detail": "SwitchAudioSource not found"}
    switched = attempt([tool, "-s", device_name], device_name=device_name)
    if not switched["ok"]:
        return switched
    current = attempt([tool, "-c"], device_name=device_name)
    if not current["ok"]:
        return current
    return {**switched, "current_output": current["detail"]}


def get_macos_output_volume() -> dict[str, Any]:
    tool = shutil.which("osascript")
    if tool is None:
        return {"ok": False, "detail": "osascript not found"}
    try:
        result = run([tool, "-e", "output volume of (get volume settings)"])
        volume = int(float((result.stdout or result.stderr or "").strip()))
    except Exception as exc:  # pragma: no cover - defensive setup path
        return {"ok": False, "detail": str(exc)}
    return {"ok": True, "detail": "queried", "volume": volume}


def ensure_macos_output_volume(volume: int = 100) -> dict[str, Any]:
    tool = shutil.which("osascript")
    if tool is None:
        return {"ok": False, "detail": "osascript not found", "target_volume": int(volume)}
    result = attempt([tool, "-e", f"set volume output volume {int(volume)}"], target_volume=int(volume))
    if not result["ok"]:
        return result
    current = get_macos_output_volume()
    return {**result, "ok": bool(current.get("ok")), "current_volume": current.get("volume")}


def lower_output_volume(limit: int) -> None:
    """Turn the Mac down to `limit` if it is louder, and say so. It is never turned up.

    The setup leaves it at 100, which is for measuring. Cancelling that goes wrong gets loud.
    """
    before = get_macos_output_volume().get("volume")
    if before is None or before <= limit:
        return
    if ensure_macos_output_volume(limit).get("ok"):
        print(f"turned the Mac's volume down from {before} to {limit} (change with --max-volume)", flush=True)
    else:
        raise SystemExit(f"the Mac's volume is {before}: turn it down to {limit} and run again")
