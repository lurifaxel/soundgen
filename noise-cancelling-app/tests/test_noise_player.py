"""The noise player serves its page and the recordings, and nothing else."""

import json
import runpy
from pathlib import Path

player = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts" / "noise_player.py"))


def test_serves_the_page_and_the_recordings_only() -> None:
    answer = player["answer"]
    names = json.loads(answer("/sounds")[1])
    assert "fridge-hum-195Hz.wav" in names
    assert answer("/")[0].startswith("text/html")
    assert answer(f"/sounds/{names[0]}")[1][:4] == b"RIFF"
    for name in names:  # each recorded loop has its original, for playing without a repeat
        if name.startswith("buzz"):  # made, not recorded
            continue
        assert answer(f"/sounds/originals/{name.replace('.wav', '.mp3')}")[0] == "audio/mpeg"
    assert answer("/sounds/../AGENTS.md") is None
    assert answer("/AGENTS.md") is None
