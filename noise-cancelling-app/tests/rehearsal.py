"""Rehearse the app from start to finish before a run on the Mac. It plays no sound.

    python -m pytest tests/rehearsal.py -n 3

It runs `live_cancel.py --ears` as it is, with the real camera process on a test video, the real phone
server started by `web_phone.py`, and a made-up desk for the speakers, the microphone and the phone.
Things then go wrong as they have on the real Macs: the noise stops, a recording never arrives, an ear
is measured wrong, and a second phone server is started. Needs `requirements-camera.txt`, so that the
camera is never skipped by accident. Its name keeps it out of the ordinary test run.
"""

from __future__ import annotations

import json
import math
import socket
import ssl
import subprocess
import sys
import threading
import time
import urllib.request
from dataclasses import replace
from functools import partial
from pathlib import Path

import fake_desk
import numpy as np
import pytest
import rehearsal_camera
from fake_desk import PHONE_RATE, RATE, Desk, FakePhone, SoundDevices

from noise_cancelling import (
    ear_rig,
    ear_session,
    live_ears_beside,
    live_ears_measure,
    live_ears_run,
    simulate_live_ears,
)
from noise_cancelling.first_run.checks import RunawayGuard
from noise_cancelling.phone import client
from noise_cancelling.play import devices, mac_audio
from noise_cancelling.play.keys import TOGGLE
from noise_cancelling.see.apart import WatchApart

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import live_cancel  # noqa: E402

REACT_SEC = 1.0  # from being asked to Enter: a person moves the phone first, and the camera sees it
LIMIT_SEC = 180.0  # for one run of the app: longer means it waits for something that will not come


class PhoneServer:
    """`scripts/web_phone.py` as the user starts it, on free ports."""

    def __init__(self, folder: Path, port: int, page_port: int) -> None:
        self.port, self.page_port = port, page_port
        self.url = f"http://127.0.0.1:{port}"
        command = [sys.executable, "-u", str(ROOT / "scripts" / "web_phone.py"), "--ip", "127.0.0.1",
                   "--run-dir", str(folder), "--port", str(port), "--page-port", str(page_port)]
        self.process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.said: list[str] = []
        self.reader = threading.Thread(target=lambda: self.said.extend(self.process.stdout), daemon=True)
        self.reader.start()

    def address(self) -> str:
        """What it tells the user to open on the phone."""
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            if found := [line.strip() for line in self.said if line.strip().startswith("https://")]:
                return found[0]
            assert self.process.poll() is None, "web_phone.py stopped:\n" + "".join(self.said)
            time.sleep(0.05)
        raise AssertionError("web_phone.py gave no address:\n" + "".join(self.said))

    def close(self) -> None:
        self.process.terminate()
        self.process.wait(timeout=10)


class PagePhone(FakePhone):
    """The made-up phone as the web page does it: through the encrypted door, streaming, with a heartbeat."""

    def __init__(self, desk: Desk, address: str) -> None:
        url, key = address.split("/?k=")
        self.cookie = f"phone_key={key}"
        context = ssl._create_unverified_context()  # its own certificate, as the phone sees it
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),
                                                  urllib.request.HTTPSHandler(context=context))
        self.lost = False  # recordings never arrive
        self.sent: int | None = None  # streamed so far, at the phone's rate
        self.beat = 0.0
        self.problem: Exception | None = None
        super().__init__(desk, url)

    def _run(self) -> None:
        try:
            super()._run()
        except Exception as problem:  # the test must say why the phone went silent
            if self.running:
                self.problem = problem

    def _open(self, path: str, data: bytes | None = None):
        request = urllib.request.Request(f"{self.url}{path}", data=data, headers={"Cookie": self.cookie})
        return self.opener.open(request, timeout=5)

    def _follow(self) -> None:
        super()._follow()
        now = self.desk.heard // 6
        if self.sent is None:
            self.sent, self.first = now, now
        if now > self.sent and not self.lost:
            block = self.desk.phone[self.sent * 6 : now * 6 : 6].astype("<f4").tobytes()
            self._open(f"/api/stream?clock=fake&rate={PHONE_RATE}&start={self.sent - self.first}", block).close()
        self.sent = now
        if time.monotonic() - self.beat >= 0.5:
            self.beat = time.monotonic()
            self._post("/api/phone-heartbeat", {"mic_meter": {
                "ok": True, "is_streaming": True, "sample_rate": RATE, "updated_at_ms": round(time.time() * 1000)}})

    def _upload(self) -> None:
        if self.lost:
            self.capture = None
        else:
            super()._upload()


class Person:
    """Does what the app asks: holds the phone where it says, in the camera's view too, and types."""

    def __init__(self, desk: Desk, videos: Path, camera: bool) -> None:
        self.desk, self.videos, self.camera = desk, videos, camera
        self.said: list[str] = []
        self.lines: list[str] = []
        self.enter_at = 0.0
        self.plan: list = []  # each a step: returns True once done, and the next one begins
        self.began = time.monotonic()

    def tell(self, words: str) -> None:
        print(words, flush=True)
        self.said.append(words)
        if not words.startswith("asked: "):
            return
        if "LEFT" in words or "RIGHT" in words:
            self.desk.phone_at = "left" if "LEFT" in words else "right"
            self.hold(self.desk.phone_at)
        elif "by the noise" in words:
            self.desk.phone_at = "by the noise"
        elif "Put the phone down" in words:
            self.hold("down")
        if "press Enter" in words or "Press Enter" in words:
            self.enter_at = time.monotonic() + (REACT_SEC if self.camera else 0.0)

    def hold(self, scene: str) -> None:
        if self.camera:
            (self.videos / "scene.txt").write_text(scene)

    def read(self) -> str | None:
        waited = time.monotonic() - self.began
        assert waited < LIMIT_SEC, f"stuck for {waited:.0f} s. It said:\n" + "\n".join(self.said[-15:])
        if self.enter_at and time.monotonic() >= self.enter_at:
            self.enter_at = 0.0
            return ""
        if self.lines:
            return self.lines.pop(0)
        if self.plan and self.plan[0]():
            self.plan.pop(0)
        return None

    def heard(self, words: str) -> bool:
        return any(words in said for said in self.said)

    def type(self, key: str):
        return lambda: self.lines.append(key) or True

    def wait_until(self, words: str):
        return lambda: self.heard(words)


@pytest.fixture
def app(tmp_path, monkeypatch):
    """Run `live_cancel.py --ears` with its hardware stood in for; `app(plan)` returns what happened."""
    desk = Desk()
    sound = SoundDevices(desk)
    monkeypatch.setattr(devices, "sd", sound)
    monkeypatch.setattr(mac_audio, "sd", sound)
    monkeypatch.setattr(live_cancel, "route_macos_output", lambda name: {"ok": True})
    monkeypatch.setattr(live_cancel, "lower_output_volume", lambda volume: None)
    monkeypatch.setattr(live_cancel, "ensure_macos_output_volume", lambda volume: {"ok": True})
    monkeypatch.setattr(ear_rig, "get_macos_output_volume", lambda: {"ok": False})
    monkeypatch.setattr(live_ears_run, "APP_ROOT", tmp_path)
    monkeypatch.setattr(live_ears_measure, "ON_SEC", 3.0)  # a shorter check: the figure need not be steady here
    monkeypatch.setattr(live_ears_measure, "CYCLES", 1)
    monkeypatch.setenv("NOISE_VIEW_IN_WINDOW", "1")  # the camera view opens no browser
    server = PhoneServer(tmp_path / "server", *_free_ports())
    phone = PagePhone(desk, server.address())

    def run(person: Person, *options: str) -> list[dict]:
        monkeypatch.setattr(live_ears_run, "LiveEars", partial(live_ears_run.LiveEars, tell=person.tell))
        monkeypatch.setattr(live_ears_run, "single_keys", lambda: _Keys(person.read))
        live_cancel.main(["--ears", "--max-tones", "1", "--server-url", server.url, *options])
        assert phone.problem is None, phone.problem
        [report] = (tmp_path / "runs" / "live-ears").glob("*/report.json")
        return json.loads(report.read_text())["history"]

    run.desk, run.phone, run.folder = desk, phone, tmp_path
    yield run
    phone.close()
    server.close()


class _Keys:
    def __init__(self, read) -> None:
        self.read = read

    def __enter__(self):
        return self.read

    def __exit__(self, *problem) -> None:
        pass


@pytest.mark.parametrize("options", [(), ("--continuous",)], ids=["every-0.6s", "continuous"])
def test_from_start_to_finish_with_the_camera_and_the_noise_stopping(app, monkeypatch, capfd, options) -> None:
    videos = app.folder / "videos"
    videos.mkdir()
    rehearsal_camera.make_videos(videos)
    monkeypatch.setattr(live_ears_run, "WatchApart",
                        partial(WatchApart, make=partial(rehearsal_camera.watch, videos)))
    desk = app.desk
    person = Person(desk, videos, camera=True)
    loudest = {}

    def noise(on: bool):
        def switch() -> bool:
            desk.noise_on = on
            loudest["at"] = desk.heard
            return True

        return switch

    def silent_again() -> bool:
        """The speakers must be quiet soon after the noise stops."""
        if desk.heard - loudest["at"] < 4 * RATE:
            return False
        loudest["left playing"] = float(np.abs(desk.played[desk.heard - RATE // 2 : desk.heard]).max())
        return True

    def playing() -> bool:
        return float(np.abs(desk.played[max(desk.heard - RATE // 2, 0) : desk.heard]).max()) > 1e-3

    def stall() -> bool:
        """As on the real Mac: its stamps jump and nothing is said to be dropped."""
        desk.stalls_due = 1
        return True

    def mended() -> bool:
        """Cancelling again after the stall, not just before it."""
        broke = next((i for i, said in enumerate(person.said) if "a short break" in said), len(person.said))
        return any("at the ears" in said for said in person.said[broke:]) and playing()

    person.plan = [person.wait_until("Quiet at your ears"), person.type("c"), person.wait_until("right ear:"),
                   stall, mended,
                   noise(False), silent_again, noise(True), person.wait_until("the noise is back"), playing,
                   person.type("q")]

    history = app(person, *options)

    printed = capfd.readouterr()
    assert "no camera" not in printed.out and "the camera stopped" not in printed.out, printed.out + printed.err
    assert not person.plan, person.said[-15:]
    seen = [e["away_m"] for e in history if e["kind"] == "phone_at_ear"]
    assert not person.heard("still waiting"), person.said  # the camera saw the phone by itself
    assert len(seen) == 2 and all(away is not None and away < 0.1 for away in seen), seen
    checks = {e["side"]: e["reduction_db"] for e in history if e["kind"] == "check"}
    assert set(checks) == {"left", "right"} and min(checks.values()) > 6.0, checks
    assert person.heard("the noise has stopped") and loudest["left playing"] < 1e-3, loudest


def test_from_a_phone_lying_by_the_noise_the_ears_get_quieter(app) -> None:
    desk, ears = app.desk, {}
    person = Person(desk, app.folder, camera=False)

    def quieter() -> bool:
        """Once it has followed for a while: how much quieter the left ear's place is."""
        start = desk.heard - RATE
        if "from" not in ears:
            ears["from"] = desk.heard
        if desk.heard - ears["from"] < 15 * RATE:
            return False
        noise, heard = Desk().at("left", start, RATE), desk.at("left", start, RATE)
        ears["db"] = 10 * math.log10(np.mean(noise**2) / np.mean(heard**2))
        return True

    def later(seconds: float):
        def step() -> bool:
            ears.setdefault("mark", desk.heard)
            if desk.heard - ears["mark"] < seconds * RATE:
                return False
            del ears["mark"]
            return True

        return step

    # as on axel's Mac, with space pressed again and again: single keys turn it into TOGGLE
    person.plan = [person.wait_until("QUIET NOW"), person.type(TOGGLE), later(1.0), person.type(TOGGLE), later(1.0),
                   person.type(TOGGLE), later(5.0), person.type(TOGGLE), quieter, person.type("q")]

    app(person, "--phone-by-noise", "--positions", "1", "--no-camera")

    assert not person.plan, person.said[-15:]
    assert desk.phone_at == "by the noise" and ears["db"] > 6.0, (ears, person.said[-15:])
    assert sum("Setting up" in said for said in person.said) == 1, person.said  # space only mutes


def test_an_ear_measured_wrong_is_measured_again_and_not_played_louder(app, monkeypatch) -> None:
    make, takes = live_ears_run.recorder, []

    def spoiled_once(*how):
        record = make(*how)

        def take(tones: int, long: bool = False):
            """The first one reads the noise at the Mac upside down, so that the anti-tone would add to it."""
            found = record(tones, long)
            takes.append(long)
            return replace(found, mac=-found.mac) if len(takes) == 1 else found

        return take

    monkeypatch.setattr(live_ears_run, "recorder", spoiled_once)
    person = Person(app.desk, app.folder, camera=False)
    person.plan = [person.wait_until("Quiet at your ears"), person.type("c"), person.wait_until("right ear:"),
                   person.type("q")]

    history = app(person, "--no-camera")

    holds = [e for e in history if e["kind"] == "raw hold" and e["side"] == "left"]
    assert len(holds) > 1 and holds[0]["quieter_db"] < 0.0, holds
    assert person.heard("your left ear again"), person.said
    checks = {e["side"]: e["reduction_db"] for e in history if e["kind"] == "check"}
    assert set(checks) == {"left", "right"} and min(checks.values()) > 6.0, checks


def test_a_recording_that_never_arrives_does_not_end_the_run(app, monkeypatch) -> None:
    wait = client._wait_for_file
    monkeypatch.setattr(client, "_wait_for_file", lambda done, timeout_sec, label: wait(done, 2.0, label))
    app.phone.lost = True
    person = Person(app.desk, app.folder, camera=False)
    person.plan = [person.wait_until("could not cancel at the ears"), person.type("q")]

    app(person, "--no-camera")

    assert not person.plan, person.said
    assert np.abs(app.desk.played[app.desk.heard - RATE // 2 : app.desk.heard]).max() < 1e-3


def test_a_second_phone_server_leaves_the_first_one_running(tmp_path) -> None:
    ports = _free_ports()
    first = PhoneServer(tmp_path / "first", *ports)
    try:
        address = first.address()
        for folder in ("first", "second"):  # started again, and from another copy of the code during a run
            (tmp_path / "first" / "phone_command_log.jsonl").write_text("{}\n")
            again = PhoneServer(tmp_path / folder, *ports)
            assert again.process.wait(timeout=20) == 0
            again.reader.join(timeout=5)
            assert "left" in "".join(again.said), again.said
        assert first.process.poll() is None and first.address() == address
        with urllib.request.urlopen(f"{first.url}/api/state", timeout=5) as response:
            assert response.status == 200
    finally:
        first.close()


def test_an_anti_tone_does_not_cut_in_and_out_on_a_steady_buzz() -> None:
    """The MacBook hears its speakers louder than a faint buzz, and a little differently when they are as loud
    as at the speaker test, as on axel's Mac. That reads as the noise changing, and must not silence a tone."""
    seconds = 40.0
    t = np.arange(int((seconds + 30) * simulate_live_ears.RATE)) / simulate_live_ears.RATE
    buzz = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((150, 1.0), (300, 0.3), (450, 0.2)))
    buzz += 0.02 * np.random.default_rng(1).standard_normal(t.size)
    args = ear_session.parse_args([])
    scaled = simulate_live_ears._scaled(buzz, simulate_live_ears.Settings(), args.max_anti_amplitude)
    rig = simulate_live_ears.Rig(scaled)
    rig.mac_hears = 3.0
    rig.at_test_level = (np.exp(-0.11j) / 1.09, 1 / 1.18, np.exp(0.3j) / 0.93)  # measured on axel's Mac
    rig.find_tones(3.0, 5, 35.0)
    references = ear_session.tune_in(rig, ear_session.learn_speakers(args, rig, len(rig.frequencies)))
    followers = ear_session.start_following(args, rig, references, rig.ears(0.05), simulate_live_ears.SteadyFollower)
    playing = []

    ear_session.follow(rig, followers, seconds,
                       RunawayGuard(rig, lambda now: playing.append([bool(np.any(f.held)) for f in now])))

    on = np.array(playing)
    assert on.shape[1] == 3 and on[-1].all()
    assert not np.any(on[:-1] & ~on[1:]), "an anti-tone was silenced on a noise that did not change"


def _free_ports() -> tuple[int, int]:
    holders = [socket.socket(), socket.socket()]
    for holder in holders:
        holder.bind(("127.0.0.1", 0))
    ports = [holder.getsockname()[1] for holder in holders]
    for holder in holders:
        holder.close()
    return ports[0], ports[1]


def test_beside_one_enter_then_quiet_where_the_phone_lies(app, monkeypatch) -> None:
    """`scripts/phone_beside.py`: the phone is put down once, one Enter, one measurement, off and on."""
    monkeypatch.setattr(live_ears_run, "connect_phone", lambda *args: None)  # its page is open already
    desk = app.desk
    person = Person(desk, app.folder, camera=False)
    monkeypatch.setattr(live_ears_run, "BesideEars", partial(live_ears_run.BesideEars, tell=person.tell))
    began = {}

    def quiet() -> bool:
        if not person.heard(live_ears_beside.QUIET):
            return False
        began.setdefault("at", time.monotonic())
        return time.monotonic() - began["at"] > 3.0

    def silent() -> bool:
        return person.heard("anti-tone OFF") and float(np.abs(desk.played[desk.heard - RATE // 2 : desk.heard]).max()) < 1e-3

    person.plan = [quiet, person.type(TOGGLE), silent, person.type(TOGGLE),
                   person.wait_until("anti-tone ON"), person.type("q")]
    started = time.monotonic()

    history = app(person, "--beside")

    print(f"quiet after {began['at'] - started:.0f} s")
    assert not person.plan, person.said[-15:]
    assert [w for w in person.said if w.startswith("asked: ")] == [f"asked: {live_ears_beside.PUT_DOWN}"]
    mac, spot = (np.array([gain * np.exp(-2j * np.pi * fake_desk.HUM_HZ[0] * delay / RATE)
                           for gain, delay in fake_desk.SPEAKERS[place]]) for place in ("mac", "left"))
    z_mac, z_spot = (level * np.exp(1j * angle) for level, angle in (fake_desk.HUM[at][0] for at in ("mac", "left")))
    cancels = -live_ears_beside.STRENGTH * z_spot * np.conj(spot) / np.sum(np.abs(spot) ** 2)
    [saved] = json.loads((app.folder / "runs" / "always-on" / "settings.json").read_text())  # for always-on
    np.testing.assert_allclose([complex(*pair) for pair in saved["speakers"]], -cancels / z_mac * mac.sum(), rtol=0.2)
    [hold] = [e for e in history if e["kind"] == "raw hold"]
    assert hold["quieter_db"] > 10.0, hold  # at full strength, as the measurement tries it
    assert any(np.abs(np.array(e["commands"]["complex"] if isinstance(e["commands"], dict) else e["commands"])).max() > 0
               for e in history if e["kind"] == "following"), history


def test_beside_with_nobody_there_and_a_hum_faint_at_the_mac(app, monkeypatch, capfd) -> None:
    """`--yes`: nothing asked, the tone far weaker at the MacBook than its anti-tone, a RESULT line at the end.

    As in the 100 Hz run that ducked in and out: the noise is then held from silence, not followed as it plays.
    """
    monkeypatch.setattr(live_ears_run, "connect_phone", lambda *args: None)  # its page is open already
    monkeypatch.setitem(fake_desk.HUM, "mac", ((0.0004, 0.3), (0.0002, 1.0)))  # -68 dBFS
    monkeypatch.setattr(live_ears_beside, "FIRST_CHECK_SEC", 2.0)
    monkeypatch.setattr(live_ears_beside, "CHECK_EVERY_SEC", 10.0)
    monkeypatch.setattr(live_ears_beside, "RECHECK_SEC", 8.0)
    person = Person(app.desk, app.folder, camera=False)
    monkeypatch.setattr(live_ears_run, "BesideEars", partial(live_ears_run.BesideEars, tell=person.tell))

    history = app(person, "--beside", "--yes", "--seconds", "25")

    said = capfd.readouterr().out
    assert not [w for w in person.said if w.startswith("asked: ")], person.said
    assert [e for e in history if e["kind"] == "held"], person.said
    assert [e for e in history if e["kind"] == "checked"], person.said
    checks = [e["quieter_db"] for e in history if e["kind"] == "phone check"]
    assert len(checks) >= 2 and min(checks) > 6.0, (checks, person.said)
    assert "RESULT: PASS" in said, said[-600:]
