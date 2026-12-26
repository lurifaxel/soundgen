"""The camera in its own process says where things are, and ends with the run."""

from __future__ import annotations

import time

import numpy as np
import pytest

from noise_cancelling.see.apart import WatchApart


class MadeUpWatch:
    phone_ever_seen = True

    def __init__(self) -> None:
        self.moved = 0.02

    def offset(self):
        return np.array([self.moved, 0.0, 0.0])

    def phone_from_ear(self, side: int):
        return np.array([0.0, 0.0, 0.03 * (side + 1)])

    def restart(self) -> None:
        self.moved = 0.0

    def close(self) -> None:
        pass


def made_up(folder, lid_deg, every_sec) -> MadeUpWatch:
    return MadeUpWatch()


def no_camera(folder, lid_deg, every_sec):
    raise RuntimeError("cannot open camera 0")


def until(check) -> bool:
    end = time.monotonic() + 5.0
    while not check() and time.monotonic() < end:
        time.sleep(0.02)
    return check()


def test_what_the_other_process_sees_arrives(tmp_path) -> None:
    watch = WatchApart(tmp_path, make=made_up)
    try:
        assert until(lambda: watch.offset() is not None)
        assert watch.phone_ever_seen and watch.phone_to_ear(1) == pytest.approx(0.06)
        watch.restart()
        assert until(lambda: watch.offset() is not None and watch.offset()[0] == 0.0)
    finally:
        watch.close()
    assert not watch._process.is_alive()


def test_without_a_camera_it_says_so(tmp_path) -> None:
    with pytest.raises(RuntimeError, match="cannot open camera"):
        WatchApart(tmp_path, make=no_camera)
