from __future__ import annotations

from dataclasses import dataclass


@dataclass
class PackFile:
    path: str
    duration_ms: int
    recommended_weight: float = 1.0


def build_metadata(pack_name: str, category: str, source_files: list[str], files: list[PackFile]) -> dict:
    return {
        "schema_version": "0.1",
        "pack_name": pack_name,
        "category": category,
        "generation_mode": "baked_wav",
        "source_files": source_files,
        "files": [f.__dict__ for f in files],
        "playback": {
            "mode": "random_no_repeat",
            "max_recent_history": 3,
            "volume_jitter": [0.96, 1.04],
            "pitch_jitter": [0.98, 1.02],
        },
    }
