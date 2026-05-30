import numpy as np

def is_clipping(data: np.ndarray) -> bool:
    return np.max(np.abs(data)) >= 0.99

def has_too_much_silence(data: np.ndarray, threshold: float = 0.01) -> bool:
    # Very naive check: if the max amplitude is too low
    return np.max(np.abs(data)) < threshold

def check_quality(source_data: np.ndarray, variation_data: np.ndarray, sr: int) -> bool:
    """Returns True if the variation passes quality checks."""
    if is_clipping(variation_data):
        return False
    if has_too_much_silence(variation_data):
        return False

    # Could add more checks like spectral distance
    return True
