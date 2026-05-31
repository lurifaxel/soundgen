import os
import numpy as np
import soundfile as sf
import pytest
from audio_variation_baker.variation_engine.io import load_audio, save_audio

def test_save_and_load_wav(tmp_path):
    # Create dummy audio
    sr = 44100
    duration = 0.1
    t = np.linspace(0, duration, int(sr * duration))
    data = 0.5 * np.sin(2 * np.pi * 440 * t).astype(np.float32)

    file_path = str(tmp_path / "test.wav")

    # Test saving
    save_audio(data, file_path, sr)
    assert os.path.exists(file_path)

    # Test loading
    loaded_data, loaded_sr = load_audio(file_path, target_sr=sr)
    assert loaded_sr == sr
    assert len(loaded_data) == len(data)
    # Check if data is close (slight differences due to format quantization)
    np.testing.assert_allclose(loaded_data, data, atol=1e-4)

def test_load_and_resample(tmp_path):
    sr_orig = 48000
    sr_target = 44100
    duration = 0.1
    t = np.linspace(0, duration, int(sr_orig * duration))
    data = 0.5 * np.sin(2 * np.pi * 440 * t).astype(np.float32)

    file_path = str(tmp_path / "test_48k.wav")
    sf.write(file_path, data, sr_orig)

    loaded_data, loaded_sr = load_audio(file_path, target_sr=sr_target)
    assert loaded_sr == sr_target
    assert len(loaded_data) == int(sr_target * duration)
