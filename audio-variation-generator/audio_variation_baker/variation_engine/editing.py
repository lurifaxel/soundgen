from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path
from urllib.parse import quote

import numpy as np
import librosa

from audio_variation_baker.variation_engine.io import load_audio, save_audio


def path_to_gradio_url(path: str, cache_bust: bool = False) -> str:
    """Build a Gradio file URL, optionally invalidating cached browser audio."""
    url = f"/gradio_api/file={quote(path)}"
    if cache_bust:
        try:
            url += f"?v={Path(path).stat().st_mtime_ns}"
        except OSError:
            pass
    return url


def _sanitize_name(name: str | None) -> str:
    base = (name or "edited_sound").strip() or "edited_sound"
    return re.sub(r"[^A-Za-z0-9._-]+", "_", base)


def _parse_editor_state(editor_state_json: str | None, duration_seconds: float) -> dict:
    if not editor_state_json:
        return {
            "trim_start": 0.0,
            "trim_end": duration_seconds,
            "volume_start": 1.0,
            "volume_end": 1.0,
            "volume_points": [
                {"time": 0.0, "volume": 1.0},
                {"time": duration_seconds, "volume": 1.0},
            ],
            "speed": 1.0,
        }

    state = json.loads(editor_state_json)
    trim_start = float(state.get("trim_start", 0.0) or 0.0)
    trim_end = float(state.get("trim_end", duration_seconds) or duration_seconds)
    legacy_volume = float(state.get("volume", 1.0) or 1.0)
    volume_start = float(state.get("volume_start", legacy_volume) or 0.0)
    volume_end = float(state.get("volume_end", legacy_volume) or 0.0)
    raw_points = state.get("volume_points")
    if raw_points:
        volume_points = [
            {
                "time": max(0.0, min(duration_seconds, float(point.get("time", 0.0)))),
                "volume": max(0.0, min(2.0, float(point.get("volume", 1.0)))),
            }
            for point in raw_points
            if isinstance(point, dict)
        ]
    else:
        volume_points = [
            {"time": 0.0, "volume": volume_start},
            {"time": duration_seconds, "volume": volume_end},
        ]
    volume_points.sort(key=lambda point: point["time"])
    if not volume_points:
        volume_points = [{"time": 0.0, "volume": 1.0}, {"time": duration_seconds, "volume": 1.0}]
    volume_start = volume_points[0]["volume"]
    volume_end = volume_points[-1]["volume"]
    speed = float(state.get("speed", 1.0) or 1.0)

    return {
        "trim_start": max(0.0, trim_start),
        "trim_end": max(0.0, trim_end),
        "volume_start": max(0.0, volume_start),
        "volume_end": max(0.0, volume_end),
        "volume_points": volume_points,
        "speed": max(0.25, min(4.0, speed)),
    }


def _volume_envelope(points: list[dict], sample_times: np.ndarray) -> np.ndarray:
    """Interpolate a piecewise-linear volume curve at the requested sample times."""
    point_times = np.asarray([point["time"] for point in points], dtype=np.float32)
    point_volumes = np.asarray([point["volume"] for point in points], dtype=np.float32)
    return np.interp(sample_times, point_times, point_volumes).astype(np.float32)


def apply_editor_state(
    source_path: str,
    source_name: str | None,
    editor_state_json: str | None,
    output_dir: str | None = None,
    target_sample_rate: int = 44100,
) -> tuple[str, dict]:
    data, sr = load_audio(source_path, target_sample_rate)
    duration_seconds = len(data) / sr if len(data) else 0.0
    state = _parse_editor_state(editor_state_json, duration_seconds)

    trim_start = min(state["trim_start"], duration_seconds)
    trim_end = min(max(state["trim_end"], trim_start), duration_seconds)

    start_idx = max(0, int(round(trim_start * sr)))
    end_idx = max(start_idx + 1, int(round(trim_end * sr)))
    trimmed = data[start_idx:end_idx].copy()

    if trimmed.size == 0:
        raise ValueError("The selected trim region is empty.")

    trim_times = np.arange(len(trimmed), dtype=np.float32) / sr + trim_start
    envelope = _volume_envelope(state["volume_points"], trim_times)
    trimmed = np.clip(trimmed * envelope, -1.0, 1.0).astype(np.float32)
    if state["speed"] != 1.0 and len(trimmed) > 1:
        trimmed = librosa.effects.time_stretch(trimmed, rate=state["speed"])
        trimmed = np.asarray(trimmed, dtype=np.float32)

    out_dir = Path(output_dir or tempfile.mkdtemp(prefix="audio_var_edit_"))
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{_sanitize_name(source_name)}_edited.wav"
    save_audio(trimmed, str(out_path), sr)

    return str(out_path), {
        "trim_start": trim_start,
        "trim_end": trim_end,
        "volume_start": state["volume_start"],
        "volume_end": state["volume_end"],
        "volume_points": state["volume_points"],
        "speed": state["speed"],
        "duration_seconds": duration_seconds,
        "sample_rate": sr,
    }
