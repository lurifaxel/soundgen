"""A second run reusing the first one's ear holds, in the made-up room."""

from __future__ import annotations

import json

import numpy as np
import pytest

from noise_cancelling.first_run import calibration, rehearsal
from noise_cancelling.first_run.run import main


def run(tmp_path, *options: str) -> tuple[dict, list[str]]:
    asked = []

    def ask(prompt: str) -> str:
        asked.append(prompt)
        return "q" if prompt.startswith("Problem") else ""

    folder = main(["--rehearse", "--hold-sec", "10", "--sessions", str(tmp_path), *options], ask=ask)
    return json.loads((folder / "report.json").read_text()), asked


def holds(asked: list[str]) -> int:
    return sum("microphone by the ear" in prompt for prompt in asked)


@pytest.mark.parametrize("positions", [1, 4])
def test_an_unmoved_desk_needs_no_new_holds(tmp_path, positions):
    first, _ = run(tmp_path, "--positions", str(positions))

    again, asked = run(tmp_path, "--reuse", "last")

    assert holds(asked) == 0 and again["saved_calibration_fits"]
    assert len(again["positions_m"]) == positions
    for now, then in zip(again["ears"], first["ears"], strict=True):
        assert now["reduction_db"] > min(then["reduction_db"], 20.0) - 3.0  # deeper is luck with one reading


def test_the_ear_check_notices_that_the_noise_moved(tmp_path, monkeypatch):
    run(tmp_path)
    monkeypatch.setattr(rehearsal, "NOISE_AT", tuple(np.add(rehearsal.NOISE_AT, (0.3, 0.0, 0.0))))

    again, _ = run(tmp_path, "--reuse", "last")
    third, _ = run(tmp_path, "--reuse", "last")

    assert again["saved_calibration_fits"] is False
    assert third["saved_calibration_fits"] is False  # still judged against the first run, not the failed one
    assert third["calibration"]["ears_db"] == again["calibration"]["ears_db"]


def test_a_noise_at_another_pitch_is_not_cancelled(tmp_path, monkeypatch):
    run(tmp_path)
    monkeypatch.setattr(rehearsal, "TONES_HZ", (170.0, 300.0))

    again, _ = run(tmp_path, "--reuse", "last")

    assert "150.0" in again["stopped"] and "ears" not in again


def test_without_an_earlier_run_it_says_so(tmp_path):
    with pytest.raises(SystemExit, match="no finished calibration"):
        run(tmp_path, "--reuse", "last")


def test_hardware_does_not_reuse_a_rehearsal(tmp_path):
    run(tmp_path)

    with pytest.raises(SystemExit, match="no finished calibration"):
        calibration.last(tmp_path, rehearsal=False)


def test_a_reused_run_is_not_asked_about_the_room_again(tmp_path):
    run(tmp_path)
    _, asked = run(tmp_path, "--reuse", "last")

    notes = [json.loads((folder / "session.json").read_text())["notes"] for folder in sorted(tmp_path.iterdir())]
    assert notes[0] == notes[1] and not any("Which room" in words for words in asked)
