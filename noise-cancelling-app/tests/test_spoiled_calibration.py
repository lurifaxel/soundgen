"""A stall or a volume change is noticed at once, and only what it spoiled is done again."""

import json
import subprocess
from types import SimpleNamespace

import pytest

from noise_cancelling import ear_rig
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


def test_a_change_while_cancelling_stops_the_run_and_says_why(tmp_path, monkeypatch, capsys) -> None:
    asked, report, again = run(tmp_path, monkeypatch, "Put the phone down")

    assert report["stopped"] == PROBLEM and "ears" not in report
    assert PROBLEM in capsys.readouterr().out
    assert count(asked, "ear again") == 0
    assert again["stopped"] == PROBLEM and again["calls_left"] == 0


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
    run(tmp_path, monkeypatch, "Put the phone down")

    summary = next(tmp_path.glob("*/summary.txt")).read_text()

    assert summary.startswith(f"status: partial\nended because: {PROBLEM}\n")
    assert "Put the phone down" in summary and "spoiled" in summary


def test_quiet_test_tones_turn_the_volume_up_and_calibrate_again(tmp_path, monkeypatch) -> None:
    volume, heard = [40], SimulatedRig._hear

    def quiet_speakers(rig, frequency_hz):
        sound = heard(rig, frequency_hz)
        sound[1:, 1:] *= 0.1 if volume[0] == 40 else 1.0
        return sound

    def turn_up(rig, _decibels, ceiling):
        before, volume[0] = volume[0], ceiling
        rig._paths = [rig._hear(f) for f in rig.frequencies]
        return before, ceiling

    monkeypatch.setattr(SimulatedRig, "_hear", quiet_speakers)
    monkeypatch.setattr(SimulatedRig, "turn_up", turn_up, raising=False)

    folder = main(["--rehearse", "--hold-sec", "10", "--max-volume", "75", "--sessions", str(tmp_path)],
                  ask=lambda prompt: "q" if prompt.startswith("Problem") else "")

    report = json.loads((folder / "report.json").read_text())
    assert volume[0] == 75 and len(report["ears"]) == 2
    assert "from 40 to 75" in (folder / "summary.txt").read_text()
    assert replay(folder)["different_plays"] == 0
