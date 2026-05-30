import os
import json
from .io import load_wav, save_wav
from .transforms import apply_variations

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
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    results = []

    # In this simple POC, we cycle through input paths if we need more outputs
    for i in range(num_outputs):
        input_path = input_paths[i % len(input_paths)]
        samples, sr = load_wav(input_path)

        # Apply variations with a derivative seed
        var_seed = seed + i
        varied_samples = apply_variations(samples, sr, amount=variation_amount, seed=var_seed)

        filename = f"{pack_name}_var_{i+1:03d}.wav"
        output_path = os.path.join(output_dir, filename)
        save_wav(output_path, varied_samples, sr)

        results.append({
            "path": filename,
            "duration_ms": int(len(varied_samples) / sr * 1000),
            "recommended_weight": 1.0
        })

    metadata = {
        "schema_version": "0.1",
        "pack_name": pack_name,
        "category": category,
        "generation_mode": "baked_wav",
        "source_files": [os.path.basename(p) for p in input_paths],
        "files": results,
        "playback": {
            "mode": "random_no_repeat",
            "max_recent_history": 3,
            "volume_jitter": [0.96, 1.04],
            "pitch_jitter": [0.98, 1.02]
        }
    }

    metadata_path = os.path.join(output_dir, "variation_pack.json")
    with open(metadata_path, 'w') as f:
        json.dump(metadata, f, indent=2)

    return metadata
