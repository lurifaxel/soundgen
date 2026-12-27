"""The comparison of following with and without `--continuous` adds up what the runs found."""

import runpy
from pathlib import Path

compare = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts" / "compare_following.py"))


def test_each_way_gets_the_middle_of_its_checks(capsys) -> None:
    def run(options: tuple, more: list) -> dict:
        found = [8.0, 9.0] if options else [3.0, 4.0]
        return {"checks_db": found, "followed": "continuously" if options else "as today", "report": "r"}

    compare["main"]([], run)

    said = capsys.readouterr().out
    assert "without: 3.5 dB (middle of 2 checks)" in said and "with: 8.5 dB" in said and "nothing" not in said


def test_a_close_result_is_measured_once_more() -> None:
    ran = []

    def run(options: tuple, more: list) -> dict:
        ran.append(options)
        return {"checks_db": [5.0], "followed": "continuously" if options else "as today", "report": "r"}

    compare["main"]([], run)

    assert ran == [(), ("--continuous",), ("--continuous",), ()]
