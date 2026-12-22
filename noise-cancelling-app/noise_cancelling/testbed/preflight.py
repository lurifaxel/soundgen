"""Check everything a run needs, and say what is wrong."""

from __future__ import annotations

import json
import urllib.request
from dataclasses import asdict, dataclass

from noise_cancelling.phone.readiness import phone_heartbeat_is_fresh, phone_mic_meter_is_fresh
from noise_cancelling.testbed.adb import adb_reverse, find_adb, read_devices, read_foreground


@dataclass
class PreflightCheck:
    name: str
    ok: bool
    detail: str


@dataclass
class PreflightResult:
    ok: bool
    checks: list[PreflightCheck]
    adb_path: str | None
    server_url: str


def run_phone_lab_preflight(*, server_url: str, adb_reverse_port: int = 8765) -> PreflightResult:
    adb = find_adb()
    checks = [PreflightCheck("adb available", adb is not None, adb or "adb not found")]
    checks += _cable_checks(adb, adb_reverse_port)
    checks += _phone_app_checks(server_url)
    return PreflightResult(ok=all(check.ok for check in checks), checks=checks, adb_path=adb, server_url=server_url)


def run_setup_preflight(server_url: str, adb_reverse_port: int = 8765) -> dict:
    """The same checks, as plain data for a setup report."""
    return asdict(run_phone_lab_preflight(server_url=server_url, adb_reverse_port=adb_reverse_port))


def ensure_adb_reverse(port: int) -> PreflightCheck:
    result = adb_reverse(port)
    return PreflightCheck("adb reverse", result["ok"], result["detail"])


def _cable_checks(adb: str | None, adb_reverse_port: int) -> list[PreflightCheck]:
    if adb is None:
        names = ("adb device", "adb reverse", "phone foreground")
        return [PreflightCheck(name, False, "adb not available") for name in names]
    return [
        PreflightCheck("adb device", *read_devices(adb)),
        ensure_adb_reverse(adb_reverse_port),
        PreflightCheck("phone foreground", *read_foreground(adb)),
    ]


def _phone_app_checks(server_url: str) -> list[PreflightCheck]:
    heartbeat_ok, detail, status = _read_phone_heartbeat(server_url)
    checks = [PreflightCheck("phone heartbeat", heartbeat_ok, detail)]
    if not (heartbeat_ok and isinstance(status, dict)):
        return checks + [PreflightCheck(name, False, detail)
                         for name in ("phone heartbeat fresh", "phone mic meter fresh")]
    for name, stale, is_fresh in (("phone heartbeat fresh", "stale heartbeat", phone_heartbeat_is_fresh),
                                  ("phone mic meter fresh", "stale mic meter", phone_mic_meter_is_fresh)):
        fresh = is_fresh(status)
        checks.append(PreflightCheck(name, fresh, detail if fresh else f"{stale}: {detail}"))
    return checks


def _read_phone_heartbeat(server_url: str) -> tuple[bool, str, dict[str, object] | None]:
    try:
        with urllib.request.urlopen(f"{server_url.rstrip('/')}/api/phone-heartbeat", timeout=2.0) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        return False, str(exc), None
    status = payload.get("status") if isinstance(payload, dict) else None
    if not isinstance(status, dict):
        return False, f"unexpected heartbeat payload: {payload!r}", None
    screen = str(status.get("screen", "") or "")
    connection_state = str(status.get("connection_state", "") or "")
    ok = screen == "phone-noise-source" and connection_state == "connected"
    detail = f"screen={screen!r}, connection_state={connection_state!r}, updated_utc={status.get('updated_utc')!r}"
    return ok, detail, status
