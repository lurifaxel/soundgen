"""Bed mode: the night's limits, and the whole sound side on the fake desk with one ear measured."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest
from fake_desk import FakePhone
from test_user_mode import Person, desk  # noqa: F401

from noise_cancelling.first_run.checks import Runaway
from noise_cancelling.live_ears import LiveEars
from noise_cancelling.solve.ear_follow import FOLLOWING, SILENT
from noise_cancelling.solve.night import DUCKED, START, NightLevel
from noise_cancelling.user_mode import run as user_run
from noise_cancelling.user_mode.bed import TRIES, WAIT_SEC, BedSession


class Follower:
    def __init__(self) -> None:
        self.state, self.aim, self.limit, self.night_gain = FOLLOWING, np.array([2.0, 1.0j]), 0.06, 0.0


def test_the_anti_tone_fades_in_slowly_and_down_on_a_rustle() -> None:
    now = [0.0]
    night, follower = NightLevel(lambda: now[0]), Follower()

    def run_for(seconds: float, other: float = 1.0) -> float:
        for _ in range(int(seconds / 0.6)):
            now[0] += 0.6
            night.step([follower], other)
        return follower.night_gain

    assert run_for(1.2) < START + 0.1
    assert run_for(40.0) == 1.0
    now[0] += 0.6
    night.step([follower], 10.0)  # a rustle
    assert run_for(3.0) == DUCKED and night.rustles == 1
    assert run_for(60.0) == 1.0
    follower.state = SILENT  # the hum stopped: the next one fades in again
    assert run_for(1.2) <= START


def test_a_hum_read_as_louder_cannot_make_the_anti_tone_much_louder() -> None:
    follower = Follower()
    NightLevel(lambda: 0.0).limit([follower], np.array([0.004]))

    assert follower.limit == 1.5 * 2.0 * 0.004


def test_in_bed_only_the_upper_ear_is_measured_and_later_no_phone_is_needed(desk, monkeypatch) -> None:  # noqa: F811
    def use() -> tuple[Person, dict]:
        person = Person(desk)
        keys = ["l"]
        read = person.read
        monkeypatch.setattr(user_run, "show", person.see)
        args = user_run.parse(["--bed", "--no-camera", "--server-url", desk.url, "--server-root", str(desk.root)])
        before = set((desk.root / "runs" / "user").glob("*/report.json"))
        user_run.run(args, lambda: keys.pop() if keys and person.screens else read())
        [report] = set((desk.root / "runs" / "user").glob("*/report.json")) - before
        return person, __import__("json").loads(report.read_text())["hassle"]

    phone = FakePhone(desk, desk.url)
    try:
        first, hassle = use()
    finally:
        phone.close()

    assert first.names() == ["which_ear", "listening", "found", "testing", "left", "quiet"], (first.screens, hassle)
    assert hassle["bed"] == "left" and hassle["seconds_to_quiet"] and not hassle["turned_itself_off"], hassle
    assert first.screens[-1]["text"].endswith("Sleep well.")
    assert (desk.root / "runs" / "user" / "bed-left.json").is_file()
    assert not (desk.root / "runs" / "user" / "ears.json").exists()

    again, hassle = use()  # the phone is gone

    assert again.names() == ["which_ear", "quiet"], (again.screens, hassle)
    assert hassle["reused_saved_ears"], hassle


def test_after_turning_over_one_key_switches_to_the_other_ear(desk, monkeypatch) -> None:  # noqa: F811
    person = Person(desk)
    pressed = []

    def read() -> str | None:
        quiet = person.names().count("quiet")
        if not person.screens:
            return None
        if not pressed:
            pressed.append("l")
            return "l"
        if quiet > len(pressed) - 1 and len(pressed) < 3 and person.screens[-1]["screen"] == "quiet":
            pressed.append("x")  # turned over, and then back
            return "x"
        return person.read()

    monkeypatch.setattr(user_run, "show", person.see)
    args = user_run.parse(["--bed", "--no-camera", "--server-url", desk.url, "--server-root", str(desk.root)])
    phone = FakePhone(desk, desk.url)
    try:
        user_run.run(args, read)
    finally:
        phone.close()

    names = person.names()
    assert [n for n in names if n in ("left", "right", "quiet")] == ["left", "quiet", "right", "quiet", "quiet"], names
    assert (desk.root / "runs" / "user" / "bed-right.json").is_file()


def test_after_the_safety_stop_it_waits_and_starts_again_but_not_for_ever(monkeypatch) -> None:
    now, shown = [0.0], []

    def stops(*_) -> str:
        raise Runaway("the noise seemed to grow")

    monkeypatch.setattr(LiveEars, "_follow", stops)
    session = BedSession(None, None, SimpleNamespace(set=lambda *a: None, set_balance=lambda *a: None), side="l",
                         try_again=True, show=shown.append, phone_ready=lambda: True, address=lambda: "",
                         read=lambda: None, clock=lambda: now[0], sleep=lambda s: now.__setitem__(0, now[0] + s))
    session.noise_level = np.zeros(0)

    for tries in range(1, TRIES + 1):
        before = now[0]
        assert session._follow(None, []) == "ears"
        assert now[0] - before >= WAIT_SEC * 2 ** (tries - 1) and session.tries == tries
    with pytest.raises(Runaway):  # and then it stays off, as by day
        session._follow(None, [])
    assert [screen["screen"] for screen in shown] == ["paused"] * TRIES
