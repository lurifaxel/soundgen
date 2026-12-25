"""The comparison of the Mac's microphone with microphones near the ears, on a few rooms."""

import numpy as np

from noise_cancelling import simulate_drift as drift


def test_drift_costs_the_macs_microphone_and_not_the_ear_microphones():
    rooms = [drift.room_paths(number, 100.0) for number in range(24)]
    gains = drift.predict(rooms, 100.0, drift.HUM)["pair beside head"]
    steady, drifted, ears = (np.median(gains[:, i]) for i in (0, 1, 2))
    assert drifted < steady
    assert ears > drifted
