from types import SimpleNamespace

from audio_variation_baker import app


def test_edit_source_uses_audio_filepath(monkeypatch, tmp_path) -> None:
    source_path = tmp_path / "source.wav"
    source_path.write_bytes(b"source")
    captured = {}

    def fake_edit(**kwargs):
        captured.update(kwargs)
        return SimpleNamespace(audio_bytes=b"edited", output_format="wav")

    monkeypatch.setattr(app, "edit_local_sfx", fake_edit)
    monkeypatch.setattr(app, "_download_path", lambda name, suffix: tmp_path / f"edited{suffix}")

    result = app.edit_source_with_provider(
        "Local Stable Audio",
        SimpleNamespace(name=str(source_path)),
        "make it deeper",
        "sm-sfx",
        0.65,
        "",
        8,
        1.0,
        1.0,
        None,
        "",
        "fp16",
        "source_sound",
    )

    assert captured["source_path"] == str(source_path)
    assert result[0] == "Created a Local Stable Audio edit for source_sound."
    assert (tmp_path / "edited.wav").read_bytes() == b"edited"


def test_generation_preferences_restore_provider_specific_defaults() -> None:
    restored = app._restore_generation_preferences(
        {
            "provider": "ElevenLabs",
            "prompt": "metallic thruster",
            "duration": 2.5,
            "model_id": "eleven_text_to_sound_v2",
        }
    )

    assert restored[0]["value"] == "ElevenLabs"
    assert restored[1]["value"] == "metallic thruster"
    assert restored[2]["value"] == 2.5
    assert restored[5]["value"] == "eleven_text_to_sound_v2"
    assert restored[8]["visible"] is False


def test_regenerating_source_returns_a_cache_busted_url(monkeypatch, tmp_path) -> None:
    output_path = tmp_path / "source.wav"

    def fake_generate(**kwargs):
        return SimpleNamespace(audio_bytes=b"new audio", output_format="wav")

    monkeypatch.setattr(app, "generate_local_sfx", fake_generate)
    monkeypatch.setattr(app, "_download_path", lambda name, suffix: output_path)

    result = app.generate_remote_source(
        "Local Stable Audio",
        "new thruster",
        0.0,
        0.3,
        False,
        "sm-sfx",
        "wav",
        "",
        "",
        8,
        1.0,
        1.0,
        None,
        "",
        "fp16",
        "source_sound",
    )

    assert result[1].startswith("/gradio_api/file=")
    assert "?v=" in result[1]
    assert result[2] == str(output_path)


def test_local_edit_reports_one_time_encoder_setup(monkeypatch, tmp_path) -> None:
    source_path = tmp_path / "source.wav"
    source_path.write_bytes(b"source")
    monkeypatch.setattr(app, "local_editing_weights_ready", lambda model, path: False)
    monkeypatch.setattr(
        app,
        "edit_source_with_provider",
        lambda *args: ("done", None, None, None, None, None, None),
    )

    updates = list(
        app.edit_source_with_progress(
            "Local Stable Audio",
            str(source_path),
            "deeper",
            "sm-sfx",
            0.65,
            "",
            8,
            1.0,
            1.0,
            None,
            "",
            "fp16",
            "source_sound",
        )
    )

    assert "215 MB" in updates[0][0]
    assert updates[-1][0] == "done"
