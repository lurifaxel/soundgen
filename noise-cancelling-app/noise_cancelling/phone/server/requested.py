"""Turn a request for a command into the command the phone receives."""

from __future__ import annotations

from pathlib import Path

from noise_cancelling.phone.commands import (
    build_media_volume_command,
    build_mic_meter_command,
    build_phone_tone_command,
    build_stop_command,
)


def build_command(payload: dict, *, run_dir: Path, base_url: str, sample_rate: int) -> dict[str, object]:
    kind = str(payload.get("kind", "")).strip().lower()
    if kind == "play_tone":
        return _play_tone(payload, run_dir, base_url, sample_rate)
    if kind == "stop":
        return build_stop_command()
    if kind == "enable_mic_meter":
        return _enable_mic_meter(payload)
    if kind == "disable_mic_meter":
        return build_mic_meter_command(False)
    if kind == "set_media_volume_steps_from_min":
        return build_media_volume_command(
            int(payload.get("steps_from_min", 0)),
            settle_ms=int(payload.get("settle_ms", 100)),
            command_id=str(payload.get("command_id") or ""),
        )
    raise ValueError(f"unsupported command kind: {kind!r}")


def _play_tone(payload: dict, run_dir: Path, base_url: str, sample_rate: int) -> dict[str, object]:
    return build_phone_tone_command(
        run_dir,
        base_url=base_url,
        frequency_hz=float(payload.get("frequency_hz", 120.0)),
        amplitude=float(payload.get("amplitude", 0.2)),
        duration_sec=float(payload.get("duration_sec", 6.0)),
        sample_rate=int(payload.get("sample_rate", sample_rate)),
        command_id=str(payload.get("command_id") or ""),
    )


def _enable_mic_meter(payload: dict) -> dict[str, object]:
    mic_config, raw_capture = payload.get("mic_config"), payload.get("raw_capture")
    return build_mic_meter_command(
        True,
        mic_config=mic_config if isinstance(mic_config, dict) else None,
        raw_capture=raw_capture if isinstance(raw_capture, dict) else None,
        target_tone_frequency_hz=payload.get("target_tone_frequency_hz"),
        target_tone_frequencies_hz=payload.get("target_tone_frequencies_hz"),
    )
