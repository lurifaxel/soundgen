"""The one sitting: each step is summed up, one that fails does not stop the next, and the noise is stopped."""

import runpy
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "real_tests.py"
real = runpy.run_path(str(SCRIPT))

RUN = "sound delay 0.19 s\nRESULT: PASS: 150.0 Hz played from 12 s\n"
SAID = {
    "scripts/delay_probe.py": "  128      121.0    120.0    122.0      none\n  256  150.0    150.0    150.0      none\n",
    "scripts/always_on.py": RUN,
    "scripts/phone_beside.py": "RESULT: PASS: 8.0 dB quieter at the phone\n",
    "scripts/compare_following.py": "taking 186 ms from speakers to microphone\nwithout: 4.0 dB\nwith: 9.0 dB\n",
    "mac/build_app.sh": "built Quiet.app\n",
    "mac/build/Quiet.app/Contents/MacOS/Quiet": "playing against: 120 Hz\nDONE: Quieting 120 Hz. \n",
    "noise_cancelling.join_check": " 150 Hz: 30 times the room: holds\n",
}


class FakePlayer:
    def __init__(self) -> None:
        self.playing, self.played = None, []

    def play(self, noise) -> None:
        self.playing = noise
        self.played.append(noise)

    def stop(self) -> None:
        self.playing = None


def fake(player: FakePlayer, failing: str = ""):
    def run(command: list, minutes: float, log: Path) -> tuple[bool, str]:
        name = next(name for name in SAID if name in command)
        assert (player.playing is None) == (name in ("scripts/delay_probe.py", "mac/build_app.sh", "noise_cancelling.join_check"))
        return (False, "RuntimeError: no microphone\n") if name == failing else (True, SAID[name])

    return run


def sitting(tmp_path, argv, player, failing="", ready=True, jbl=False, answers=None):
    hands = []
    said = iter(answers or [])
    summary = real["main"](argv, fake(player, failing), lambda: ready, lambda: jbl, lambda words: next(said, ""),
                           tmp_path, player, hands.append, lambda folder: ("PASS: the hosted page connected", None), tmp_path / "settings.json")
    return summary, hands


def test_the_part_that_needs_nobody(tmp_path) -> None:
    player = FakePlayer()
    (tmp_path / "settings.json").write_text("[]")
    summary, hands = sitting(tmp_path, ["--unattended"], player, jbl=True)
    assert not (tmp_path / "settings.json").exists() and list(tmp_path.glob("settings-before-*.json"))

    assert summary["delay"] == ["shortest delay without dropouts: 121 ms, at blocks of 128"]
    assert summary["new tone"] == summary["kept tone"] == RUN.splitlines()
    assert summary["hum"][-1] == "delay taken: 186 ms"
    assert summary["mac app"] == ["PASS: playing against 120 Hz", "DONE: Quieting 120 Hz. "]
    assert summary["jbl"] == ["150 Hz: 30 times the room: holds"]
    assert not hands and player.playing is None and player.played == [150.0, 150.0, 150.0, "machine-hum-120Hz.wav", 120.0]
    (saved,) = tmp_path.glob("*/summary.txt")
    assert "with: 9.0" in saved.read_text()


def test_a_failed_step_and_no_phone_do_not_stop_the_rest(tmp_path) -> None:
    summary, _ = sitting(tmp_path, ["--unattended"], FakePlayer(), "scripts/always_on.py", ready=False)

    assert summary["new tone"][0].startswith("FAILED: RuntimeError: no microphone")
    assert summary["hum"][0].startswith("SKIPPED")
    assert summary["delay"][0].startswith("shortest")


def test_the_part_that_needs_you_keeps_the_answers(tmp_path) -> None:
    player = FakePlayer()
    summary, hands = sitting(tmp_path, ["--ears"], player, answers=["", "no", "yes", "yes", "no", "y"])

    assert summary["ears"] == ["onset: no", "quieter: yes", "moved: yes", "dip: no"]
    assert [command[1:] for command in hands] == [["scripts/always_on.py"],
                                                  ["-m", "noise_cancelling.see.ruler_check", "--save-video"]]
    assert player.playing is None


def test_it_says_so_when_the_other_mac_does_not_answer(tmp_path) -> None:
    class Gone(FakePlayer):
        def stop(self) -> None:
            raise OSError("no route")

    with pytest.raises(SystemExit, match="Player.command"):
        sitting(tmp_path, [], Gone())


def test_the_real_step_runs_a_command_and_keeps_what_it_says(tmp_path) -> None:
    well, said = real["step"](["python3", "-c", "print('hello')"], 1.0, tmp_path / "log.txt")

    assert well and said == "hello\n" == (tmp_path / "log.txt").read_text()
