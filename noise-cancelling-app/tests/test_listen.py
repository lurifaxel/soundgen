"""The listening mode: switching by hand, then blind rounds."""

from __future__ import annotations

import json

import numpy as np
import pytest

from noise_cancelling.first_run.listen import Faded
from noise_cancelling.first_run.run import main


def test_the_answers_are_counted_and_kept_in_the_summary(tmp_path):
    presses = iter(["", None, "", None, "q"])

    folder = main(["--rehearse", "--hold-sec", "5", "--listen", "--sessions", str(tmp_path)],
                  ask=lambda prompt: "o" if "on or off?" in prompt else "", key=lambda: next(presses, "q"))

    heard = json.loads((folder / "report.json").read_text())["listening"]
    assert heard["switches"] == 2 and heard["of"] == 8
    assert heard["right"] == sum(one["played"] == "on" for one in heard["rounds"])  # they always say "on"
    assert f"listening test: {heard['right']} of 8 right" in (folder / "summary.txt").read_text()


class Plays:
    def __init__(self) -> None:
        self.sizes: list[float] = []

    def play(self, commands, drifts=None) -> None:
        self.sizes.append(float(np.abs(commands).max()))

    def sleep(self, seconds: float) -> None:
        pass


def test_starting_and_stopping_are_faded_and_never_louder_than_asked():
    plays = Plays()
    rig = Faded(plays)
    on, off = np.full((1, 2), 0.05 + 0j), np.zeros((1, 2), dtype=complex)

    for commands in (off, on, on, off):
        rig.play(commands)

    assert plays.sizes == pytest.approx([0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.05, 0.04, 0.03, 0.02, 0.01, 0.0])
