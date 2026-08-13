from audio_variation_baker.editor_assets import EDITOR_HEAD


def test_editor_playback_does_not_mute_media_element() -> None:
    assert "audio.volume = 0" not in EDITOR_HEAD
    assert "await ensurePlaybackGraph()" in EDITOR_HEAD
    assert "createMediaElementSource(audioElement())" in EDITOR_HEAD
    assert "playbackState: () =>" in EDITOR_HEAD
