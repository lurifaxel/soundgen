import json
import sys

import numpy as np

from noise_cancelling.paths import APP_ROOT

sys.path.insert(0, str(APP_ROOT / "scripts"))
import benchmark_live  # noqa: E402

RATE = 8_000


def test_it_alternates_the_versions_and_scores_on_against_off(tmp_path, monkeypatch) -> None:
    started: list[str] = []
    played: list[str | None] = []

    class MadeUp:
        def __init__(self, checkout, options, log) -> None:
            started.append(str(checkout))
            self.on = True

        def wait_for(self, words, seconds) -> bool:
            return True

        def press(self, line) -> None:
            self.on = not self.on
            running[:] = [self]

        def stop(self) -> None:
            running.clear()

    running: list[MadeUp] = []

    def record(phone, label):
        level = 0.5 if label == "on" and started[-1] == "fast" else 1.0
        t = np.arange(RATE) / RATE
        return level * np.sin(2 * np.pi * 120 * t), RATE

    monkeypatch.setattr(benchmark_live, "Canceller", MadeUp)
    monkeypatch.setattr(benchmark_live, "record", record)
    monkeypatch.setattr(benchmark_live, "Player", lambda url: type("P", (), {"play": lambda s, n, v: played.append(n)})())
    monkeypatch.setattr(benchmark_live, "APP_ROOT", tmp_path)
    monkeypatch.setattr(benchmark_live.time, "sleep", lambda seconds: None)

    benchmark_live.main(["--player", "x", "--main", "main", "--fast", "fast", "--noises", "hum.wav", "--rounds", "2"])

    assert started == ["main", "fast", "fast", "main"] and played == ["hum.wav", None]
    [results] = (tmp_path / "runs" / "benchmark").glob("*/results.json")
    scored = {(r["version"], r["whole_dba"], r["band_dba"], r["tone_db"]) for r in json.loads(results.read_text())}
    assert scored == {("main", 0.0, 0.0, 0.0), ("fast", 6.0, 6.0, 6.0)}
    assert "fast - main: +6.0" in results.with_name("summary.txt").read_text()
