"""The practice desk takes first_run.py from start to finish, in a process of its own."""

import multiprocessing

from noise_cancelling.practice.run import run_scenario


def practice(name: str, tmp_path) -> dict:
    with multiprocessing.get_context("spawn").Pool(1) as pool:
        # No recordings, so that the result is the same everywhere.
        return pool.apply(run_scenario, (name, tmp_path), {"references": tmp_path / "none"})


def test_a_run_with_a_stall_in_an_ear_hold_reaches_cancelling(tmp_path) -> None:
    result = practice("stall-in-hold", tmp_path)

    assert result["reached_cancelling"] and result["ended"] == "ran to the end", result
    assert min(result["true_db"].values()) > 5, result
    assert "the sound stalls" in (tmp_path / "stall-in-hold.screen.txt").read_text()


def test_a_stall_while_cancelling_is_mended_and_the_run_finishes(tmp_path) -> None:
    result = practice("stall-while-cancelling", tmp_path)

    assert result["reached_cancelling"] and result["ended"] == "ran to the end", result
    assert min(result["app_db"].values()) > 5, result


def test_a_locked_phone_is_waited_for(tmp_path) -> None:
    result = practice("phone-locked", tmp_path)

    assert result["reached_cancelling"] and result["ended"] == "ran to the end", result
    screen = (tmp_path / "phone-locked.screen.txt").read_text()
    assert "Unlock it" in screen and "the phone answers again" in screen
    assert "Problem with the RIGHT ear hold: no calibration" not in screen
