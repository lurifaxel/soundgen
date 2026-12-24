"""The holds of a saved run can be worked out again from its events."""

from noise_cancelling.first_run.holds import holds
from noise_cancelling.first_run.run import main


def test_a_rehearsed_run_shows_both_holds_passing(tmp_path) -> None:
    folder = main(["--rehearse", "--hold-sec", "10", "--sessions", str(tmp_path)], ask=lambda prompt: "")

    found = holds(folder)

    assert [hold["side"] for hold in found] == ["left", "right"]
    assert all(hold["misfit"] < 0.3 and hold["tones"][0]["reach"] > 1.0 for hold in found)
