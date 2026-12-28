"""The user window draws what the sound side prints, and types what its buttons say."""

from __future__ import annotations

import io
import json
import time

import pytest

from noise_cancelling.see.debug_view import DebugView
from noise_cancelling.user_mode.run import SCREEN_LINE
from noise_cancelling.window.live import CAMERA_LINE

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


def test_screens_buttons_the_code_and_the_camera() -> None:
    pytest.importorskip("segno")
    Image = pytest.importorskip("PIL.Image")
    try:
        from noise_cancelling.user_mode.window import UserWindow

        window = UserWindow([], start=FakeRun, server=lambda: None)
    except tk.TclError as problem:
        pytest.skip(f"no display: {problem}")
    out = io.BytesIO()
    Image.new("RGB", (1280, 720), "gray").save(out, format="JPEG")
    jpeg, pictures = out.getvalue(), DebugView(open_page=False)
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

        window.toggle_view()
        window.update()
        assert window.winfo_width() > 1000 and window.view.cget("text").startswith("Waiting")
        run.lines = [f"{CAMERA_LINE}{pictures.url}"]
        window.poll()
        with pictures._changed:
            pictures._latest = jpeg
            pictures._changed.notify_all()
        deadline = time.monotonic() + 10
        while not window.view.cget("image") and time.monotonic() < deadline:
            window.update()
        assert window.view.cget("image")
        window.toggle_view()
        window.update()
        assert window.winfo_width() == 560 and window.view.pictures is None

        window.view.off, window.view.line = True, ""  # a run by ear has no camera to wait for
        window.toggle_view()
        assert "off" in window.view.cget("text")
        window.toggle_view()

        run.over = True
        window.poll()
        assert window.screen["screen"] == "stopped"
        window.press("again")
        assert window.run is not run
    finally:
        window.close()
        pictures.close()


def test_opened_plainly_it_is_on_at_once_and_improve_goes_on_to_tuning() -> None:
    try:
        from noise_cancelling.user_mode.window import UserWindow

        class Stops(FakeRun):
            def __init__(self, command: list[str]) -> None:
                super().__init__(command)
                self.command = command

            def stop(self) -> None:
                self.over = True

        window = UserWindow([], always=True, start=Stops, server=lambda: None)
    except tk.TclError as problem:
        pytest.skip(f"no display: {problem}")
    try:
        first = window.run
        assert any(word.endswith("always_on.py") for word in first.command)
        first.lines.append(SCREEN_LINE + json.dumps({"state": "cancelling", "tones": [{"hz": 100, "db_quieter": None}]}))
        window.poll()
        assert window.heading.cget("text") == "Cancelling" and "100 Hz hum" in window.words.cget("text")
        assert [button.cget("text") for button in window.buttons.winfo_children()][1] == "Turn off"
        window.press("improve")
        assert first.over and first.sent == []
        window.poll()
        assert window.run is not first and "noise_cancelling.user_mode.run" in window.run.command
    finally:
        window.close()


def test_the_phone_is_put_beside_the_head_while_always_on_still_plays() -> None:
    try:
        from noise_cancelling.user_mode.window import UserWindow

        class Stops(FakeRun):
            def __init__(self, command: list[str]) -> None:
                super().__init__(command)
                self.command = command

            def stop(self) -> None:
                self.over = True

        ready = [False]
        window = UserWindow([], always=True, start=Stops, server=lambda: None,
                            phone=(lambda: ready[0], lambda: "https://192.168.1.2:8443/?k=abc"))
    except tk.TclError as problem:
        pytest.skip(f"no display: {problem}")
    try:
        first = window.run
        window.press("beside")
        assert window.screen["screen"] == "phone" and window.code.find_all()
        ready[0] = True
        window._place()
        assert window.screen["screen"] == "beside" and not first.over  # still cancelling
        first.lines.append(SCREEN_LINE + json.dumps({"state": "cancelling"}))
        window.poll()
        assert window.screen["screen"] == "beside"
        window.press("back")
        assert window.heading.cget("text") == "Cancelling"
        window.press("beside")
        window.press("placed")
        window.poll()
        assert "--beside" in window.run.command and first.over
        window.press("automatic")
        window.poll()
        assert any(word.endswith("always_on.py") for word in window.run.command)
    finally:
        window.close()


def test_every_screen_with_sound_can_be_turned_off() -> None:
    try:
        from noise_cancelling.user_mode.window import UserWindow

        class Stops(FakeRun):
            def stop(self) -> None:
                self.over = True

        window = UserWindow([], start=Stops, server=lambda: None)
    except tk.TclError as problem:
        pytest.skip(f"no display: {problem}")
    try:
        run = window.run
        run.say("listening", [])
        window.poll()
        assert [button.cget("text") for button in window.buttons.winfo_children()] == ["Turn off"]
        window.press("stop")
        assert run.over and window.screen["screen"] == "stopped"
        run.say("quiet", [])
        window.poll()
        assert window.screen["screen"] == "stopped"
        window.press("automatic")  # after the run has gone, at once
        assert window.run is not run and window.mode == "always"
    finally:
        window.close()
