"""The quiet test finds what is wrong with a made-up desk, and nothing where nothing is."""

from __future__ import annotations

import json
import threading

import fake_desk
import numpy as np
import pytest
from fake_desk import Desk, FakePhone, SoundDevices
from scipy.io import wavfile

from noise_cancelling.first_run.session_log import read_events
from noise_cancelling.phone.server.app import PhoneNoiseLabServer
from noise_cancelling.phone.server.handler import PhoneNoiseLabHandler
from noise_cancelling.phone.server.state import PhoneNoiseLabState
from noise_cancelling.play import devices, mac_audio
from noise_cancelling.quiet_test import made_up_desk
from noise_cancelling.quiet_test.analyse import _verdict, analyse
from noise_cancelling.quiet_test.made_up_desk import PLACES
from noise_cancelling.quiet_test.results import in_words
from noise_cancelling.quiet_test.run import main


def rehearse(tmp_path, *faults: str, answer: str = "q"):
    """Run the whole test on the made-up desk. `answer` is given to every reported problem."""
    options, problems = ["--rehearse", "--sessions", str(tmp_path)], []
    for fault in faults:
        options += ["--fault", fault]

    def ask(prompt: str) -> str:
        if not prompt.startswith("Problem"):
            return ""
        problems.append(prompt)
        return answer

    folder = main(options, ask=ask)
    return folder, json.loads((folder / "report.json").read_text()), problems


def test_a_good_desk_passes_and_its_folder_gives_the_same_results_again(tmp_path):
    folder, report, problems = rehearse(tmp_path)

    assert not problems and "stopped" not in report
    assert report["delay"]["steady"] and report["delay"]["seconds"] == pytest.approx(0.05, abs=0.001)
    assert all(s["heard"] and s["change"] < 0.02 and s["harmonics"] == 0.0 for s in report["speakers"])
    assert report["gain"]["verdict"] == "steady"
    again = analyse(folder)
    assert in_words(again) == in_words(report)
    seconds = [len(wavfile.read(file)[1]) / 48_000 for file in sorted((folder / "phone").glob("*.wav"))]
    assert seconds == [4.0, 4.0, 4.0, 10.0, 10.0]  # as long as the phone app would be asked for
    left, right = (np.abs(again["ears"][side]["paths"]) for side in ("left", "right"))
    assert again["ears"]["left"]["misfit"] < 0.05
    assert np.median(left[:, 0] / left[:, 1]) > 1.2 and np.median(right[:, 1] / right[:, 0]) > 1.2  # nearer is louder


def test_the_ear_paths_are_those_of_the_desk(tmp_path):
    folder, _, _ = rehearse(tmp_path)

    ear = analyse(folder)["ears"]["left"]

    for hz, paths in zip(ear["frequencies_hz"], ear["paths"], strict=True):
        true = [sum(gain * np.exp(-2j * np.pi * hz * delay / 48_000) for gain, delay in ways)
                for ways in PLACES["left"]]
        assert paths[1] / paths[0] == pytest.approx(true[1] / true[0], rel=0.05)
        assert abs(paths[0]) == pytest.approx(abs(true[0]), rel=0.05)


def test_faults_are_told_apart(tmp_path):
    _, report, _ = rehearse(tmp_path, "slow phone gain", "speakers distort", "lost audio", answer="c")

    assert report["gain"]["verdict"] == "phone" and report["gain"]["share_undone"] > 0.4
    assert max(s["harmonics"] for s in report["speakers"]) > 0.1
    assert max(s["change"] for s in report["speakers"]) < 0.02
    assert not report["delay"]["steady"] and report["delay"]["change_samples"] == pytest.approx(480, abs=2)


def test_someone_talking_is_noticed_and_only_that_part_is_done_again(tmp_path):
    folder, report, problems = rehearse(tmp_path, "someone talks", answer="")

    assert len(problems) == 1 and "did not hold still" in problems[0]
    assert "stopped" not in report and report["gain"]["verdict"] == "steady"
    assert not any(s["disturbed"] for s in report["speakers"])
    assert sum(e["kind"] == "ear_start" for e in read_events(folder)) == 2  # no other part was repeated


def test_the_longer_gain_check_shows_more_of_a_slow_gain(tmp_path, monkeypatch):
    monkeypatch.setattr(made_up_desk.MadeUpDesk, "_phone_gain", lambda self: made_up_desk.MicrophoneGain(15.0))
    held = {}
    for name, extra in (("short", []), ("long", ["--long-gain"])):
        folder = main(["--rehearse", "--sessions", str(tmp_path / name), *extra], ask=lambda prompt: "c")
        held[name] = json.loads((folder / "report.json").read_text())["gain"]["phone"]["held_db"]

    assert held["long"] < held["short"] - 1.0 < -1.0


def test_a_phone_that_goes_quiet_halfway_is_not_called_steady():
    fine = {"soon_db": 0.0, "held_db": 0.0, "just_after_db": 0.0, "scatter_db": 0.01}

    assert _verdict(fine, fine, 13.0) == "steady"
    for missing in ("held_db", "just_after_db", "scatter_db"):
        assert _verdict({**fine, missing: float("nan")}, fine, 13.0) == "unclear"
        assert _verdict(fine, {**fine, missing: float("nan")}, 13.0) == "unclear"


def test_speakers_that_hold_back_are_not_taken_for_the_phone(tmp_path):
    _, report, _ = rehearse(tmp_path, "speakers compress")

    assert report["gain"]["verdict"] == "speakers"
    assert max(s["change"] for s in report["speakers"]) > 0.2


def test_the_mac_microphone_is_suspected_before_the_speakers(tmp_path):
    _, report, _ = rehearse(tmp_path, "mac gain", answer="c")

    assert report["gain"]["verdict"] == "mac"
    assert any("may be the Mac microphone" in line for line in in_words(report))


@pytest.mark.parametrize(("fault", "told", "kept"), [
    ("left speaker dead", "the left speaker was not heard", "delay"),
    ("phone not moved", "Did the phone move", "gain"),
])
def test_stopping_at_a_problem_keeps_what_was_measured(tmp_path, fault, told, kept):
    _, report, problems = rehearse(tmp_path, fault)

    assert told in problems[0]
    assert "stopped" in report and report[kept]


def test_it_works_from_the_sound_devices_to_the_report(tmp_path, monkeypatch):
    """The command as it runs on the Mac, in real time, with fake sound devices and phone. Takes a minute."""
    monkeypatch.setattr(fake_desk, "HUM", {place: ((0.0, 0.0), (0.0, 0.0)) for place in fake_desk.HUM})  # quiet
    desk = Desk()
    monkeypatch.setattr(devices, "sd", SoundDevices(desk))
    monkeypatch.setattr(mac_audio, "sd", SoundDevices(desk))
    (tmp_path / "server").mkdir()
    state = PhoneNoiseLabState(tmp_path / "server", "http://127.0.0.1:0", 48_000)
    server = PhoneNoiseLabServer(("127.0.0.1", 0), PhoneNoiseLabHandler, state)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = "http://{}:{}".format(*server.server_address)
    phone = FakePhone(desk, url)
    try:
        folder = main(["--sessions", str(tmp_path / "sessions"), "--server-url", url,
                       "--server-root", str(tmp_path)], ask=desk.ask)
    finally:
        phone.close()
        server.shutdown()
        server.server_close()

    report = json.loads((folder / "report.json").read_text())
    kinds = [e["kind"] for e in read_events(folder)]
    assert "stopped" not in report, [e.get("problem") for e in read_events(folder) if e["kind"] == "problem"]
    assert report["delay"]["seconds"] == pytest.approx(530 / 48_000, abs=0.001) and report["delay"]["steady"]
    assert report["gain"]["verdict"] == "steady" and report["gain"]["louder_db"] > 10.0
    assert max(ear["misfit"] for ear in report["ears"].values()) < 0.1
    assert "phone_audio_missing" not in kinds and kinds.count("phone_audio") == 3 + 2
