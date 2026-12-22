"""Is the phone app up, and are its readings recent?"""

from __future__ import annotations

import time
from datetime import UTC, datetime

from noise_cancelling.phone.requests import fetch_phone_heartbeat


def wait_for_phone_app_ready(
    server_url: str,
    *,
    timeout_sec: float = 15.0,
    poll_sec: float = 0.25,
    require_fresh: bool = False,
    max_age_sec: float = 5.0,
) -> dict[str, object]:
    deadline = time.time() + float(timeout_sec)
    last_status: dict[str, object] | None = None
    while time.time() < deadline:
        status = fetch_phone_heartbeat(server_url, timeout_sec=min(2.0, poll_sec * 4.0))
        last_status = status
        if (
            phone_app_is_ready(status)
            and (
                not require_fresh
                or _is_fresh(status, max_age_sec)
            )
        ):
            return status
        time.sleep(poll_sec)
    raise RuntimeError(f"phone app did not become ready before timeout: {last_status}")


def phone_app_is_ready(status: dict[str, object]) -> bool:
    return (
        str(status.get("screen") or "") == "phone-noise-source"
        and str(status.get("connection_state") or "") == "connected"
        and bool(status.get("audio_primed"))
        and phone_mic_meter_is_ready(status)
    )


def phone_mic_meter_is_ready(status: dict[str, object]) -> bool:
    mic_meter = status.get("mic_meter")
    return isinstance(mic_meter, dict) and bool(mic_meter.get("ok"))


def phone_heartbeat_is_fresh(status: dict[str, object], *, max_age_sec: float = 5.0) -> bool:
    updated_utc = str(status.get("updated_utc") or "").strip()
    if not updated_utc:
        return False
    try:
        if updated_utc.endswith("Z"):
            updated_utc = updated_utc[:-1] + "+00:00"
        updated_at = datetime.fromisoformat(updated_utc)
    except ValueError:
        return False
    if updated_at.tzinfo is None:
        updated_at = updated_at.replace(tzinfo=UTC)
    age = datetime.now(UTC) - updated_at.astimezone(UTC)
    return age.total_seconds() <= float(max_age_sec)


def phone_mic_meter_is_fresh(status: dict[str, object], *, max_age_sec: float = 5.0) -> bool:
    mic_meter = status.get("mic_meter")
    if not isinstance(mic_meter, dict) or not bool(mic_meter.get("ok")):
        return False
    freshness_ok = mic_meter.get("freshness_ok")
    if freshness_ok is True:
        return freshness_ok
    stream_heartbeat = mic_meter.get("stream_heartbeat")
    if isinstance(stream_heartbeat, dict):
        last_buffer_age_ms = stream_heartbeat.get("last_buffer_age_ms")
        if isinstance(last_buffer_age_ms, (int, float)) and float(last_buffer_age_ms) >= 0:
            return float(last_buffer_age_ms) <= float(max_age_sec) * 1000.0
    latest_activity_ms = _phone_mic_meter_latest_activity_ms(mic_meter)
    if latest_activity_ms is not None:
        age_ms = (time.time() * 1000.0) - latest_activity_ms
        return age_ms <= float(max_age_sec) * 1000.0
    if isinstance(freshness_ok, bool):
        return freshness_ok
    return False


def _phone_mic_meter_latest_activity_ms(mic_meter: dict[str, object]) -> float | None:
    candidates: list[float] = []

    def add(value: object) -> None:
        if isinstance(value, (int, float)):
            numeric = float(value)
            if numeric > 0:
                candidates.append(numeric)

    add(mic_meter.get("updated_at_ms"))
    stream_heartbeat = mic_meter.get("stream_heartbeat")
    if isinstance(stream_heartbeat, dict):
        add(stream_heartbeat.get("last_buffer_at_ms"))
    low_frequency = mic_meter.get("low_frequency_telemetry")
    if isinstance(low_frequency, dict):
        add(low_frequency.get("updated_at_ms"))
    target_tone = mic_meter.get("target_tone_telemetry")
    if isinstance(target_tone, dict):
        add(target_tone.get("updated_at_ms"))
    if not candidates:
        return None
    return max(candidates)


def _is_fresh(status: dict[str, object], max_age_sec: float) -> bool:
    """Both the heartbeat and the microphone reading are recent."""
    return (phone_heartbeat_is_fresh(status, max_age_sec=max_age_sec)
            and phone_mic_meter_is_fresh(status, max_age_sec=max_age_sec))
