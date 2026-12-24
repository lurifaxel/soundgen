"""The guided run re-aiming from a camera, in the made-up room, with the camera going wrong."""

from __future__ import annotations

import json

import numpy as np
import pytest

from noise_cancelling.first_run.guide import Session
from noise_cancelling.first_run.rehearsal import SimulatedRig
from noise_cancelling.first_run.replay import replay
from noise_cancelling.first_run.run import main


def run(tmp_path, positions: int = 4) -> tuple:
    folder = main(["--rehearse", "--hold-sec", "10", "--positions", str(positions), "--sessions", str(tmp_path)],
                  ask=lambda prompt: "q" if prompt.startswith("Problem") else "")
    return folder, json.loads((folder / "report.json").read_text())


def gained(report: dict) -> float:
    return float(np.mean([ear["reduction_db"] - ear["not_reaimed_db"] for ear in report["ears_moved"]]))


def test_four_places_around_the_seat_are_enough_to_follow_a_move(tmp_path):
    folder, report = run(tmp_path)

    assert [p[:2] for p in report["positions_m"]] == [[0.08, 0.0], [-0.08, 0.0], [0.0, 0.08], [0.0, -0.08]]
    assert gained(report) > 1.5  # one made-up room; the gain differs much from ear to ear
    assert min(ear["reduction_db"] for ear in report["ears"]) > 6.0  # seated, where nothing was measured
    again = replay(folder)
    assert again["different_plays"] == 0 and again["calls_left"] == 0 and again["stopped"] == ""


def test_it_still_helps_with_a_camera_two_centimetres_off(tmp_path, monkeypatch):
    true = SimulatedRig.offset

    def offset(rig):
        # Wrong by a different amount at each place, and the same each time it looks there.
        place = tuple(int(v) for v in np.round(true(rig) * 100) + 100)
        return true(rig) + np.random.default_rng(place).normal(scale=0.012, size=3)

    monkeypatch.setattr(SimulatedRig, "offset", offset)

    _, report = run(tmp_path)

    for ear in report["ears_moved"]:
        assert ear["reduction_db"] > 6.0  # in one room it may gain or lose on the old aim; it stays far quieter


@pytest.mark.parametrize("seen", [None, np.array([0.3, 0.0, 0.0])], ids=["face lost", "far away"])
def test_when_the_camera_cannot_vouch_for_the_head_the_ears_are_left_as_they_were(tmp_path, monkeypatch, seen):
    true, ask = Session.offset, Session.prompt
    cancelling = []

    def prompt(session, words):
        cancelling.extend(["yes"] if "Put the phone down" in words else [])
        return ask(session, words)

    monkeypatch.setattr(Session, "prompt", prompt)
    # Right while measuring; wrong from the moment the phone is put down.
    monkeypatch.setattr(Session, "offset", lambda session: seen if cancelling else true(session))

    _, report = run(tmp_path)

    for ear in report["ears"]:
        assert abs(ear["reduction_db"]) < 1.0  # silent: neither quieter nor louder


def test_a_phone_that_hides_your_face_during_the_check_does_not_turn_the_anti_tones_off(tmp_path, monkeypatch):
    true, ask = Session.offset, Session.prompt
    checking = []

    def prompt(session, words):
        checking.extend(["yes"] if "again and press Enter" in words else [])
        return ask(session, words)

    monkeypatch.setattr(Session, "prompt", prompt)
    monkeypatch.setattr(Session, "offset", lambda session: None if checking else true(session))

    _, report = run(tmp_path)

    assert min(ear["reduction_db"] for ear in report["ears"]) > 6.0


def test_a_camera_that_never_sees_you_stops_the_run_before_the_ear_holds(tmp_path, monkeypatch):
    monkeypatch.setattr(Session, "offset", lambda session: None)

    _, report = run(tmp_path)

    assert report["stopped"] == "the camera" and "ear_responses" not in report
