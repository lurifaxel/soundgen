"""The low-tone test on made-up speakers: it stops at the level that distorts, and never goes over the cap."""

import json

import numpy as np

from noise_cancelling import speaker_floor


def test_a_speaker_that_distorts_is_found_and_left_at_that_level(tmp_path) -> None:
    loudest = []

    def playrec(out: np.ndarray) -> np.ndarray:
        heard = out.sum(axis=1).astype(float)
        loudest.append(np.abs(heard).max())
        noise = np.random.default_rng(1).normal(0.0, 1e-4, heard.size)
        return 0.1 * np.clip(heard, -0.02, 0.02) + noise  # clips above 0.02

    saved = speaker_floor.main(["--out", str(tmp_path)], playrec=playrec)

    rows = json.loads(saved.read_text())
    assert {row["clean_up_to"] for row in rows} == {0.015}
    assert all(row["steps"][-1]["level"] == 0.03 for row in rows)
    assert max(loudest) <= max(speaker_floor.LEVELS)
