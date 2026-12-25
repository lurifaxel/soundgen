import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import unattended_run  # noqa: E402


def series(tmp_path, monkeypatch, outcome) -> list[tuple[str, list[str]]]:
    ran = []

    def one_run(args, name, options):
        ran.append((name, options))
        return outcome(name)

    monkeypatch.setattr(unattended_run, "one_run", one_run)
    unattended_run.main(["--rehearse", "--out", str(tmp_path)])
    return ran


def test_a_quiet_room_gets_the_tests_that_need_no_tone(tmp_path, monkeypatch) -> None:
    def quiet(name):
        if name == "repeat":
            return f"stopped: {unattended_run.NOTHING_HEARD} 3 times", False, False
        return "finished", True, False

    ran = series(tmp_path, monkeypatch, quiet)

    assert [name for name, _ in ran] == ["repeat"] + ["pitch"] * 5 + ["stalls"]


def test_a_tone_in_the_room_keeps_the_macs_tones_off_it(tmp_path, monkeypatch) -> None:
    ran = series(tmp_path, monkeypatch, lambda name: ("finished; room 200.1 Hz; x", True, False))

    assert [name for name, _ in ran] == ["repeat"] * 3 + ["last"] + ["pitch"] * 5
    assert ["--max-tones", "1", "--mac-tone", "215"] in [options for _, options in ran]


def test_a_test_that_keeps_failing_is_given_up_and_the_next_one_runs(tmp_path, monkeypatch) -> None:
    ran = series(tmp_path, monkeypatch, lambda name: ("x", name != "repeat", False))

    assert [name for name, _ in ran][:3] == ["repeat", "repeat", "last"]
