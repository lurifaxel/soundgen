"""The quick mode: one hold beside an ear, and a stop if an ear gets louder."""

from __future__ import annotations

import json
import multiprocessing

import pytest

from noise_cancelling.first_run import calibration
from noise_cancelling.first_run.replay import replay
from noise_cancelling.first_run.run import main, parse_args
from noise_cancelling.practice.run import run_scenario


def test_a_recorded_quick_run_replays(tmp_path):
    folder = main(["--rehearse", "--hold-sec", "5", "--max-tones", "1", "--quick", "left", "--sessions",
                   str(tmp_path)], ask=lambda prompt: "")

    again = replay(folder)

    assert again["different_plays"] == 0 and again["calls_left"] == 0 and again["stopped"] == ""


def rehearse(tmp_path, *options: str) -> tuple[dict, list[str]]:
    asked = []

    def ask(prompt: str) -> str:
        asked.append(prompt)
        return "q" if prompt.startswith("Problem") else ""

    folder = main(["--rehearse", "--hold-sec", "5", "--sessions", str(tmp_path), *options], ask=ask)
    return json.loads((folder / "report.json").read_text()), asked


def test_one_hold_beside_an_ear_and_both_are_checked_far_first(tmp_path):
    report, asked = rehearse(tmp_path, "--max-tones", "1", "--quick", "left")

    assert sum("cm out from your LEFT ear" in prompt for prompt in asked) == 1
    assert not any("microphone by the ear" in prompt for prompt in asked)
    assert [ear["side"] for ear in report["ears"]] == ["right", "left"]
    with pytest.raises(SystemExit, match="no finished calibration"):
        calibration.last(tmp_path, rehearsal=True)  # a quick run holds no ears to use again


def test_above_150_hz_it_needs_near_only(tmp_path):
    report, asked = rehearse(tmp_path, "--max-tones", "2", "--quick", "left")

    assert "too high" in report["stopped"] and not any("cm out from your" in prompt for prompt in asked)


def test_quick_does_not_mix_with_reusing(capsys):
    with pytest.raises(SystemExit):
        parse_args(["--quick", "left", "--reuse", "last"])


@pytest.mark.parametrize("name,ended", [("quick", "ran to the end"), ("quick-near-only", "ran to the end"),
                                        ("quick-far-ear-louder", "the right ear was made louder"),
                                        ("quick-stall", "ran to the end")])
def test_on_the_practice_desk(tmp_path, name, ended):
    with multiprocessing.get_context("spawn").Pool(1) as pool:  # a practice run replaces the clock and hardware
        result = pool.apply(run_scenario, (name, tmp_path))

    assert result["ended"] == ended


def test_the_practice_desk_counts_the_truth_during_the_ear_checks(tmp_path):
    with multiprocessing.get_context("spawn").Pool(1) as pool:
        result = pool.apply(run_scenario, ("quick", tmp_path))

    assert set(result["true_db"]) == {"left", "right"}
