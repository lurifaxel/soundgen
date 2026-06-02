from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path
from urllib.parse import quote

import numpy as np

from audio_variation_baker.variation_engine.io import load_audio, save_audio


def path_to_gradio_url(path: str) -> str:
    return f"/gradio_api/file={quote(path)}"


def _sanitize_name(name: str | None) -> str:
    base = (name or "edited_sound").strip() or "edited_sound"
    return re.sub(r"[^A-Za-z0-9._-]+", "_", base)


def _parse_editor_state(editor_state_json: str | None, duration_seconds: float) -> dict:
    if not editor_state_json:
        return {
            "trim_start": 0.0,
            "trim_end": duration_seconds,
            "volume": 1.0,
        }

    state = json.loads(editor_state_json)
    trim_start = float(state.get("trim_start", 0.0) or 0.0)
    trim_end = float(state.get("trim_end", duration_seconds) or duration_seconds)
    volume = float(state.get("volume", 1.0) or 1.0)

    return {
        "trim_start": max(0.0, trim_start),
        "trim_end": max(0.0, trim_end),
        "volume": max(0.0, volume),
    }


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

    trimmed = np.clip(trimmed * state["volume"], -1.0, 1.0).astype(np.float32)

    out_dir = Path(output_dir or tempfile.mkdtemp(prefix="audio_var_edit_"))
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{_sanitize_name(source_name)}_edited.wav"
    save_audio(trimmed, str(out_path), sr)

    return str(out_path), {
        "trim_start": trim_start,
        "trim_end": trim_end,
        "volume": state["volume"],
        "duration_seconds": duration_seconds,
        "sample_rate": sr,
    }
