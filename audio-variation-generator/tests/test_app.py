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


def test_all_preferences_capture_excludes_api_key() -> None:
    captured = app._capture_all_preferences(
        "thruster",
        "Local Stable Audio",
        "new prompt",
        4.0,
        0.5,
        True,
        "sm-sfx",
        "wav",
        "secret",
        12,
        2.0,
        1.5,
        7,
        "speech",
        "fp32",
        "/models/stable-audio",
        "fal.ai",
        "make it heavier",
        "audio-to-audio",
        0.8,
        "lander",
        "impact",
        8,
        0.6,
        99,
    )

    assert captured["source_name"] == "thruster"
    assert captured["prompt"] == "new prompt"
    assert captured["edit_prompt"] == "make it heavier"
    assert captured["variation_seed"] == 99
    assert "api_key" not in captured


def test_all_preferences_restore_edit_and_variation_settings() -> None:
    restored = app._restore_all_preferences(
        {
            "source_name": "loony thruster",
            "prompt": "metallic thruster",
            "edit_prompt": "make it deeper",
            "edit_noise": 0.8,
            "pack_name": "lander_pack",
            "category": "impact",
            "num_outputs": 6,
            "amount": 0.7,
            "variation_seed": 123,
        }
    )

    assert restored[0]["value"] == "loony thruster"
    assert restored[2]["value"] == "metallic thruster"
    assert restored[17]["value"] == "make it deeper"
    assert restored[19]["value"] == 0.8
    assert restored[20]["value"] == "lander_pack"
    assert restored[21]["value"] == "impact"
    assert restored[22]["value"] == 6
    assert restored[23]["value"] == 0.7
    assert restored[24]["value"] == 123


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
