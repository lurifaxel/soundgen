"""Bed mode: the night's limits, and the whole sound side on the fake desk with one ear measured."""

from __future__ import annotations

import numpy as np
from fake_desk import FakePhone
from test_user_mode import Person, desk  # noqa: F401

from noise_cancelling.solve.ear_follow import FOLLOWING, SILENT
from noise_cancelling.solve.night import DUCKED, START, NightLevel
from noise_cancelling.user_mode import run as user_run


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
