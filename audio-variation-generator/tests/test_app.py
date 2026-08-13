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
