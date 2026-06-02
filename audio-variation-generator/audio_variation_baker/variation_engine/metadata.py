import json
from pathlib import Path

def generate_pack_metadata(
    pack_name: str,
    category: str,
    source_files: list[str],
    variations: list[dict]
) -> dict:
    """Generates the variation_pack.json content."""
    return {
        "schema_version": "0.1",
        "pack_name": pack_name,
        "category": category,
        "generation_mode": "baked_wav",
        "source_files": [Path(f).name for f in source_files],
        "files": variations,
        "playback": {
            "mode": "random_no_repeat",
            "max_recent_history": 3,
            "volume_jitter": [0.96, 1.04],
            "pitch_jitter": [0.98, 1.02]
        }
    }

def save_metadata(metadata: dict, output_dir: str):
    path = Path(output_dir) / "variation_pack.json"
    with open(path, "w") as f:
        json.dump(metadata, f, indent=2)
