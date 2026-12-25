import numpy as np
import pytest

from noise_cancelling.first_run import rehearsal
from noise_cancelling.first_run.outlook import MUCH, call, expected_db, self_over_noise, self_warning, verdict
from noise_cancelling.first_run.run import main
from noise_cancelling.solve.ear_aim import EarResponse, Reference


def test_an_ear_the_speakers_barely_reach_is_expected_to_gain_little() -> None:
    noise = np.array([1.0 + 0j])
    strong = [EarResponse(1.0, np.array([0.1, 0.0]))]
    weak = [EarResponse(1.0, np.array([0.0, 0.01]))]

    left, right = expected_db([strong, weak], noise, limit=200.0)
    assert left == right == MUCH

    left, right = expected_db([strong, weak], noise, limit=25.0 / 2.0)  # the right ear needs 100

    assert left == MUCH
    assert right == pytest.approx(-20.0 * np.log10(1 - 0.01 * 12.5))
    assert "speakers, too weak" in verdict("right", right, 1.0)
    assert "something else" in verdict("left", left, 3.0)
    assert "about what" in verdict("left", left, 15.0)


def test_a_pass_needs_every_reading_at_the_goal() -> None:
    assert call(9.0, [8.0, 9.0, 11.0]).startswith("passes")
    assert call(9.0, [5.0, 9.0, 14.0]).startswith("too close")
    assert call(3.0, [2.0, 3.0, 7.0]).startswith("below")


def test_anti_tones_far_louder_than_the_noise_at_the_mac_are_warned_of() -> None:
    """The numbers of the run of 10:35 (3 times, ran) and of the same desk with the noise low enough for the cap."""
    paths = [[0.0152 + 0.000988j, 0.0146 - 0.00276j], [0.00891 + 0.0124j, 0.0137 + 0.0121j]]
    ears = [[EarResponse(ratio, np.array(path))] for ratio, path in zip((0.0991 - 0.538j, 1.69 + 0.485j), paths, strict=True)]
    mac = [Reference(np.array([-0.00494 + 0.04j, 0.00274 + 0.0032j]), 0.0)]

    capped = self_over_noise(ears, mac, np.array([4.08e-4]), 0.06)
    free = self_over_noise(ears, mac, np.array([1.0e-4]), 0.06)

    assert self_warning(capped) == "" and "14 times louder" in self_warning(free)


def test_with_several_tones_the_result_says_what_became_of_the_whole(tmp_path, monkeypatch):
    monkeypatch.setattr(rehearsal, "TONES_HZ", (100.0, 200.0, 300.0))

    folder = main(["--rehearse", "--hold-sec", "5", "--max-tones", "3", "--sessions", str(tmp_path)],
                  ask=lambda prompt: "")

    summary = (folder / "summary.txt").read_text()
    assert "All 3 tones as ears weigh them:" in summary and "300 Hz" in summary
