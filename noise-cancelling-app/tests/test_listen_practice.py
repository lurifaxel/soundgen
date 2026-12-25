"""The listening mode on the practice desk, where the listener goes by what is at their ears."""

from __future__ import annotations

import multiprocessing

import pytest

from noise_cancelling.practice.run import run_scenario


@pytest.mark.parametrize("name", ["listen", "listen-stall"])
def test_a_listener_who_hears_it_gets_every_round_right(tmp_path, name):
    with multiprocessing.get_context("spawn").Pool(1) as pool:  # a practice run replaces the clock and hardware
        result = pool.apply(run_scenario, (name, tmp_path))

    assert result["ended"] == "ran to the end"
    assert result["listening"] == "8/8" and result["switches"] == 2
