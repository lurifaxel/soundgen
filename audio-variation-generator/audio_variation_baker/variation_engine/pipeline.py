import random
import numpy as np
from pathlib import Path
from audio_variation_baker.variation_engine.io import load_audio
from audio_variation_baker.variation_engine.transforms import apply_variations
from audio_variation_baker.variation_engine.quality import check_quality
from audio_variation_baker.variation_engine.metadata import generate_pack_metadata, save_metadata
from audio_variation_baker.variation_engine.export import organize_export
from audio_variation_baker.variation_engine.analysis import analyze_sample

def generate_pack(
    input_paths: list[str],
    output_dir: str,
    pack_name: str,
    category: str = "auto",
    num_outputs: int = 20,
    variation_amount: float = 0.35,
    seed: int = 42,
    sample_rate: int = 44100,
) -> dict:
    """Core API to generate a variation pack."""
    random.seed(seed)

    # 1. Load source sounds
    sources = []
    for p in input_paths:
        data, sr = load_audio(p, sample_rate)
        sources.append(data)

    if not sources:
        raise ValueError("No source files provided")

    variations_to_export = []
    metadata_files = []

    # 2. Generate candidates
    attempts = 0
    max_attempts = num_outputs * 5

    # Determine extension from first input if possible, default to .wav
    ext = Path(input_paths[0]).suffix if input_paths else ".wav"
    if ext.lower() not in [".wav", ".mp3", ".ogg", ".flac"]:
        ext = ".wav"

    while len(variations_to_export) < num_outputs and attempts < max_attempts:
        attempts += 1
        source_idx = random.randint(0, len(sources) - 1)
        source_data = sources[source_idx]

        # Use a sub-seed for each variation derived from the main seed
        var_seed = seed + len(variations_to_export) + (attempts * 1000)

        candidate = apply_variations(source_data, sample_rate, variation_amount, var_seed)

        if check_quality(source_data, candidate, sample_rate):
            filename = f"{pack_name}_var_{len(variations_to_export) + 1:03d}{ext}"
            variations_to_export.append((candidate, filename))

            # Record metadata for this variation
            analysis = analyze_sample(candidate, sample_rate)
            metadata_files.append({
                "path": filename,
                "duration_ms": int(analysis["duration"] * 1000),
                "recommended_weight": 1.0
            })

    # 3. Export
    organize_export(variations_to_export, output_dir, sample_rate)

    # 4. Save metadata
    metadata = generate_pack_metadata(pack_name, category, input_paths, metadata_files)
    save_metadata(metadata, output_dir)

    return metadata
