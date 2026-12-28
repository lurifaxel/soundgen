"""What always-on says, as the window shows it."""

from __future__ import annotations

import json

from noise_cancelling.always_on.decide import Context
from noise_cancelling.always_on.rehearse_live import made_up
from noise_cancelling.always_on.tune import Store, Tuning
from noise_cancelling.always_on.ui import Report
from noise_cancelling.user_mode.always_screen import IMPROVE, NO, SLIDERS, YES, command, screen_of
from noise_cancelling.user_mode.beside import BESIDE


def test_cancelling_shows_the_hum_and_asks_whether_it_is_quieter() -> None:
    screen = screen_of({"state": "cancelling", "tones": [{"hz": 150.2, "db_quieter": 11.6}], "place": None,
                        "ask": True, "sliders": None, "buttons": [["Fine-tune", "f"]]})
    assert screen["screen"] == "quiet" and "150 Hz hum: about 12 dB quieter" in screen["text"]
    assert screen["buttons"] == [YES, NO, ("Turn off", "t"), BESIDE, IMPROVE]
    answered = screen_of({"state": "cancelling", "ask": False, "buttons": [["Fine-tune", "f"]]})
    assert answered["buttons"] == [BESIDE, SLIDERS, ("Turn off", "t"), IMPROVE]


def test_off_offers_on_and_listening_says_what_it_can_do() -> None:
    assert ("Turn on", "t") in screen_of({"state": "off"})["buttons"]
    assert "20 seconds" in screen_of({"state": "listening", "tones": []})["text"]


def test_its_sliders_are_the_windows_slider() -> None:
    screen = screen_of({"state": "cancelling", "buttons": [["Keep this", "y"]],
                        "sliders": {"title": "Slide", "text": "Step 1", "at": 0.3, "id": 4}})
    assert (screen["screen"], screen["slider"], screen["at"]) == ("slide", 4, 0.3)
    assert screen["buttons"] == [("Keep this", "y")]


def test_what_the_real_always_on_says_can_be_followed_from_listening_to_its_sliders(tmp_path) -> None:
    live = made_up({100.0: 0.004}, dead_hz=None)
    tuning, lines = Tuning(live.app, Store(tmp_path / "settings.json", "desk", "MacBookPro18,3")), []
    report = Report(live, tuning, "desk", lines.append)
    waiting: list[str] = []
    live.between = lambda: waiting and tuning.line(waiting.pop(0))
    screens = []
    for second in range(50):
        if second == 40:
            waiting.append(dict((label, line) for label, line in screens[-1]["buttons"])[SLIDERS[0]])
        live.step(Context(quieter=second == 30))
        report.send()
        screens.append(screen_of(json.loads(lines[-1][len("ui "):])))

    titles = [screen["title"] for screen in screens]
    assert titles[0] == "Listening" and "Cancelling" in titles
    assert any(YES in screen["buttons"] for screen in screens[:30]) and SLIDERS in screens[39]["buttons"]
    assert screens[-1]["screen"] == "slide" and screens[-1]["slider"]


def test_the_script_is_asked_to_go_on_without_an_end() -> None:
    assert "--ui" in command([]) and "--no-camera" in command(["--no-camera"])
