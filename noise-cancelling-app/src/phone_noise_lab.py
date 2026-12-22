from __future__ import annotations

import json
import socket
import time
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
import urllib.request

import numpy as np
from scipy.io import wavfile

@dataclass
class PhoneToneCommand:
    command_id: str
    kind: str
    frequency_hz: float
    amplitude: float
    duration_sec: float
    sample_rate: int
    audio_file: str
    audio_url: str
    created_utc: str


def utc_timestamp() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def resolve_sounddevice_output_device_spec(device_spec: int | str, *, role: str) -> tuple[int, str]:
    """Resolve a sounddevice output device from an index or device name.

    The lookup prefers an exact case-insensitive name match, then a substring
    match, then a numeric index if the spec parses as one.
    """

    try:
        import sounddevice as sd
    except Exception as exc:  # pragma: no cover - environment/bootstrap failure
        raise RuntimeError(f"sounddevice is required to resolve {role} output device") from exc

    if isinstance(device_spec, int):
        device = sd.query_devices(int(device_spec))
        if int(device.get("max_output_channels", 0) or 0) <= 0:
            raise RuntimeError(f"{role} output device {device_spec} does not provide output channels")
        return int(device_spec), str(device.get("name") or f"device {device_spec}")

    spec = str(device_spec).strip()
    if not spec:
        raise RuntimeError(f"{role} output device spec is empty")

    if spec.isdigit() or (spec.startswith("-") and spec[1:].isdigit()):
        index = int(spec)
        device = sd.query_devices(index)
        if int(device.get("max_output_channels", 0) or 0) <= 0:
            raise RuntimeError(f"{role} output device {device_spec} does not provide output channels")
        return index, str(device.get("name") or f"device {index}")

    try:
        devices = sd.query_devices()
    except Exception as exc:  # pragma: no cover - environment/bootstrap failure
        raise RuntimeError(f"cannot list sound devices to resolve {role} output device {device_spec!r}") from exc

    spec_lower = spec.lower()
    fallback: tuple[int, str] | None = None
    for index, device in enumerate(devices):
        if int(device.get("max_output_channels", 0) or 0) <= 0:
            continue
        name = str(device.get("name") or "")
        name_lower = name.lower()
        if fallback is None:
            fallback = (index, name)
        if name_lower == spec_lower:
            return index, name
    for index, device in enumerate(devices):
        if int(device.get("max_output_channels", 0) or 0) <= 0:
            continue
        name = str(device.get("name") or "")
        if spec_lower in name.lower():
            return index, name
    if fallback is not None:
        raise RuntimeError(
            f"could not resolve {role} output device {device_spec!r}; available output devices were queried but no exact or substring match was found"
        )
    raise RuntimeError(f"could not resolve {role} output device {device_spec!r}; no output-capable devices were available")


def make_command_id(prefix: str = "cmd") -> str:
    stamp = time.strftime("%Y%m%d-%H%M%S", time.gmtime())
    return f"{prefix}_{stamp}_{uuid.uuid4().hex[:8]}"


def guess_local_ip() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return str(sock.getsockname()[0])
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def guess_public_base_url(port: int, host: str | None = None) -> str:
    ip = host if host and host not in {"0.0.0.0", "::"} else guess_local_ip()
    return f"http://{ip}:{int(port)}"


def generate_tone_wave(
    sample_rate: int,
    frequency_hz: float,
    amplitude: float,
    duration_sec: float,
    *,
    fade_sec: float = 0.01,
) -> np.ndarray:
    n = max(1, int(round(float(duration_sec) * float(sample_rate))))
    t = np.arange(n, dtype=np.float64) / float(sample_rate)
    wave = np.sin(2.0 * np.pi * float(frequency_hz) * t)
    fade_n = min(max(1, int(round(float(fade_sec) * float(sample_rate)))), max(1, n // 2))
    envelope = np.ones(n, dtype=np.float64)
    ramp = np.linspace(0.0, 1.0, fade_n, dtype=np.float64)
    envelope[:fade_n] = ramp
    envelope[-fade_n:] = ramp[::-1]
    wave *= envelope
    peak = float(np.max(np.abs(wave)))
    if peak > 1e-12:
        wave /= peak
    wave *= float(np.clip(amplitude, 0.0, 1.0))
    return wave.astype(np.float32)


def write_tone_asset(
    path: Path,
    sample_rate: int,
    frequency_hz: float,
    amplitude: float,
    duration_sec: float,
) -> Path:
    wave = generate_tone_wave(sample_rate, frequency_hz, amplitude, duration_sec)
    pcm16 = np.asarray(np.round(np.clip(wave, -1.0, 1.0) * 32767.0), dtype=np.int16)
    wavfile.write(path, int(sample_rate), pcm16)
    return path


def build_phone_tone_command(
    run_dir: Path,
    *,
    base_url: str,
    frequency_hz: float,
    amplitude: float,
    duration_sec: float,
    sample_rate: int,
    command_id: str | None = None,
) -> dict[str, object]:
    command_id = command_id or make_command_id("tone")
    audio_file = f"{command_id}.wav"
    audio_path = run_dir / audio_file
    write_tone_asset(audio_path, sample_rate, frequency_hz, amplitude, duration_sec)
    created_utc = utc_timestamp()
    payload = PhoneToneCommand(
        command_id=command_id,
        kind="play_tone",
        frequency_hz=float(frequency_hz),
        amplitude=float(amplitude),
        duration_sec=float(duration_sec),
        sample_rate=int(sample_rate),
        audio_file=audio_file,
        audio_url=f"{base_url}/artifacts/{audio_file}",
        created_utc=created_utc,
    )
    return asdict(payload)


def build_stop_command() -> dict[str, object]:
    return {
        "command_id": make_command_id("stop"),
        "kind": "stop",
        "created_utc": utc_timestamp(),
    }


def build_mic_meter_command(
    enabled: bool,
    *,
    mic_config: dict[str, object] | None = None,
    raw_capture: dict[str, object] | None = None,
    target_tone_frequency_hz: float | None = None,
    target_tone_frequencies_hz: list[float] | None = None,
) -> dict[str, object]:
    kind = "enable_mic_meter" if enabled else "disable_mic_meter"
    return {
        "command_id": make_command_id("mic_meter"),
        "kind": kind,
        "enabled": bool(enabled),
        "mic_config": mic_config if isinstance(mic_config, dict) else None,
        "raw_capture": raw_capture if isinstance(raw_capture, dict) else None,
        "target_tone_frequency_hz": float(target_tone_frequency_hz) if isinstance(target_tone_frequency_hz, (int, float)) else None,
        "target_tone_frequencies_hz": [float(f) for f in target_tone_frequencies_hz or []],
        "created_utc": utc_timestamp(),
    }


def build_media_volume_command(
    steps_from_min: int,
    *,
    settle_ms: int = 100,
    command_id: str | None = None,
) -> dict[str, object]:
    return {
        "command_id": command_id or make_command_id("media_volume"),
        "kind": "set_media_volume_steps_from_min",
        "stream": "STREAM_MUSIC",
        "steps_from_min": int(steps_from_min),
        "settle_ms": int(settle_ms),
        "created_utc": utc_timestamp(),
    }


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


def phone_mic_meter_is_ready(status: dict[str, object]) -> bool:
    mic_meter = status.get("mic_meter")
    return isinstance(mic_meter, dict) and bool(mic_meter.get("ok"))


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


def phone_app_is_ready(status: dict[str, object]) -> bool:
    return (
        str(status.get("screen") or "") == "phone-noise-source"
        and str(status.get("connection_state") or "") == "connected"
        and bool(status.get("audio_primed"))
        and phone_mic_meter_is_ready(status)
    )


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
        updated_at = updated_at.replace(tzinfo=timezone.utc)
    age = datetime.now(timezone.utc) - updated_at.astimezone(timezone.utc)
    return age.total_seconds() <= float(max_age_sec)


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
                or (phone_heartbeat_is_fresh(status, max_age_sec=max_age_sec) and phone_mic_meter_is_fresh(status, max_age_sec=max_age_sec))
            )
        ):
            return status
        time.sleep(poll_sec)
    raise RuntimeError(f"phone app did not become ready before timeout: {last_status}")


def write_json(path: Path, payload: dict[str, object]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
