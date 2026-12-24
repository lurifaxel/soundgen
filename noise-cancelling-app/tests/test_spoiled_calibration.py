"""A stall or a volume change is noticed at once, and only what it spoiled is done again."""

import json
import subprocess
import sys
from types import SimpleNamespace

import pytest

from noise_cancelling import ear_rig
from noise_cancelling.first_run import guide
from noise_cancelling.first_run.rehearsal import SimulatedRig
from noise_cancelling.first_run.replay import replay
from noise_cancelling.first_run.run import main

PROBLEM = "the Mac's volume changed from 40 to 100"


def run(tmp_path, monkeypatch, when: str, times: int = 1) -> tuple[list[str], dict, dict]:
    """Rehearse a run in which something changes `times` times, right after a prompt containing `when`."""
    asked, left = [], {"times": times, "now": False}

    def ask(prompt: str) -> str:
        asked.append(prompt)
        if when in prompt and left["times"]:
            left["times"] -= 1
            left["now"] = True
        return "q" if prompt.startswith("Problem") else ""

    def spoiled(_rig) -> str:
        now, left["now"] = left["now"], False
        return PROBLEM if now else ""

    monkeypatch.setattr(SimulatedRig, "spoiled", spoiled, raising=False)
    folder = main(["--rehearse", "--hold-sec", "10", "--sessions", str(tmp_path)], ask=ask)
    return asked, json.loads((folder / "report.json").read_text()), replay(folder)


def count(asked: list[str], words: str) -> int:
    return sum(words in prompt for prompt in asked)


def test_a_change_during_an_ear_hold_redoes_the_calibration_and_not_the_whole_run(tmp_path, monkeypatch) -> None:
    asked, report, again = run(tmp_path, monkeypatch, "RIGHT ear, microphone")

    assert "stopped" not in report and len(report["ears"]) == 2
    assert count(asked, "Start the noise") == 1
    assert count(asked, "each speaker plays") == 2 and count(asked, "LEFT ear, microphone") == 2
    assert again["different_plays"] == 0 and again["calls_left"] == 0 and again["ears"]


def test_a_change_while_cancelling_is_mended_without_the_phone(tmp_path, monkeypatch, capsys) -> None:
    asked, report, again = run(tmp_path, monkeypatch, "Put the phone down")

    assert "stopped" not in report and len(report["ears"]) == 2 and report["recoveries"] == [PROBLEM]
    assert PROBLEM in capsys.readouterr().out
    assert count(asked, "LEFT ear, microphone") == 1 and count(asked, "each speaker plays") == 1
    assert again["different_plays"] == 0 and again["calls_left"] == 0 and again["ears"]


def test_a_volume_turned_down_is_the_users_to_put_back(tmp_path, monkeypatch) -> None:
    down = "the Mac's volume changed from 40 to 25"
    monkeypatch.setattr(sys.modules[__name__], "PROBLEM", down)

    asked, report, _ = run(tmp_path, monkeypatch, "Put the phone down")

    assert count(asked, "Set it back to 40") == 1 and report["recoveries"] == [down] and report["ears"]


def test_it_gives_up_when_the_calibration_is_spoiled_every_time(tmp_path, monkeypatch) -> None:
    asked, report, _ = run(tmp_path, monkeypatch, "each speaker plays", times=9)

    assert report["stopped"] == PROBLEM
    assert count(asked, "each speaker plays") == 3


def test_the_rig_notices_a_stall_and_a_volume_change_and_turns_it_down_again(monkeypatch) -> None:
    volume, lowered = {"volume": 40}, []
    monkeypatch.setattr(ear_rig, "get_macos_output_volume", lambda: dict(volume))
    monkeypatch.setattr(ear_rig, "lower_output_volume", lowered.append)
    monkeypatch.setattr(ear_rig, "VOLUME_CHECK_SEC", 0.0)
    mac = SimpleNamespace(slips=2)
    rig = ear_rig.Rig(mac, phone=None)

    rig.watch()
    assert rig.spoiled() == "" and not lowered
    volume["volume"] = 100
    assert rig.spoiled() == "the Mac's volume changed from 40 to 100"
    rig.watch()
    assert lowered == [40]
    mac.slips += 1
    assert rig.spoiled() == ear_rig.STALLED


@pytest.mark.parametrize("program", ["osascript", "/usr/bin/osascript", "adb"])
def test_tests_cannot_change_the_machine(program: str) -> None:
    with pytest.raises(FileNotFoundError, match="tests may not run"):
        subprocess.run([program, "-e", "set volume output volume 100"], check=False)


def test_a_stopped_run_still_says_how_far_it_got(tmp_path, monkeypatch) -> None:
    run(tmp_path, monkeypatch, "each speaker plays", times=9)

    summary = next(tmp_path.glob("*/summary.txt")).read_text()

    assert summary.startswith(f"status: partial\nended because: {PROBLEM}\n")
    assert "each speaker plays" in summary and "spoiled" in summary


def test_it_stops_by_itself_when_a_hold_keeps_failing(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(guide, "MAX_MISFIT", -1.0)  # every hold reads as unsteady
    asked = []

    def ask(prompt: str) -> str:
        asked.append(prompt)
        return ""  # Enter, every time

    folder = main(["--rehearse", "--hold-sec", "10", "--sessions", str(tmp_path)], ask=ask)

    assert "failed 3 times" in json.loads((folder / "report.json").read_text())["stopped"]
    assert count(asked, "LEFT ear, microphone") == 3 and count(asked, "RIGHT ear") == 0
