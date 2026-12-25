import json
import sys
from pathlib import Path

from noise_cancelling.first_run.run import main

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import unattended_run  # noqa: E402


def test_one_ear_asks_nothing_and_hears_the_phone_several_times(tmp_path, monkeypatch) -> None:
    def nobody_is_there(*_):
        raise AssertionError("asked for Enter")

    monkeypatch.setattr("builtins.input", nobody_is_there)
    folder = main(["--one-ear", "--rehearse", "--checks", "2", "--sessions", str(tmp_path)])
    report = json.loads((folder / "report.json").read_text())

    assert [check["side"] for check in report["ears"]] == ["phone", "phone"]
    assert min(check["reduction_db"] for check in report["ears"]) > 6
    line, finished, runaway = unattended_run.line_for("repeat", [], folder / "report.json")
    assert finished and not runaway and "dB at the phone" in line


def test_the_series_ends_after_two_tests_that_did_not_finish(tmp_path, monkeypatch) -> None:
    ran = []
    monkeypatch.setattr(unattended_run, "one_run", lambda *a: ran.append(a) or ("x", False, False))

    assert unattended_run.main(["--rehearse", "--out", str(tmp_path)]) == 1
    assert len(ran) == 3  # two runs of the first test, and the only one of the next


def test_a_mac_low_on_battery_runs_nothing(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(unattended_run, "battery_left", lambda: 12)
    monkeypatch.setattr(unattended_run, "one_run", lambda *a: (_ for _ in ()).throw(AssertionError("ran")))

    assert unattended_run.main(["--rehearse", "--out", str(tmp_path)]) == 1
