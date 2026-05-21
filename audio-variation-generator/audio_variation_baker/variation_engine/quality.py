from __future__ import annotations

import numpy as np

from .analysis import rms, spectral_centroid


def passes_quality(candidate: np.ndarray, source: np.ndarray, sample_rate: int) -> bool:
    if len(candidate) < 16:
        return False
    peak = np.max(np.abs(candidate))
    if peak >= 0.999:
        return False

    src_rms = rms(source)
    cand_rms = rms(candidate)
    if cand_rms < src_rms * 0.2 or cand_rms > src_rms * 2.0:
        return False

    dur_ratio = len(candidate) / max(1, len(source))
    if dur_ratio < 0.8 or dur_ratio > 1.2:
        return False

    silence = np.mean(np.abs(candidate) < 0.01)
    if silence > 0.8:
        return False

    c_src = spectral_centroid(source, sample_rate)
    c_cand = spectral_centroid(candidate, sample_rate)
    if c_cand < c_src * 0.6 or c_cand > c_src * 1.6:
        return False

    return True
