"""User mode on the fake desk: the whole sound side, first as a new user and then again with no phone."""

from __future__ import annotations

import json
import threading
import time

import pytest
from fake_desk import Desk, FakePhone, SoundDevices

from noise_cancelling.phone.server.app import PhoneNoiseLabServer
from noise_cancelling.phone.server.handler import PhoneNoiseLabHandler
from noise_cancelling.phone.server.state import PhoneNoiseLabState
from noise_cancelling.play import devices, mac_audio
from noise_cancelling.user_mode import run as user_run
from noise_cancelling.user_mode.session import plain_reason

QUIET_FOR_SEC = 2.0


class Person:
    """Does what the screens say."""

    def __init__(self, desk: Desk) -> None:
        self.desk, self.screens, self.pressed, self.quiet_since = desk, [], False, None

    def see(self, screen: dict) -> None:
        self.screens.append(screen)
        self.pressed = False
        if screen["screen"] in ("left", "right"):
            self.desk.phone_at = screen["screen"]
        self.quiet_since = time.monotonic() if screen["screen"] == "quiet" else None

    def read(self) -> str | None:
        if self.quiet_since and time.monotonic() - self.quiet_since > QUIET_FOR_SEC:
            return "q"
        if not self.pressed and self.screens and ("It's there", "") in self.screens[-1]["buttons"]:
            self.pressed = True
            return ""
        return None

    def names(self) -> list[str]:
        return [screen["screen"] for screen in self.screens]


@pytest.fixture
def desk(tmp_path, monkeypatch):
    desk = Desk()
    sound = SoundDevices(desk)
    monkeypatch.setattr(devices, "sd", sound)
    monkeypatch.setattr(mac_audio, "sd", sound)
    monkeypatch.setattr(user_run, "APP_ROOT", tmp_path)
    (tmp_path / "server").mkdir()
    state = PhoneNoiseLabState(tmp_path / "server", "http://127.0.0.1:0", 48_000)
    server = PhoneNoiseLabServer(("127.0.0.1", 0), PhoneNoiseLabHandler, state)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    desk.url, desk.root = "http://{}:{}".format(*server.server_address), tmp_path
    yield desk
    server.shutdown()
    server.server_close()


def use(desk: Desk, monkeypatch) -> tuple[Person, dict]:
    """One start of the app, until the person closes it."""
    person = Person(desk)
    monkeypatch.setattr(user_run, "show", person.see)
    args = user_run.parse(["--no-camera", "--server-url", desk.url, "--server-root", str(desk.root)])
    before = set((desk.root / "runs" / "user").glob("*/report.json"))
    user_run.run(args, person.read)
    [report] = set((desk.root / "runs" / "user").glob("*/report.json")) - before
    return person, json.loads(report.read_text())["hassle"]


def test_a_new_user_holds_the_phone_at_each_ear_and_later_needs_no_phone(desk, monkeypatch) -> None:
    phone = FakePhone(desk, desk.url)
    try:
        first, hassle = use(desk, monkeypatch)
    finally:
        phone.close()

    assert first.names() == ["listening", "found", "testing", "left", "right", "quiet"], first.screens
    assert not hassle["turned_itself_off"] and hassle["seconds_to_quiet"] and not hassle["reused_saved_ears"]

    again, hassle = use(desk, monkeypatch)  # the phone is gone

    assert again.names() == ["quiet"], again.screens  # no test tones to announce on a saved start
    assert hassle["reused_saved_ears"] and not hassle["steps"], hassle
    assert again.screens[-1]["text"] == "Nothing else to do."


def test_with_no_hum_it_waits_and_starts_by_itself(desk, monkeypatch) -> None:
    listened = iter([None, None, 150.0])
    monkeypatch.setattr(user_run, "steady_hum", lambda mac: next(listened))
    person = Person(desk)

    monkeypatch.setattr(user_run, "show", person.see)

    assert user_run.wait_for_hum(None, person.read)

    assert person.names() == ["listening", "waiting", "found"], person.screens


def test_the_reasons_for_stopping_are_in_plain_words() -> None:
    assert plain_reason("no steady tone to cancel") == "I can't hear a steady hum any more."
