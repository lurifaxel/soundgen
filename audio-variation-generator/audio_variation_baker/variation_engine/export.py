from pathlib import Path
import shutil
import numpy as np
from audio_variation_baker.variation_engine.io import save_audio

def organize_export(
    variations: list[tuple[np.ndarray, str]],
    output_dir: str,
    sr: int = 44100
):
    """Saves all variation WAV files to the output directory."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    for data, filename in variations:
        save_audio(data, str(out_path / filename), sr)
