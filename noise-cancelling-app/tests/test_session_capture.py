"""A recorded session holds enough to be run again without hardware."""

from __future__ import annotations

import json
import threading
import urllib.request
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from noise_cancelling.first_run.camera import HeadPosition
from noise_cancelling.first_run.guide import Session, _bad_hold
from noise_cancelling.first_run.recording import RecordingMacAudio, RecordingPhone, RecordingRig, read_audio
from noise_cancelling.first_run.rehearsal import SimulatedRig
from noise_cancelling.first_run.replay import ReplayRig, replay
from noise_cancelling.first_run.run import _use_distance, main
from noise_cancelling.first_run.session_log import SessionLog, decode, encode, read_events
from noise_cancelling.first_run.what_if import what_if
from noise_cancelling.phone.server.app import PhoneNoiseLabServer
from noise_cancelling.phone.server.handler import PhoneNoiseLabHandler
from noise_cancelling.phone.server.state import PhoneNoiseLabState
from noise_cancelling.play.mac_audio import SAMPLE_RATE
from noise_cancelling.play.players import ToneSet
from noise_cancelling.solve.ear_aim import EarResponse

SETTINGS = ["--rehearse", "--hold-sec", "10"]


def carry_on(prompt: str) -> str:
    """Press Enter at each step, and stop at a problem rather than retry for ever."""
    return "q" if prompt.startswith("Problem") else ""


def rehearse(tmp_path, *faults: str, answers: tuple[str, ...] = ()) -> tuple[Path, dict, list[str]]:
    """Run the whole guided session in the made-up room. `answers` are given to reported problems."""
    typed, asked = list(answers), []
    options = [*SETTINGS, "--sessions", str(tmp_path)]
    for fault in faults:
        options += ["--fault", fault]

    def ask(prompt: str) -> str:
        asked.append(prompt)
        if not prompt.startswith("Problem"):
            return ""
        return typed.pop(0) if typed else "q"

    folder = main(options, ask=ask)
    return folder, json.loads((folder / "report.json").read_text()), asked


def test_complex_numbers_and_arrays_survive_the_log():
    values = {"a": np.array([[1 + 2j, 3j]]), "b": 1.5 - 1j, "c": [np.float64(2.0)]}

    back = decode(encode(values))

    assert back["a"] == pytest.approx(values["a"])
    assert back["b"] == pytest.approx(values["b"])
    assert back["c"] == [2.0]


def test_a_rehearsed_session_replays_to_the_same_commands_and_results(tmp_path):
    folder, report, _ = rehearse(tmp_path)

    again = replay(folder)

    assert again["different_plays"] == 0
    assert again["calls_left"] == 0 and again["stopped"] == ""
    assert again["plays"] > 10
    assert [ear["reduction_db"] for ear in again["ears"]] == pytest.approx(
        [ear["reduction_db"] for ear in report["ears"]])
    assert min(ear["reduction_db"] for ear in report["ears"]) > 10.0


def test_the_folder_holds_the_setup_and_the_comparison_with_the_simulator(tmp_path):
    folder, report, _ = rehearse(tmp_path)

    setup = json.loads((folder / "session.json").read_text())

    assert setup["code"]["commit"] and setup["ear_settings"]["hold_sec"] == 10
    assert len(setup["notes"]) == 3
    rows = {row["what"]: row for row in report["against_simulator"]}
    assert rows["noise between two MacBook readings (share)"]["agrees"] is True
    assert "left ear reduction, simulated median (dB)" in rows


@pytest.mark.parametrize(("fault", "told"), [
    ("no noise", "no steady tone"),
    ("left speaker dead", "the left speaker was not heard"),
    ("right speaker dead", "the right speaker was not heard"),
    ("phone not moved", "Did the phone move"),
])
def test_a_fault_is_explained_and_stopping_keeps_what_was_measured(tmp_path, fault, told):
    folder, report, asked = rehearse(tmp_path, fault)

    assert any(told in prompt for prompt in asked)
    assert "stopped" in report
    assert (folder / "events.jsonl").stat().st_size > 0
    assert replay(folder)["different_plays"] == 0


def test_a_hold_that_fails_once_is_repeated_and_the_session_completes(tmp_path):
    folder, report, asked = rehearse(tmp_path, "phone silent once", answers=("",))

    assert sum("did not report" in prompt for prompt in asked) == 1
    assert [ear["side"] for ear in report["ears"]] == ["left", "right"]
    again = replay(folder)
    assert again["different_plays"] == 0 and again["stopped"] == ""


def _first_complex(value):
    """The first list of complex numbers, as [real, imaginary] pairs, in a logged event."""
    if isinstance(value, dict) and "complex" in value:
        return value["complex"]
    for item in value.values() if isinstance(value, dict) else value if isinstance(value, list) else []:
        found = _first_complex(item)
        if found:
            return found
    return None


@pytest.mark.parametrize("cap, told", [("0.01", True), ("0.5", False)])
def test_a_run_says_when_the_speaker_cap_held_it_back(tmp_path, capsys, cap, told):
    folder = main([*SETTINGS, "--sessions", str(tmp_path), "--max-anti-amplitude", cap], ask=carry_on)

    report = json.loads((folder / "report.json").read_text())
    assert (report["command_share_of_limit"] >= 0.94) == told
    assert ("reached the speaker cap" in capsys.readouterr().out) == told


def test_the_speakers_are_silent_while_the_person_moves_about(tmp_path, monkeypatch):
    playing = []
    asked = SimulatedRig.ask

    def note(self, prompt):
        if "again" in prompt or "Move your head" in prompt:
            playing.append(float(np.abs(self.commands).max()))
        return asked(self, prompt)

    monkeypatch.setattr(SimulatedRig, "ask", note)
    main([*SETTINGS, "--sessions", str(tmp_path), "--positions", "3"], ask=carry_on)

    assert len(playing) > 4 and max(playing) == 0.0


def test_replay_notices_when_what_was_played_differs(tmp_path):
    folder, _, _ = rehearse(tmp_path)
    path = folder / "events.jsonl"
    lines = path.read_text().splitlines()
    heard = [i for i, line in enumerate(lines) if '"mac_tones"' in line and '"seconds": 0.3' in line]
    heard = heard[len(heard) // 2]  # one that the following steers by
    event = json.loads(lines[heard])
    _first_complex(event)[0][0] += 9.0
    lines[heard] = json.dumps(event)
    path.write_text("\n".join(lines))

    assert replay(folder)["different_plays"] > 0


def test_the_raw_sound_is_kept_and_gives_the_same_readings(tmp_path):
    log = SessionLog.new(tmp_path)
    log.event("settings", ear_args=[])
    mac = RecordingMacAudio(ToneSet(SAMPLE_RATE, 1), log)
    mac.player.set(0, 200.0, 0.1)
    time = np.arange(SAMPLE_RATE) / SAMPLE_RATE
    wave = (0.1 * np.cos(2 * np.pi * 200.0 * time + 0.7)).astype(np.float32)[:, None]
    for start in range(0, SAMPLE_RATE, 4800):
        mac(wave[start : start + 4800], np.zeros((4800, 2), dtype=np.float32), 4800, None, None)
    mac.tone(200.0, 0.5)
    mac.close()
    log.close()

    audio = read_audio(log.folder)
    again = replay(log.folder)

    assert audio.shape == (SAMPLE_RATE, 3)
    assert audio[:, 0] == pytest.approx(wave[:, 0])
    assert np.abs(audio[:, 1]).max() == pytest.approx(0.1, abs=1e-3)  # what the left speaker was given
    assert again["audio_windows"] == 1 and again["audio_worst_difference"] < 1e-6
    assert [e["kind"] for e in read_events(log.folder)] == ["settings", "mac_window"]


def test_the_phones_raw_recording_is_copied_into_the_session(tmp_path):
    (tmp_path / "server_run").mkdir()
    state = PhoneNoiseLabState(tmp_path / "server_run", "http://127.0.0.1:0", 48_000)
    server = PhoneNoiseLabServer(("127.0.0.1", 0), PhoneNoiseLabHandler, state)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = "http://{}:{}".format(*server.server_address)
    log = SessionLog.new(tmp_path / "sessions")
    try:
        phone = RecordingPhone(url, tmp_path, log)
        phone.listen_for([150.0])
        upload = {"capture_id": phone.wanted, "label": "reading", "sample_rate": 48_000, "samples": [0.25, -0.5]}
        urllib.request.urlopen(urllib.request.Request(  # what the phone app sends
            f"{url}/api/phone-raw-audio", data=json.dumps(upload).encode(), method="POST"), timeout=5).close()
        phone.collect()
    finally:
        server.shutdown()
        server.server_close()
        log.close()

    saved = next(e for e in read_events(log.folder) if e["kind"] == "phone_audio")
    assert (log.folder / saved["file"]).stat().st_size > 0
    assert (log.folder / saved["file"]).with_suffix(".json").exists()


def test_a_turned_head_counts_as_moved_and_a_lost_face_is_not_a_still_head():
    ears = np.array([[-0.08, 0.0, 0.0], [0.08, 0.0, 0.0]])
    turned = np.array([[0.0, -0.08, 0.0], [0.0, 0.08, 0.0]])  # a quarter turn about the middle
    head = HeadPosition()
    for frame in range(20):
        head.add(frame / 30, ears)
    for frame in range(20, 60):
        head.add(frame / 30, turned)

    assert head.moved(2.0) == pytest.approx(0.08 * np.sqrt(2.0))
    assert head.moved(10.0) is None


def test_replay_counts_a_different_drift_as_a_different_play():
    commands = np.array([[1j, 0.0]])
    rig = ReplayRig([{"kind": "play", "commands": commands, "drifts": None}] * 2)

    rig.play(commands, np.zeros(1))
    rig.play(commands, np.array([0.1]))

    assert rig.different_plays == 1


def test_the_phone_recording_is_not_waited_for_between_a_reading_and_its_mac_partner(tmp_path):
    done = []

    class Phone(RecordingPhone):
        def collect(self) -> None:
            done.append("saved")

    quiet = np.zeros(1)
    rig = SimpleNamespace(phone=Phone("", tmp_path, None), play=lambda *a: done.append("play"),
                          mac_tones=lambda seconds: done.append("mac") or (quiet, 0.0),
                          phone_tones=lambda: done.append("phone") or (quiet, 0.0, 1.0))
    log = SessionLog.new(tmp_path)
    recorded = RecordingRig(rig, log)

    recorded.phone_tones()
    recorded.mac_tones(1.0)
    recorded.play(quiet)
    log.close()

    assert done == ["saved", "phone", "mac", "saved", "play"]


def test_head_movement_is_measured_from_where_the_user_sat_for_the_speaker_test():
    restarts = []

    def head() -> None:
        return None

    head.restart = lambda: restarts.append(1)

    Session(None, None, None, None, head).sit_here()
    Session(None, None, None, None, lambda: None).sit_here()

    assert restarts == [1]


def test_replay_counts_a_different_retuning_as_a_difference():
    events = [{"kind": "find_tones", "found": [200.0]}, {"kind": "retune", "frequencies": [200.0]}]
    same, other = ReplayRig(events), ReplayRig(events)

    for rig, drift in ((same, 0.0), (other, 2.0 * np.pi)):
        rig.find_tones(1.0, 1)
        rig.retune([drift])

    assert (same.different_plays, other.different_plays) == (0, 1)


def test_measuring_more_positions_keeps_the_ears_quiet_when_the_head_moves(tmp_path):
    folder = main([*SETTINGS, "--positions", "3", "--sessions", str(tmp_path)], ask=carry_on)
    report = json.loads((folder / "report.json").read_text())

    assert [p[0] for p in report["positions_m"]] == pytest.approx([0.0, 0.08, -0.08])
    gained = [ear["reduction_db"] - ear["not_reaimed_db"] for ear in report["ears_moved"]]
    assert np.mean(gained) > 3.0  # at one ear the old aim may still do well
    again = replay(folder)
    assert again["different_plays"] == 0 and again["calls_left"] == 0 and again["stopped"] == ""


def test_without_a_camera_only_the_seat_is_measured(tmp_path):
    folder = main([*SETTINGS, "--positions", "3", "--no-camera", "--sessions", str(tmp_path)],
                  ask=carry_on)
    report = json.loads((folder / "report.json").read_text())

    assert len(report["positions_m"]) == 1 and "ears_moved" not in report
    assert replay(folder)["different_plays"] == 0


def test_a_saved_room_predicts_what_was_measured_and_what_a_weaker_speaker_would_do(tmp_path):
    folder, _, _ = rehearse(tmp_path)

    lines = what_if(folder, ["--max-anti-amplitude", "0.002"])

    for line in lines:
        assert line["predicted_db"] == pytest.approx(line["measured_db"], abs=15.0)  # a ceiling to compare settings by, not a forecast
        assert line["changed_db"] < line["predicted_db"] - 10.0


def test_a_hold_whose_readings_disagree_is_reported():
    steady = EarResponse(1.0, np.array([1.0, 0.5j]), 0.05)
    unsteady = EarResponse(1.0, np.array([1.0, 0.5j]), 0.6)

    assert _bad_hold([steady], [], 0.02, np.array([0.01])) == ""
    assert "unsteady (60% unexplained)" in _bad_hold([unsteady], [], 0.02, np.array([0.01]))


def test_the_camera_gets_the_measured_distance_only_when_it_is_a_sensible_one():
    given = []

    def head() -> None:
        return None

    head.use_distance = given.append
    for answer in ("62", "58,5 cm", "", "about arm's length", "6"):
        _use_distance(head, answer)

    assert given == pytest.approx([0.62, 0.585])


def test_something_moving_on_the_desk_silences_the_speakers_instead_of_running_away(tmp_path, capsys):
    folder, report, _ = rehearse(tmp_path, "something moved")

    assert "something changed since the speaker test" in report["stopped"]
    events = list(read_events(folder))
    last_play = [e for e in events if e["kind"] == "play"][-1]
    assert not np.any(last_play["commands"])
    assert any(e["kind"] == "runaway" for e in events)
    assert replay(folder)["different_plays"] == 0


def test_a_steady_desk_raises_no_warnings(tmp_path):
    _, report, _ = rehearse(tmp_path)

    assert report["speaker_level_change"] < 0.1 and report["speaker_change"] < 0.1
    assert report["audio_problems"] == 0


def test_a_low_hum_that_both_ears_hear_alike_is_not_taken_for_an_unmoved_phone() -> None:
    noise = 1.5 * np.exp(1.26j)  # about what both ears heard at 100 Hz
    left = [EarResponse(noise, np.array([0.0056, 0.0105j]))]
    right = [EarResponse(noise * 0.96, np.array([0.0105, 0.0056j]))]

    assert not _bad_hold(right, [left], 0.02, np.array([0.0005]))
    assert "same as for the other ear" in _bad_hold(left, [left], 0.02, np.array([0.0005]))


def test_a_phone_that_records_quietly_is_not_taken_for_a_covered_one() -> None:
    mac = np.array([0.0026])  # the Mac's microphone reads the noise 30 dB louder than the phone's browser does
    quiet = EarResponse(0.026, np.array([0.003, 0.001j]), 0.05)

    assert _bad_hold([quiet], [], 0.06, mac) == ""
    assert "did not hear the left speaker" in _bad_hold([EarResponse(0.0, np.array([0.0, 0.0j]), 0.0)], [], 0.06, mac)
