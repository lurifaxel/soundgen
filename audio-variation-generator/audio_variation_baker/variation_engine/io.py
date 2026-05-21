from __future__ import annotations

from pathlib import Path
from typing import Iterable

import numpy as np
import soundfile as sf
from scipy import signal



def load_wav(path: str, sample_rate: int) -> tuple[np.ndarray, int]:
    audio, sr = sf.read(path, always_2d=False)
    if audio.ndim > 1:
        audio = np.mean(audio, axis=1)
    audio = audio.astype(np.float32)
    if sr != sample_rate:
        n = int(round(len(audio) * (sample_rate / sr)))
        audio = signal.resample(audio, n).astype(np.float32)
        sr = sample_rate
    peak = np.max(np.abs(audio)) if len(audio) else 0.0
    if peak > 1.0:
        audio = audio / peak
    return audio, sr



def write_wav(path: str | Path, audio: np.ndarray, sample_rate: int) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(path), np.clip(audio, -1.0, 1.0), sample_rate)



def glob_inputs(paths: Iterable[str]) -> list[str]:
    out: list[str] = []
    for p in paths:
        out.extend([str(x) for x in Path().glob(p)] if any(ch in p for ch in "*?[]") else [p])
    return sorted(set(out))
