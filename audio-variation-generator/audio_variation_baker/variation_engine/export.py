from __future__ import annotations

import json
from pathlib import Path


def write_metadata(path: str | Path, metadata: dict) -> None:
    Path(path).write_text(json.dumps(metadata, indent=2))
