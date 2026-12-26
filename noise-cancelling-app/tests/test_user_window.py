"""The user window draws what the sound side prints, and types what its buttons say."""

from __future__ import annotations

import json

import pytest

from noise_cancelling.user_mode.run import SCREEN_LINE

tk = pytest.importorskip("tkinter")


class FakeRun:
    stopping_since = None

    def __init__(self, command: list[str]) -> None:
        self.lines: list[str] = []
        self.sent: list[str] = []
        self.over = False

    def output(self) -> list[str]:
        lines, self.lines = self.lines, []
        return lines

    def say(self, screen: str, buttons: list, **more) -> None:
        content = {"screen": screen, "title": screen, "text": "words", "buttons": buttons, **more}
        self.lines.append(SCREEN_LINE + json.dumps(content))

    def ended(self) -> bool:
        return self.over

    def overdue(self) -> None:
        pass

    def running(self) -> bool:
        return False

    def send(self, line: str) -> None:
        self.sent.append(line)


def test_screens_buttons_and_the_code() -> None:
    pytest.importorskip("segno")
    try:
        from noise_cancelling.user_mode.window import UserWindow

        window = UserWindow([], start=FakeRun, server=lambda: None)
    except tk.TclError as problem:
        pytest.skip(f"no display: {problem}")
    try:
        run = window.run
        run.say("phone", [], qr="https://192.168.1.2:8443/?k=abc")
        window.poll()
        assert window.code.find_all() and window.address.cget("text").startswith("https://")

        run.say("quiet", [["Turn off", "t"], ["Measure again", "m"]])
        window.poll()
        assert [button.cget("text") for button in window.buttons.winfo_children()] == ["Turn off", "Measure again"]
        window.press("t")
        assert run.sent == ["t"]

        run.over = True
        window.poll()
        assert window.screen["screen"] == "stopped"
        window.press("again")
        assert window.run is not run
    finally:
        window.close()
