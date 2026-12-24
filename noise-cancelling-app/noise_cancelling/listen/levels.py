"""How loud a block of sound is."""

from __future__ import annotations

import numpy as np

SILENCE_DBFS = -120.0


def level_dbfs(samples: np.ndarray) -> float:
    """The RMS level in dB below full scale, never under `SILENCE_DBFS`."""
    rms = float(np.sqrt(np.mean(np.square(samples, dtype=float))))
    return max(SILENCE_DBFS, 20.0 * float(np.log10(max(rms, 1e-12))))
