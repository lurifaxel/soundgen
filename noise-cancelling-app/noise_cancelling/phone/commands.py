"""The commands the server sends the phone. See protocol/phone_control.schema.json."""

from __future__ import annotations

import time
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path

from noise_cancelling.phone.files import utc_timestamp
from noise_cancelling.phone.tone_asset import write_tone_asset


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
        "target_tone_frequency_hz": _number_or_none(target_tone_frequency_hz),
        "target_tone_frequencies_hz": [float(f) for f in target_tone_frequencies_hz or []],
        "created_utc": utc_timestamp(),
    }


def build_stop_command() -> dict[str, object]:
    return {
        "command_id": make_command_id("stop"),
        "kind": "stop",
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


def make_command_id(prefix: str = "cmd") -> str:
    stamp = time.strftime("%Y%m%d-%H%M%S", time.gmtime())
    return f"{prefix}_{stamp}_{uuid.uuid4().hex[:8]}"


def _number_or_none(value: object) -> float | None:
    return float(value) if isinstance(value, (int, float)) else None
