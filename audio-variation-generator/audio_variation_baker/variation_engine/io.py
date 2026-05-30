import soundfile as sf
import numpy as np
import librosa
from pathlib import Path

def load_audio(path: str, target_sr: int = 44100) -> tuple[np.ndarray, int]:
    """Loads a WAV file and resamples it to target_sr."""
    data, sr = sf.read(path)

    # Convert to mono if stereo
    if len(data.shape) > 1:
        data = np.mean(data, axis=1)

    # Resample if needed
    if sr != target_sr:
        data = librosa.resample(data.astype(np.float32), orig_sr=sr, target_sr=target_sr)
        sr = target_sr

    return data.astype(np.float32), sr

def save_audio(data: np.ndarray, path: str, sr: int = 44100):
    """Saves audio data to a WAV file."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    sf.write(path, data, sr)
