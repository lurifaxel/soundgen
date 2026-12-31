"""Live mode with ears: from the phone to the ears and back, in the made-up room of the guided run.

At the phone it is the made-up desk of `test_live.py`, at the ears the room of `first_run/rehearsal.py`.
"""

from __future__ import annotations

import json
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from fake_desk import Desk as ToneDesk
from fake_desk import FakePhone, SoundDevices
from test_live import Desk

from noise_cancelling import ear_session, live_ears_run
from noise_cancelling.first_run.recording import Spoiled
from noise_cancelling.first_run.rehearsal import SimulatedRig
from noise_cancelling.live_ears import LiveEars
from noise_cancelling.live_ears_measure import keep_noise_level
from noise_cancelling.phone.server.app import PhoneNoiseLabServer
from noise_cancelling.phone.server.handler import PhoneNoiseLabHandler
from noise_cancelling.phone.server.state import PhoneNoiseLabState
from noise_cancelling.play import devices, mac_audio
from noise_cancelling.play.mac_audio import MacAudio
from noise_cancelling.play.players import ToneSet
from noise_cancelling.solve.continuous_follow import ContinuousFollower, delay_of
from noise_cancelling.solve.ear_aim import EarResponse, Reference, aim
from noise_cancelling.solve.ear_positions import HeadAim, MeasuredPosition
from noise_cancelling.solve.steady_follow import LiveFollower, SteadyFollower

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import live_cancel  # noqa: E402


class Room:
    """Types what a person would, and moves the made-up head and phone when asked."""

    def __init__(self, keys: list[str], positions: int = 1, camera: bool = True,
                 follower: type = SteadyFollower) -> None:
        self.rig, self.desk = SimulatedRig(), Desk()
        self.desk.set_balance = lambda *how: None
        self.keys, self.waited, self.asked, self.said = list(keys), 0, [], []
        args = ear_session.parse_args(["--max-anti-amplitude", "0.5"])
        head = self.rig if camera else None
        self.session = LiveEars(self.rig, self.desk, self.desk, args=args, positions=positions, head=head,
                                max_tones=2, read=self.read, tell=self.tell, clock=self.desk.clock, follower=follower,
                                sleep=self.desk.sleep)

    def tell(self, words: str) -> None:
        self.said.append(words)
        if words.startswith("asked: "):
            self.rig.ask(words)
            self.asked.append(words)
            self.answer = True

    answer = False

    def read(self) -> str | None:
        if self.answer:
            self.answer = False
            return ""
        self.waited += 1
        if self.waited < 40:  # let it run for a while between keys
            return None
        self.waited = 0
        return self.keys.pop(0) if self.keys else "q"

    def checks(self) -> list[tuple[str, str, float]]:
        return [(e["aim"], e["side"], e["reduction_db"]) for e in self.session.history if e["kind"] == "check"]


def test_continuous_following_quiets_the_ears_too() -> None:
    room = Room(["e", "c", "q"], follower=ContinuousFollower)

    room.session.run()

    assert min(db for _, _, db in room.checks()) > 10.0, room.checks()


def test_the_followers_take_the_delay_the_sound_system_stamps() -> None:
    mac = MacAudio(ToneSet(48_000, 1))
    assert delay_of(SimpleNamespace(), 0.2) == delay_of(mac, 0.2) == 0.2  # nothing stamped yet
    stamps = SimpleNamespace(inputBufferAdcTime=5.0, outputBufferDacTime=5.18)
    mac(np.zeros((480, 1)), np.zeros((480, 2), dtype="float32"), 480, stamps, None)
    assert delay_of(mac, 0.2) == pytest.approx(0.18)
    mac(np.zeros((480, 1)), np.zeros((480, 2), dtype="float32"), 480,
        SimpleNamespace(inputBufferAdcTime=5.01, outputBufferDacTime=4.0), None)
    mac._shift = [0.0, -1.0]
    assert delay_of(mac, 0.2) == 0.2  # not to be believed


def test_it_goes_from_the_phone_to_the_ears_and_back_and_aims_at_one_ear() -> None:
    room = Room(["e", "c", "l", "c", "p", "e", "c", "q"])

    room.session.run()

    checks = room.checks()
    both = {side: db for aim, side, db in checks[:2]}
    assert min(both.values()) > 10.0, checks
    left = {side: db for aim, side, db in checks[2:4]}
    assert left["left"] > 10.0 and left["right"] < left["left"], checks
    assert min(db for _, side, db in checks[4:] if side == "left") > 10.0, checks
    modes = [e["mode"] for e in room.session.history if e["kind"] == "mode"]
    assert modes == ["phone", "ears", "phone", "ears"]
    assert sum(e["kind"] == "measured" for e in room.session.history) == 1  # going back to the ears reuses it
    assert not np.any(room.rig.commands)  # silent at the end


def test_with_the_camera_the_aim_follows_the_head_between_measured_positions() -> None:
    room = Room(["e"], positions=5)
    session = room.session
    moved = {}

    def read():
        line = Room.read(room)
        if line == "q" and not moved:
            room.rig._place_head(np.array([0.05, 0.0, 0.0]))
            moved["yes"] = True
            return "c"
        return line

    session.read = read
    session.run()

    assert len(session.positions) == 5
    assert min(db for _, _, db in room.checks()) > 6.0, room.checks()


def test_off_and_on_again_and_a_fresh_measurement() -> None:
    room = Room(["e", "", "", "m", "c", "q"], camera=False)

    room.session.run()

    assert "cancelling OFF. Space switches it on again." in room.said
    assert sum(e["kind"] == "measured" for e in room.session.history) == 2
    assert min(db for _, _, db in room.checks()) > 10.0, room.checks()


def test_the_command_runs_unattended_on_a_fake_desk(tmp_path, monkeypatch) -> None:
    desk = ToneDesk()
    sound = SoundDevices(desk)
    monkeypatch.setattr(devices, "sd", sound)
    monkeypatch.setattr(mac_audio, "sd", sound)
    monkeypatch.setattr(live_cancel, "route_macos_output", lambda name: {"ok": True})
    monkeypatch.setattr(live_ears_run, "APP_ROOT", tmp_path)
    (tmp_path / "server").mkdir()
    state = PhoneNoiseLabState(tmp_path / "server", "http://127.0.0.1:0", 48_000)
    server = PhoneNoiseLabServer(("127.0.0.1", 0), PhoneNoiseLabHandler, state)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = "http://{}:{}".format(*server.server_address)
    phone = FakePhone(desk, url)
    try:
        live_cancel.main(["--ears", "--unattended", "14", "--max-tones", "1", "--server-url", url,
                          "--server-root", str(tmp_path)])
    finally:
        phone.close()
        server.shutdown()
        server.server_close()

    [report] = (tmp_path / "runs" / "live-ears").glob("*/report.json")
    checks = [e for e in json.loads(report.read_text())["history"] if e["kind"] == "check"]
    assert len(checks) == 3 and min(e["reduction_db"] for e in checks) > 6.0, checks
    assert {e["aim"] for e in checks} == {"l"}, checks
    assert any(e["kind"] == "raw hold" for e in json.loads(report.read_text())["history"])  # no long holds


class StallingRig(SimulatedRig):
    """The made-up room, whose sound stalls when told: everything from the speakers then arrives later."""

    delay = 1 + 0j
    stalled = False

    def stall(self) -> None:
        self.stalled, self.delay = True, self.delay * np.exp(-0.9j)
        self._paths = [self._hear(frequency) for frequency in self.frequencies]

    def _hear(self, frequency_hz: float) -> np.ndarray:
        sound = super()._hear(frequency_hz)
        sound[:, 1:] *= self.delay
        return sound

    def watch(self) -> None:
        self.stalled = False

    def sleep(self, seconds: float) -> None:
        if self.stalled:
            raise Spoiled("the Mac's sound stalled")
        super().sleep(seconds)


def test_a_stall_while_holding_or_cancelling_is_mended_and_it_goes_on() -> None:
    room = Room(["e", "c", "q"], camera=False)
    room.rig = room.session.rig = StallingRig()
    stalled = []

    def tell(words: str) -> None:
        Room.tell(room, words)
        if words.startswith("asked: Hold") and "RIGHT" in words and not stalled:
            stalled.append("holding")
            room.rig.stall()
        if words.startswith("Quiet at your ears") and len(stalled) == 1:
            stalled.append("cancelling")
            room.rig.stall()

    room.session.say = tell
    room.session.run()

    kinds = [e["kind"] for e in room.session.history]
    assert kinds.count("measured") == 1 and kinds.count("mended") == 2, kinds
    assert min(db for _, _, db in room.checks()) > 10.0, room.checks()


class FadingRig(SimulatedRig):
    """The made-up room, where the MacBook microphone comes to hear the noise differently."""

    change = 1 + 0j

    def mac_tones(self, seconds: float):
        heard, at = super().mac_tones(seconds)
        played = self.commands * np.exp(1j * self.drifts * self.now)[:, None]
        own = np.array([self._paths[i][0, 1:] @ played[i] for i in range(len(heard))])
        return own + (heard - own) * self.change, at


def test_aiming_again_takes_back_a_fade() -> None:
    room = Room(["e", "c", "c", "a", "c", "q"], camera=False)
    room.rig = room.session.rig = FadingRig()
    checked = []

    def tell(words: str) -> None:
        Room.tell(room, words)
        if words.startswith("right ear:") and not checked:
            checked.append(1)
            room.rig.change = 0.75 * np.exp(0.4j)

    room.session.say = tell
    room.session.run()

    fresh, faded, again = (min(db for _, _, db in room.checks()[i:i + 2]) for i in (0, 2, 4))
    assert faded < 12.0 and fresh > faded + 6.0 and again > faded + 6.0, room.checks()
    assert [e["used"] for e in room.session.history if e["kind"] == "realigned"] == [True]


def test_the_steady_follower_takes_a_new_level_from_silence_and_never_grows() -> None:
    reference = Reference(paths=np.array([0.5, 0.4 + 0.1j]), drift=0.02)
    aim_ = np.array([3.0, 2.0j])
    follower = SteadyFollower(reference, aim_, limit=0.1)
    loudness, turning, levels = 0.002, 0.05, []
    for step in range(200):
        t = 0.6 * step
        noise = loudness * np.exp(1j * turning * t)
        follower.update(t, noise + follower.commands(t) @ reference.paths)
        levels.append(np.abs(follower.commands(t)).sum())
        if step == 100:
            loudness = 0.006
    assert not follower.lost
    assert np.allclose(levels[60:100], 0.002 * 5.0)  # held, not wandering
    assert np.allclose(levels[-20:], 0.006 * 5.0)
    assert follower.drift == pytest.approx(turning, abs=0.005)


@pytest.mark.parametrize("kind", [SteadyFollower, LiveFollower])
def test_switching_off_and_on_many_times_brings_the_anti_tone_back_in_phase(kind) -> None:
    """As on the Macs: the end of a window says little of how fast the noise turns, here nothing at all."""
    reference = Reference(paths=np.array([0.05, 0.04 + 0.01j]), drift=0.0)
    aim_ = np.array([-10.0, -8.0j])
    follower, rng, turning, t = kind(reference, aim_, limit=0.1), np.random.default_rng(1), -0.004, 100.0

    def noise_at(at: float) -> complex:
        return 0.0012 * np.exp(1j * turning * at)

    for _ in range(30):
        follower.pause()
        for _ in range(12):
            t += 0.6
            sounding = follower.commands(t) @ reference.paths
            wild = np.exp(1j * rng.uniform(-np.pi, np.pi))
            follower.update(t, noise_at(t) + sounding, (t + 0.1, noise_at(t) * wild + sounding))
        wrong = follower.commands(t) / (aim_ * noise_at(t))
        assert not follower.lost
        assert np.max(np.abs(np.angle(wrong))) < 0.2 and abs(follower.drift) < 0.1


def test_the_camera_says_how_far_the_phone_is_from_the_ear() -> None:
    room = Room([], camera=False)
    room.session.head = type("Seen", (), {"phone_ever_seen": True,
                                          "phone_to_ear": lambda self, side: (0.04, 0.2)[side]})()
    room.session.read = lambda: ""
    said: list[str] = []
    room.session.say = said.append
    room.session.ask("Hold the phone at your LEFT ear, microphone by the ear, and press Enter.")
    room.session.ask("Hold the phone at your RIGHT ear again and press Enter.")
    assert any("4 cm from your left ear" in words and "far" not in words for words in said), said
    assert any("20 cm from your right ear. That is far" in words for words in said), said


def test_a_stall_redoes_one_ear_and_many_stalls_do_not_end_a_calibration_that_gets_on() -> None:
    room = Room(["e", "q"], positions=5)
    room.rig = room.session.rig = StallingRig()
    asked: list[str] = []

    def tell(words: str) -> None:
        Room.tell(room, words)
        if words.startswith("asked: Hold"):
            asked.append(words)
            if "RIGHT" in words and "LEFT" in asked[-2]:  # once at every head position
                room.rig.stall()

    room.session.say = tell
    room.session.run()

    kinds = [e["kind"] for e in room.session.history]
    assert kinds.count("measured") == 1 and kinds.count("stall") == 5, kinds
    assert sum("LEFT" in words for words in asked) == 5 and sum("RIGHT" in words for words in asked) == 10, asked


class QuietRig(SimulatedRig):
    """The made-up room, where the noise can be switched off, leaving a little hum of the room."""

    loudness = 1.0

    def _hear(self, frequency_hz: float) -> np.ndarray:
        sound = super()._hear(frequency_hz)
        sound[:, 0] *= self.loudness
        return sound

    def switch(self, loudness: float) -> None:
        if loudness == self.loudness:
            return
        self.loudness = loudness
        self._paths = [self._hear(frequency) for frequency in self.frequencies]


def _stop_the_noise_for_a_while(room: Room) -> tuple[list[tuple[float, str]], list[float]]:
    """From 5 to 15 s after cancelling began. Returns what was said, and how loud the speakers were late in that."""
    events: list[tuple[float, str]] = []
    louds: list[float] = []
    real_sleep = room.rig.sleep

    def sleep(seconds: float) -> None:
        real_sleep(seconds)
        since = room.rig.now - next((at for at, words in events if words == "began"), room.rig.now)
        room.rig.switch(0.15 if 5.0 < since < 15.0 else 1.0)
        if 10.0 < since < 15.0:
            louds.append(float(np.abs(room.rig.commands).sum()))

    def tell(words: str) -> None:
        Room.tell(room, words)
        if words.startswith("Quiet at your ears"):
            events.append((room.rig.now, "began"))
        if words.startswith("the noise"):
            events.append((room.rig.now, words))

    room.session.say, room.rig.sleep = tell, sleep
    return events, louds


def test_it_falls_silent_when_the_noise_stops_says_so_and_comes_back() -> None:
    room = Room(["e", "c", "q"], camera=False)
    room.rig = room.session.rig = QuietRig()
    events, louds = _stop_the_noise_for_a_while(room)

    room.session.run()

    said = [words for _, words in events]
    assert any("has stopped" in words for words in said) and "the noise is back" in said, said
    assert louds and max(louds) == 0.0, max(louds)
    assert min(db for _, _, db in room.checks()) > 10.0, room.checks()


def test_past_the_measured_places_it_goes_on_while_the_guess_is_decent() -> None:
    # The noise at the ear turns by two radians a metre further out, as the straight line has it.
    def ears(y: float) -> list:
        return [[EarResponse(complex(np.exp(2j * y)), np.array([0.5, 0.4j]))] * 2]

    positions = [MeasuredPosition(np.array((0.0, y, 0.0)), ears(y)) for y in (-0.05, 0.05)]
    moved, said = [np.zeros(3)], []
    head = HeadAim(positions, lambda: moved[0], said.append)
    head.guess = True
    follower = SimpleNamespace(level=1.0, limit=10.0, aim=np.zeros(2, dtype=complex))
    seen = []
    for y in (0.0, 0.15, 0.6, 0.0):
        moved[0] = np.array([0.0, y, 0.0])
        head([follower])
        seen.append((float(np.abs(follower.aim).sum()) > 0, head.expected_db))
    assert [on for on, _ in seen] == [True, True, False, True], (seen, said)
    assert 3.0 < seen[1][1] < 20.0
    assert any("still on, guessing" in words for words in said) and any("too far" in words for words in said), said


def test_a_cautious_aim_plays_less_where_both_speakers_reach_the_ears_alike() -> None:
    ears = [EarResponse(1.0 + 0j, np.array([1.0, 0.9])), EarResponse(1.0j, np.array([0.9, 1.0]))]
    exact, cautious = aim(ears, 1.0, 100.0), aim(ears, 1.0, 100.0, 0.03)
    paths, noise = np.array([e.paths for e in ears]), np.array([e.noise for e in ears])
    off = paths * np.array([[1.1, 0.9], [0.9, 1.1]])  # each path a tenth wrong
    assert np.abs(cautious).max() < 0.6 * np.abs(exact).max()
    assert np.linalg.norm(noise + off @ cautious) < np.linalg.norm(noise + off @ exact)


def test_a_tone_missed_at_first_is_listened_for_again() -> None:
    room = Room(["e", "c", "q"])
    real, missed = room.rig.find_tones, []

    def find(listen_sec: float, max_tones: int) -> list[float]:
        if not missed:
            missed.append(1)
            raise SystemExit("no steady tone to cancel")
        return real(listen_sec, max_tones)

    room.rig.find_tones = find
    room.session.run()
    assert "no steady tone to cancel, listening again" in room.said and room.checks()


def test_space_switches_the_anti_tones_off_and_on_without_starting_over() -> None:
    room = Room(["e", "t", "t", "c", "q"])
    room.session.run()

    assert "cancelling OFF. Space switches it on again." in room.said
    modes = [e["mode"] for e in room.session.history if e["kind"] == "mode"]
    assert modes == ["phone", "ears", "off", "ears"]
    assert min(db for _, _, db in room.checks()) > 10.0, room.checks()


def test_space_during_a_question_does_not_answer_it() -> None:
    room = Room([])
    keys = iter(["t", None, "t", ""])
    room.session.read = lambda: next(keys)
    assert room.session.ask("Sit and press Enter.") == ""
    assert "anti-tones OFF until you press space again" in room.said and not room.session.muted


def test_the_steady_follower_holds_still_through_misreadings_and_takes_up_a_real_move() -> None:
    reference = Reference(paths=np.array([0.5, 0.4 + 0.1j]), drift=0.0)
    follower, rng = SteadyFollower(reference, np.array([3.0, 2.0j]), limit=0.1), np.random.default_rng(1)
    jump, phases = 0.0, []
    for step in range(120):
        t = 0.6 * step
        noise = 0.002 * np.exp(1j * jump)
        misread = np.exp(1j * rng.normal(0.0, 0.15)) if step > 6 else 1.0
        follower.update(t, noise * misread + follower.commands(t) @ reference.paths)
        phases.append(float(np.angle(follower.commands(t)[0])))
        if step == 60:
            jump = 0.6
    assert np.ptp(phases[20:60]) == pytest.approx(0.0, abs=1e-9)  # held exactly, whatever was misread
    assert np.mean(phases[-20:]) - phases[50] == pytest.approx(0.6, abs=0.15)  # and the move is followed


def test_a_louder_moment_in_silence_does_not_set_the_level_played() -> None:
    reference = Reference(paths=np.array([0.5, 0.4 + 0.1j]), drift=0.0)
    follower = SteadyFollower(reference, np.array([3.0, 2.0j]), limit=0.1)
    t = 0.0
    for loudness in (0.002, 0.002, 0.002, 0.0026):  # four starts from silence, the last in a louder moment
        follower.pause()
        for _ in range(8):
            t += 0.6
            follower.update(t, loudness + follower.commands(t) @ reference.paths)
    assert np.abs(follower.commands(t)).sum() == pytest.approx(0.002 * 5.0, rel=0.01)


def test_a_noise_that_stopped_is_not_learnt_anew_on_starting_again() -> None:
    room = Room(["p"], positions=1)
    room.session.noise_level = np.array([1.0, 1.0])
    quiet = [SteadyFollower(Reference(np.array([0.5, 0.4]), 0.0), np.array([1.0, 1.0]), limit=0.1) for _ in range(2)]
    room.rig.mac_tones = lambda seconds: (np.array([0.001, 0.001]), 0.0)
    keep_noise_level(room.session, room.rig, quiet, fresh=False)
    for t in range(20):
        quiet[0].update(0.6 * t, 0.001)
    assert quiet[0].noise_gone and not np.any(quiet[0].commands(12.0))
    assert "the noise has stopped, so nothing plays until it is back" in room.said
