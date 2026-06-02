import numpy as np
import librosa

def get_loudness(data: np.ndarray) -> float:
    """Returns the RMS loudness of the audio signal."""
    return float(np.sqrt(np.mean(data**2)))

def get_duration(data: np.ndarray, sr: int) -> float:
    """Returns duration in seconds."""
    return len(data) / sr

def get_spectral_centroid(data: np.ndarray, sr: int) -> np.ndarray:
    """Returns the spectral centroid over time."""
    return librosa.feature.spectral_centroid(y=data, sr=sr)[0]

def analyze_sample(data: np.ndarray, sr: int) -> dict:
    """Returns a dictionary of analysis metrics."""
    return {
        "loudness": get_loudness(data),
        "duration": get_duration(data, sr),
        "spectral_centroid_mean": float(np.mean(get_spectral_centroid(data, sr)))
    }
