"""User mode on the fake desk: the whole sound side, first as a new user and then again with no phone."""

from __future__ import annotations

import json
import threading
import time

import fake_desk
import pytest
from fake_desk import Desk, FakePhone, SoundDevices

from noise_cancelling import live_ears_beside
from noise_cancelling.phone.server.app import PhoneNoiseLabServer
from noise_cancelling.phone.server.handler import PhoneNoiseLabHandler
from noise_cancelling.phone.server.state import PhoneNoiseLabState
from noise_cancelling.play import devices, mac_audio
from noise_cancelling.user_mode import run as user_run
from noise_cancelling.user_mode.session import FINE_TUNE, MEASURE_AGAIN, NO_PHONE, plain_reason

QUIET_FOR_SEC = 2.0


class Person:
    """Does what the screens say."""

    picks = ""  # how to tune it, where not the kept measurement or else the phone

    def __init__(self, desk: Desk) -> None:
        self.desk, self.screens, self.pressed, self.quiet_since = desk, [], False, None

    def see(self, screen: dict) -> None:
        self.screens.append(screen)
        self.pressed = False
        if screen["screen"] in ("left", "right"):
            self.desk.phone_at = screen["screen"]
        self.quiet_since = time.monotonic() if screen["screen"] == "quiet" else None

    def read(self) -> str | None:
        if self.screens and self.names()[-1] == "how":  # asked at each start: the kept measurement, else the phone
            keys = [key for _, key in self.screens[-1]["buttons"]]
            return self.picks or ("k" if "k" in keys else "p")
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


def use(desk: Desk, monkeypatch, meanwhile=None) -> tuple[Person, dict]:
    """One start of the app, until the person closes it."""
    person = Person(desk)

    def see(screen: dict) -> None:
        person.see(screen)
        if meanwhile:
            meanwhile(person, screen)

    monkeypatch.setattr(user_run, "show", see)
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

    assert first.names() == ["how", "listening", "found", "testing", "left", "right", "quiet"], first.screens
    assert not hassle["turned_itself_off"] and hassle["seconds_to_quiet"] and not hassle["reused_saved_ears"]

    again, hassle = use(desk, monkeypatch)  # the phone is gone

    assert again.names() == ["how", "quiet"], again.screens  # no test tones to announce on a saved start
    assert hassle["reused_saved_ears"] and not hassle["steps"], hassle
    assert again.screens[-1]["text"] == "Nothing else to do."

    monkeypatch.setattr(Person, "picks", "p")  # with the phone, although there is a measurement to use
    phone = FakePhone(desk, desk.url)
    try:
        anew, hassle = use(desk, monkeypatch)
    finally:
        phone.close()

    assert [n for n in anew.names() if n in ("left", "right")] == ["left", "right"], anew.screens
    assert not hassle["reused_saved_ears"], hassle


class Tuner(Person):
    """Still hears it on the saved ears, so slides twice."""

    def __init__(self, desk: Desk) -> None:
        super().__init__(desk)
        self.asked, self.step, self.lines = False, 0, []

    def see(self, screen: dict) -> None:
        super().see(screen)
        if screen["screen"] == "slide" and screen["slider"] != self.step:
            self.step, self.lines = screen["slider"], ["v 0.9", "v 0.6", "y"]

    def read(self) -> str | None:
        shown = self.screens[-1] if self.screens else {}
        if not self.asked and FINE_TUNE in shown.get("buttons", []):
            self.asked = True
            return "f"
        if shown.get("screen") == "slide":
            return self.lines.pop(0) if self.lines else None
        return super().read()


def test_two_slides_fine_tune_saved_ears_and_are_kept(desk, monkeypatch) -> None:
    monkeypatch.setattr(fake_desk, "HUM_HZ", fake_desk.HUM_HZ[:1])  # one tone: with more it is not offered
    monkeypatch.setattr(fake_desk, "HUM", {place: hum[:1] for place, hum in fake_desk.HUM.items()})
    phone = FakePhone(desk, desk.url)
    try:
        use(desk, monkeypatch)
    finally:
        phone.close()
    store = desk.root / "runs" / "user" / "ears.json"
    before = store.read_text()

    person = Tuner(desk)
    monkeypatch.setattr(user_run, "show", person.see)
    user_run.run(user_run.parse(["--no-camera", "--server-url", desk.url, "--server-root", str(desk.root)]),
                 person.read)

    assert [one["slider"] for one in person.screens if one["screen"] == "slide"][-1] == 2, person.screens
    assert person.screens[-1]["screen"] == "quiet" and MEASURE_AGAIN in person.screens[-1]["buttons"]
    assert store.read_text() != before


def test_a_buzz_of_three_tones_goes_the_same_way(desk, monkeypatch) -> None:
    """As `sounds/buzz-150Hz.wav`: 150, 300 and 450 Hz, each about half as strong as the one below."""
    levels = (1.0, 0.5, 0.3)
    monkeypatch.setattr(fake_desk, "HUM_HZ", (150.02, 300.04, 450.06))
    monkeypatch.setattr(fake_desk, "HUM", {
        place: tuple((size * share, angle + turn) for share, turn in zip(levels, (0.0, 0.7, -1.9), strict=True))
        for place, (size, angle) in (("mac", (0.008, 0.3)), ("left", (0.006, 2.0)), ("right", (0.007, -2.0)))})
    phone = FakePhone(desk, desk.url)
    try:
        first, hassle = use(desk, monkeypatch)
    finally:
        phone.close()
    again, saved = use(desk, monkeypatch)

    assert first.names() == ["how", "listening", "found", "testing", "left", "right", "quiet"], (first.screens, hassle)
    assert again.names() == ["how", "quiet"], (again.screens, saved)
    assert saved["reused_saved_ears"] and not saved["turned_itself_off"], saved

    desk.noise_on = 0.0  # opened before the buzz is on

    def switch_on(person: Person, screen: dict) -> None:
        desk.noise_on = 1.0 if screen["screen"] == "waiting" else desk.noise_on

    late, hassle = use(desk, monkeypatch, switch_on)

    assert late.names()[-1] == "quiet" and "waiting" in late.names(), (late.screens, hassle)
    assert hassle["reused_saved_ears"] and not hassle["turned_itself_off"], hassle


class NoPhone(Person):
    """Has no phone at hand. Says `answer` to "Is it quieter?", then slides and confirms after each step is shown."""

    answer = "n"

    def __init__(self, desk: Desk) -> None:
        super().__init__(desk)
        self.step, self.shown_at, self.lines = 0, 0.0, []

    def see(self, screen: dict) -> None:
        super().see(screen)
        if screen["screen"] == "slide" and screen["slider"] != self.step:
            self.step, self.shown_at = screen["slider"], time.monotonic()
            stop = 0.6 if screen["slider"] == 1 else screen["at"]  # the strength is left where it starts
            self.lines = ["v 0.2", "v 0.7", f"v {stop:.3f}", "y"]

    def read(self) -> str | None:
        shown = self.names()[-1] if self.screens else ""
        if shown == "phone" and not self.pressed:
            self.pressed = True
            return "e"
        if shown == "ask":
            return self.answer
        if shown == "slide":
            return self.lines.pop(0) if self.lines and time.monotonic() - self.shown_at > 0.5 else None
        return super().read()


def test_with_no_phone_it_asks_to_slide(desk, monkeypatch) -> None:
    monkeypatch.setattr(user_run, "phone_ready", lambda url: False)
    monkeypatch.setattr(user_run, "address", lambda: "https://mac.local:8443")
    person = NoPhone(desk)
    monkeypatch.setattr(user_run, "show", person.see)
    user_run.run(user_run.parse(["--no-camera", "--server-url", desk.url, "--server-root", str(desk.root)]),
                 person.read)

    names = person.names()
    assert names[:5] == ["how", "listening", "found", "testing", "phone"] and names[-1] == "quiet", person.screens
    assert [s["slider"] for s in person.screens if s["screen"] == "slide"] == [1, 2], person.screens
    [report] = (desk.root / "runs" / "user").glob("*/report.json")
    report = json.loads(report.read_text())
    assert [event["kind"] for event in report["by_ear"] if event["kind"] not in ("followed", "tones")] == ["start", "held", "slides", "quieter", "slid", "slid", "slid", "answer", "slid", "slid",
                                                      "slid", "answer"], report
    assert report["hassle"]["steps"][-1][1] == "no phone" and not report["hassle"]["turned_itself_off"]


def test_closing_the_window_keeps_what_was_done_by_ear(desk, monkeypatch) -> None:
    """The window closes with Ctrl+C to the run, in the middle of the session."""

    class Closes(NoPhone):
        def read(self) -> str | None:
            if self.screens and self.names()[-1] == "quiet":
                raise KeyboardInterrupt
            return super().read()

    monkeypatch.setattr(user_run, "phone_ready", lambda url: False)
    monkeypatch.setattr(user_run, "address", lambda: "https://mac.local:8443")
    person = Closes(desk)
    monkeypatch.setattr(user_run, "show", person.see)
    user_run.run(user_run.parse(["--no-camera", "--server-url", desk.url, "--server-root", str(desk.root)]),
                 person.read)
    [report] = (desk.root / "runs" / "user").glob("*/report.json")
    report = json.loads(report.read_text())
    assert [event["kind"] for event in report["by_ear"]].count("answer") == 2, report
    assert report["hassle"]["steps"][-1][1] == "no phone"


def test_the_phone_still_on_it_can_be_left_out_at_the_ear_or_from_the_start(desk, monkeypatch) -> None:
    class AtTheEar(NoPhone):
        def read(self) -> str | None:
            if not self.pressed and self.screens and self.names()[-1] == "left":
                self.pressed = True
                assert NO_PHONE in self.screens[-1]["buttons"], self.screens
                return "e"
            return super().read()

    for options, person, shown in (([], AtTheEar(desk), ["left"]), (["--by-ear"], NoPhone(desk), [])):
        phone = FakePhone(desk, desk.url)
        monkeypatch.setattr(user_run, "show", person.see)
        try:
            user_run.run(user_run.parse(["--no-camera", "--server-url", desk.url, "--server-root", str(desk.root),
                                         *options]), person.read)
        finally:
            phone.close()
        names = person.names()
        assert [n for n in names if n in ("phone", "left", "right")] == shown and names[-1] == "quiet", names
        assert names.count("slide") == 2, names


def test_each_start_offers_sliders_or_the_phone_also_with_ears_saved(desk, monkeypatch) -> None:
    class Picks(NoPhone):
        def read(self) -> str | None:
            if self.screens and self.names()[-1] == "how":
                assert [key for _, key in self.screens[-1]["buttons"]] == ["k", "p", "e"], self.screens
                return "e"
            return super().read()

    user_run.saved_ears("").parent.mkdir(parents=True, exist_ok=True)
    user_run.saved_ears("").write_text("{}", encoding="utf-8")
    person = Picks(desk)
    person.answer = "y"
    monkeypatch.setattr(user_run, "show", person.see)
    user_run.run(user_run.parse(["--no-camera", "--server-url", desk.url, "--server-root", str(desk.root)]),
                 person.read)

    assert person.names()[:2] == ["how", "listening"] and person.names()[-2:] == ["ask", "quiet"], person.screens


@pytest.mark.parametrize("faint", [False, True])
def test_with_the_phone_lying_beside_the_head_it_measures_once_and_cancels(desk, monkeypatch, faint) -> None:
    if faint:  # the MacBook hears the hum too faintly to follow under the anti-tone, so it listens first
        monkeypatch.setattr(live_ears_beside, "FAINT_AT_MAC", 1.0)
    class Mutes(Person):
        presses = ["t", "t"]

        def read(self) -> str | None:
            listened = not faint or "listening" in self.names()
            if self.screens and listened and self.names()[-1] in ("quiet", "off") and self.presses:
                return self.presses.pop(0)
            if faint and not listened:
                return None  # not to quit before the listening has begun
            return super().read()

    person = Mutes(desk)
    monkeypatch.setattr(user_run, "show", person.see)
    phone = FakePhone(desk, desk.url)
    try:
        user_run.run(user_run.parse(["--beside", "--server-url", desk.url, "--server-root", str(desk.root)]),
                     person.read)
    finally:
        phone.close()

    names = [name for i, name in enumerate(person.names()) if not i or name != person.names()[i - 1]]
    assert names == ["testing", "quiet", *(["listening", "quiet"] if faint else []), "off", "quiet"], person.screens
    assert ("Back to automatic", "automatic") in person.screens[-1]["buttons"]
    [report] = (desk.root / "runs" / "user").glob("*/report.json")
    print("seconds to quiet", json.loads(report.read_text())["hassle"]["seconds_to_quiet"])


def test_said_to_be_quieter_it_stays_without_a_slider(desk, monkeypatch) -> None:
    person = NoPhone(desk)
    person.answer = "y"
    monkeypatch.setattr(user_run, "show", person.see)
    user_run.run(user_run.parse(["--by-ear", "--server-url", desk.url, "--server-root", str(desk.root)]), person.read)

    assert person.names()[-2:] == ["ask", "quiet"] and "slide" not in person.names(), person.screens
    [(hz, _)] = json.loads(user_run.by_ear_store().read_text())  # kept, to be tried first the next time
    assert hz == pytest.approx(150.0, abs=2.0)


def test_by_ear_waits_for_the_hum_even_with_ears_saved(desk, monkeypatch) -> None:
    listened = iter([None, None, 150.0])
    monkeypatch.setattr(user_run, "steady_hum", lambda mac: next(listened))
    user_run.saved_ears("").parent.mkdir(parents=True, exist_ok=True)
    user_run.saved_ears("").write_text("{}", encoding="utf-8")
    person = NoPhone(desk)
    person.answer = "y"
    monkeypatch.setattr(user_run, "show", person.see)
    user_run.run(user_run.parse(["--by-ear", "--server-url", desk.url, "--server-root", str(desk.root)]), person.read)

    names = person.names()
    assert names[:4] == ["listening", "waiting", "found", "testing"] and names[-1] == "quiet", person.screens


def test_with_no_hum_it_waits_and_starts_by_itself(desk, monkeypatch) -> None:
    listened = iter([None, None, 150.0])
    monkeypatch.setattr(user_run, "steady_hum", lambda mac: next(listened))
    person = Person(desk)

    monkeypatch.setattr(user_run, "show", person.see)

    assert user_run.wait_for_hum(None, person.read)

    assert person.names() == ["listening", "waiting", "found"], person.screens


def test_the_reasons_for_stopping_are_in_plain_words() -> None:
    assert plain_reason("no steady tone to cancel") == "I can't hear a steady hum any more."
