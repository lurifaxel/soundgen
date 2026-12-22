"""Tidy up what the phone sends, and save its recordings."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from noise_cancelling.phone.files import utc_timestamp


def save_raw_audio(run_dir: Path, payload: dict, default_sample_rate: int) -> tuple[dict, Path, Path]:
    """Write one recording as a WAV file and a JSON file describing it."""
    capture_id = str(payload.get("capture_id", "") or "").strip()
    if not capture_id:
        raise ValueError("capture_id is required")
    label = str(payload.get("label", "") or "raw_capture").strip()
    sample_rate = int(payload.get("sample_rate", default_sample_rate))
    samples = payload.get("samples")
    if not isinstance(samples, list) or not samples:
        raise ValueError("samples must be a non-empty list")
    frames = np.asarray([float(sample) for sample in samples], dtype=np.float32)
    capture_dir = run_dir / "phone_raw_audio"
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
    return metadata, wav_path, meta_path


def phone_status(payload: dict) -> dict[str, object]:
    """The phone's heartbeat, with every field present and of the right type."""
    return {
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


def unknown_phone_status() -> dict[str, object]:
    """Before the first heartbeat."""
    return {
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
