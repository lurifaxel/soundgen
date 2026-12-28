"""The unattended runs: the level from one reading, keys into a program's terminal, and what a log shows."""

import sys

import numpy as np

from scripts import home_runs as runs


def _tone(amplitude: float, hz: float, seconds: float = 2.0) -> np.ndarray:
    return amplitude * np.sin(2 * np.pi * hz * np.arange(int(seconds * runs.RATE)) / runs.RATE)


def test_one_soft_reading_gives_the_volume_for_the_tone() -> None:
    soft = _tone(10 ** (-62 / 20), 100.0)
    tone_db, a_db = runs.levels(soft, np.zeros(soft.size))
    assert abs(tone_db + 62) < 1
    volume, why = runs.volume_for(tone_db, a_db)
    assert 30 <= volume <= 33  # 12 dB up from 8
    assert why == "its tone is strong enough"


def test_a_sound_that_would_be_too_loud_stays_softer() -> None:
    volume, why = runs.volume_for(tone_db=-80.0, a_db=-70.0)
    assert volume == 10 and why == "any louder would be too loud"
    assert runs.volume_for(tone_db=-99.0, a_db=-120.0)[0] == runs.LOUDEST


def test_keys_reach_the_program_as_from_a_terminal(tmp_path) -> None:
    echo = "import sys,tty; tty.setcbreak(0); print('ready', flush=True)\nwhile (k := sys.stdin.read(1)) != 'q': print('got', k, flush=True)"
    assert runs.drive([sys.executable, "-c", echo], tmp_path / "screen.txt", seconds=1.5, presses=[(0.7, b"y")]) == 0
    assert "got y" in (tmp_path / "screen.txt").read_text()


def test_the_summary_says_what_was_taken_and_when_it_played() -> None:
    def second(t, size):
        return {"kind": "second", "t": t, "tones": [{"command": {"complex": [size, 0.0]}}]}

    found = runs.summary([
        {"kind": "tested", "t": 17.0, "hz": 150.0, "bad": ""},
        second(16.0, 0.0), second(18.0, 0.01), second(19.0, 0.0),
        {"kind": "spoiled", "t": 19.5, "why": "the sound stalled"},
    ])
    assert found["taken_hz"] == [150.0] and found["playing_from_sec"] == 18
    assert found["playing_share_after"] == 0.5 and found["interrupted"] == ["the sound stalled"]


def test_the_run_judges_itself_where_always_on_can(tmp_path) -> None:
    script = tmp_path / "always_on.py"
    script.write_text("")
    assert "--expect" not in runs.command_for(150.0, 60, script)
    script.write_text('add_argument("--expect")')
    assert runs.command_for(150.0, 60, script)[-4:] == ["--seconds", "60", "--expect", "150"]


def test_the_phone_says_how_much_quieter_the_tone_got() -> None:
    off, on = _tone(0.01, 150.0), _tone(0.0025, 150.0)
    found = runs.quieter_at_phone({"on": (on, runs.RATE), "off": (off, runs.RATE)}, 150.0)
    assert abs(found["quieter_db"] - 12) < 0.5
    assert "skipped" in runs.quieter_at_phone({"on": RuntimeError("no sound")}, 150.0)


def test_something_can_run_beside_the_program(tmp_path) -> None:
    done = []
    program = "import time; time.sleep(1.0)"
    runs.drive([sys.executable, "-c", program], tmp_path / "screen.txt", 5.0, [], [(0.2, lambda: done.append(1))])
    assert done == [1]


def test_the_two_ways_are_listed_by_tone() -> None:
    screen = ("at the phone: 8.0 dB quieter with the anti-tone on, 5 s after it began\n"
              "at the phone: 10.0 dB quieter with the anti-tone on, 20 s after it began\n"
              "RESULT: PASS: 9.0 dB quieter at the phone\nsaved x\n")
    said = runs.beside_said(screen)
    assert said == {"quieter_db": 9.0, "result": "RESULT: PASS: 9.0 dB quieter at the phone"}
    assert "without a result" in runs.beside_said("Traceback")["result"]
    lines = runs.compared([{"noise": 150.0, "phone": {"quieter_db": 4.0}, "beside": said},
                           {"noise": 100.0, "phone": "none answered", "beside": None}])
    assert lines == ("150 Hz: always-on 4.0 dB, phone beside 9.0 dB\n"
                     "100 Hz: always-on not measured, phone beside not measured")


def test_talk_during_the_reading_does_not_turn_a_tone_down() -> None:
    sound = _tone(10 ** (-66 / 20), 150.0) + _tone(10 ** (-40 / 20), 1500.0)  # the tone, and someone else
    volume, why = runs.volume_for(*runs.heard(sound, np.zeros(sound.size), 150.0))
    assert 35 <= volume <= 55, why  # not the 1 that the talk alone would give
