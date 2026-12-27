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
    assert runs.drive([sys.executable, "-c", echo], tmp_path / "screen.txt", seconds=1.5, full_at=0.7) == 0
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
