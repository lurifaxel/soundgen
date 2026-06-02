import soundfile as sf
import numpy as np
import librosa
from pathlib import Path

def load_audio(path: str, target_sr: int = 44100) -> tuple[np.ndarray, int]:
    """Loads an audio file (WAV, MP3, OGG, FLAC) and resamples it to target_sr."""
    # Using librosa.load as it handles multiple formats more robustly than soundfile directly
    data, sr = librosa.load(path, sr=target_sr, mono=True)
    return data.astype(np.float32), int(sr)

def save_audio(data: np.ndarray, path: str, sr: int = 44100):
    """Saves audio data to a file. Format is determined by extension."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    sf.write(path, data, sr)
