import os
import numpy as np
import io
import soundfile as sf
import pytest
from unittest.mock import MagicMock, patch
from audio_variation_baker.variation_engine.remote_gen import generate_remote_sfx

def test_generate_remote_sfx_mock(mocker):
    # Mock ElevenLabs client
    mock_client_class = mocker.patch("audio_variation_baker.variation_engine.remote_gen.ElevenLabs")
    mock_client = mock_client_class.return_value

    # Create dummy audio data to be returned by the iterator
    sr = 44100
    duration = 0.1
    t = np.linspace(0, duration, int(sr * duration))
    data = 0.5 * np.sin(2 * np.pi * 440 * t).astype(np.float32)

    buffer = io.BytesIO()
    sf.write(buffer, data, sr, format='WAV')
    audio_bytes = buffer.getvalue()

    # Setup the mock to return an iterator of bytes
    mock_client.text_to_sound_effects.convert.return_value = iter([audio_bytes])

    # Set environment variable
    mocker.patch.dict(os.environ, {"ELEVENLABS_API_KEY": "test-key"})

    # Call the function
    result_data, result_sr = generate_remote_sfx(
        prompt="test prompt",
        duration_seconds=1.0,
        prompt_influence=0.5
    )

    # Verify results
    assert result_sr == sr
    assert len(result_data) == len(data)
    np.testing.assert_allclose(result_data, data, atol=1e-4)

    # Verify API called correctly
    mock_client.text_to_sound_effects.convert.assert_called_once_with(
        text="test prompt",
        duration_seconds=1.0,
        prompt_influence=0.5
    )

def test_generate_remote_sfx_no_api_key(mocker):
    mocker.patch.dict(os.environ, {}, clear=True)
    with pytest.raises(ValueError, match="ELEVENLABS_API_KEY"):
        generate_remote_sfx(prompt="test")
