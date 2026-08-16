import json

import numpy as np
import pytest
import soundfile as sf

from audio_variation_baker.variation_engine.editing import apply_editor_state, path_to_gradio_url


def test_apply_editor_state_applies_linear_volume_envelope(tmp_path):
    source_path = tmp_path / "source.wav"
    sf.write(source_path, np.ones(100, dtype=np.float32), 100)

    output_path, state = apply_editor_state(
        source_path=str(source_path),
        source_name="source",
        editor_state_json=json.dumps({
            "trim_start": 0,
            "trim_end": 1,
            "volume_start": 0,
            "volume_end": 2,
        }),
        output_dir=str(tmp_path / "output"),
        target_sample_rate=100,
    )

    rendered, _ = sf.read(output_path)
    assert rendered[0] == 0
    assert rendered[-1] == pytest.approx(1, abs=1e-4)
    assert rendered[50] == pytest.approx(1, abs=1e-4)
    assert state["volume_start"] == 0
    assert state["volume_end"] == 2


def test_apply_editor_state_changes_clip_speed(tmp_path):
    source_path = tmp_path / "source.wav"
    sf.write(source_path, np.ones(100, dtype=np.float32), 100)

    output_path, state = apply_editor_state(
        source_path=str(source_path),
        source_name="source",
        editor_state_json=json.dumps({"speed": 2.0}),
        output_dir=str(tmp_path / "output"),
        target_sample_rate=100,
    )

    rendered, _ = sf.read(output_path)
    assert len(rendered) < 100
    assert state["speed"] == 2.0


def test_apply_editor_state_supports_middle_volume_points(tmp_path):
    source_path = tmp_path / "source.wav"
    sf.write(source_path, np.ones(100, dtype=np.float32), 100)

    output_path, state = apply_editor_state(
        source_path=str(source_path),
        source_name="source",
        editor_state_json=json.dumps({
            "volume_points": [
                {"time": 0.0, "volume": 1.0},
                {"time": 0.5, "volume": 0.0},
                {"time": 1.0, "volume": 2.0},
            ],
        }),
        output_dir=str(tmp_path / "output"),
        target_sample_rate=100,
    )

    rendered, _ = sf.read(output_path)
    assert rendered[0] == pytest.approx(1, abs=1e-4)
    assert rendered[50] == pytest.approx(0, abs=1e-4)
    assert state["volume_points"][1]["volume"] == 0


def test_path_to_gradio_url_can_invalidate_cached_audio(tmp_path):
    source = tmp_path / "source.wav"
    source.write_bytes(b"audio")

    url = path_to_gradio_url(str(source), cache_bust=True)

    assert url.startswith(f"/gradio_api/file={str(source).replace(' ', '%20')}")
    assert "?v=" in url
