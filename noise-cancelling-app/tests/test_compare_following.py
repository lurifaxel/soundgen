"""The comparison of following with and without `--continuous` adds up what the runs found."""

import runpy
from pathlib import Path

compare = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts" / "compare_following.py"))


def found(db: float, followed: str) -> dict:
    return {"checks_db": [db], "steady_db": [db + 1], "tones_db": [(102, db), (240, None)], "followed": followed,
            "report": "r"}


def test_each_way_gets_the_middle_of_its_checks(capsys) -> None:
    ran = []

    def run(options: tuple, more: list) -> dict:
        ran.append(options)
        on = options == ("--continuous",)
        return found(8.0 if on else 3.0, "continuously" if on else "as today")

    compare["main"]([], run)

    said = capsys.readouterr().out
    assert "without: 3.0 dB over the whole check, 4.0 with" in said and "with: 8.0 dB" in said
    assert "240 Hz silent" in said and "nothing" not in said and ran == [("--no-continuous",), ("--continuous",)]


def test_twice_runs_both_again_the_other_way_round() -> None:
    ran = []

    def run(options: tuple, more: list) -> dict:
        ran.append((options, more))
        return found(5.0, "as today")

    compare["main"](["--twice"], run)

    assert [options for options, more in ran] == [("--no-continuous",), ("--continuous",), ("--continuous",),
                                             ("--no-continuous",)]
    assert all(more == [] for _, more in ran)
