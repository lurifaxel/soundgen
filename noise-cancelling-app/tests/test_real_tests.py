"""All the real tests in one command: each step is summed up, and one that fails does not stop the next."""

import runpy
from pathlib import Path

real = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts" / "real_tests.py"))

SAID = {
    "scripts/delay_probe.py": "block   round trip\n   32        nan      nan      nan      none\n"
                              "  128      121.0    120.0    122.0      none\n  256      150.0    150.0    150.0      none\n",
    "scripts/compare_following.py": "without: 4.0 dB (middle of 3 checks)\nwith: 9.0 dB (middle of 3 checks)\n",
    "noise_cancelling.join_check": " 150 Hz: 30 times the room: holds\n",
}


def fake(failing: str = ""):
    def run(command: list, minutes: float, log: Path) -> tuple[bool, str]:
        name = next(name for name in SAID if name in command)
        return (False, "Traceback\nRuntimeError: no microphone\n") if name == failing else (True, SAID[name])

    return run


def test_every_step_is_summed_up(tmp_path) -> None:
    asked = []
    summary = real["main"]([], fake(), lambda: True, lambda: True, asked.append, tmp_path)

    assert summary["delay"] == ["shortest delay without dropouts: 121 ms, at blocks of 128"]
    assert summary["hum"][1].startswith("with: 9.0")
    assert summary["jbl"] == ["150 Hz: 30 times the room: holds"]
    assert len(asked) == 2 and "stop the hum" in asked[1].lower()
    (saved,) = tmp_path.glob("*/summary.txt")
    assert "with: 9.0" in saved.read_text()


def test_a_failed_step_does_not_stop_the_next(tmp_path) -> None:
    summary = real["main"](["--now"], fake("scripts/delay_probe.py"), lambda: True, lambda: False, None, tmp_path)

    assert summary["delay"][0].startswith("FAILED: RuntimeError: no microphone")
    assert summary["hum"][0].startswith("without:")
    assert summary["jbl"] == ["skipped: the JBL is not connected"]


def test_the_real_step_runs_a_command_and_keeps_what_it_says(tmp_path) -> None:
    well, said = real["step"](["python3", "-c", "print('hello')"], 1.0, tmp_path / "log.txt")

    assert well and said == "hello\n" == (tmp_path / "log.txt").read_text()
