"""A phone that stops sending, and a phone server started twice."""

from __future__ import annotations

import os

from test_live import Desk

from noise_cancelling.live import Live, live
from noise_cancelling.phone.client import PhoneGone
from noise_cancelling.phone.web import running


class Sleeper(Desk):
    """A phone whose page reports once a second, except from 8 to 30 s, and loses the first recording."""

    def __init__(self) -> None:
        super().__init__()
        self.lost = False

    def record(self, label: str, seconds: float):
        if not self.lost:
            self.lost = True
            raise PhoneGone("raw capture listen was not uploaded")
        return super().record(label, seconds)

    def mic_meter(self) -> dict:
        away = 8.0 <= self.now < 30.0
        return {"is_streaming": True, "updated_at_ms": 8000 if away else round(self.now * 1000)}


def test_live_mode_falls_silent_without_the_phone_and_goes_on_when_it_is_back() -> None:
    desk, said = Sleeper(), []
    live(Live(desk, desk, tell=said.append, clock=desk.clock, sleep=desk.sleep), 60.0, lambda: None)
    assert sum("the phone stopped sending" in words for words in said) == 2, said
    assert sum("the phone is back" in words for words in said) == 2, said
    assert all(command == 0 for at, command in desk.commands if 16.0 < at < 29.0)
    assert desk.between(45.0, 60.0) > 20.0


def test_q_stops_the_wait_for_the_phone() -> None:
    desk, said = Sleeper(), []
    live(Live(desk, desk, tell=said.append, clock=desk.clock, sleep=desk.sleep), 60.0, lambda: "q")
    assert desk.now < 5.0 and "the phone is back" not in said


def test_a_second_start_leaves_the_running_server_alone(tmp_path, monkeypatch) -> None:
    ours, theirs = tmp_path / "ours", tmp_path / "theirs"
    for folder in (ours, theirs):
        folder.mkdir()
    running.remember(ours, "https://192.168.0.2:8443/?k=secret")
    log = theirs / "commands.jsonl"
    log.write_text("{}\n")
    monkeypatch.setattr(running, "_listening", lambda port: True)

    def server(folder):
        monkeypatch.setattr(running, "_state",
                            lambda port: {"run_dir_path": str(folder), "command_log_file": "commands.jsonl"})

    server(ours)
    assert "k=secret" in running.take_over(ours)
    assert running.take_over(ours, restart=True) is None
    server(theirs)
    assert "left alone" in running.take_over(ours)
    os.utime(log, (0, 0))
    assert running.take_over(ours) is None
