"""A pause of under two seconds at each ear is enough to start cancelling, in the made-up room."""

from __future__ import annotations

import numpy as np
from test_live_ears import Room

from noise_cancelling.ear_session import _probe
from noise_cancelling.first_run.session_log import decode
from noise_cancelling.live_ears_raw import Take, _record
from noise_cancelling.live_ears_spots import SPOTS, SpotEars
from noise_cancelling.solve.raw_hold import DELAYS, TURN_SEC, TURNS, demodulate, demodulate_all, solve_hold

RATE = 4000


def raw_sound(room: Room):
    """What the phone would record at the ear asked for, while the speakers take turns."""

    def take(tones: int, long: bool = False) -> Take:
        rig = room.rig
        noise_mac = rig.mac_tones(0.25)[0]
        times = np.arange(int((4.0 if long else 2.4) * RATE)) / RATE
        switches = np.arange(-1.0, 6.0, TURN_SEC)
        commands = np.array([_probe(room.session.args, TURNS[i % len(TURNS)], tones) for i in range(len(switches))])
        at = np.searchsorted(switches, times - 0.12, side="right") - 1
        audio = np.zeros(len(times))
        for i, frequency in enumerate(rig.frequencies):
            sound = rig._hear(frequency)
            ear = sound[1 + rig.side]
            noise = ear[0] * noise_mac[i] / sound[0, 0]
            tone = (noise + commands[at, i] @ ear[1:]) * np.exp(1j * (2 * np.pi * frequency * times + 1.0))
            audio += tone.real
        return Take(audio, RATE, switches, commands, np.array([noise_mac, noise_mac]))

    return take


def test_a_short_pause_at_each_ear_starts_cancelling_there() -> None:
    room = Room(["e", "c", "q"], camera=False)
    room.session.take_raw = raw_sound(room)
    room.session.run()

    assert len(room.session.positions) == 1
    assert sum("Hold the phone at your" in words and "got it" in words for words in room.asked) == 2
    assert min(db for _, _, db in room.checks()) > 10.0, room.checks()


def test_a_reading_that_makes_the_ear_no_quieter_is_taken_again() -> None:
    room = Room(["e", "c", "q"], camera=False)
    good, taken = raw_sound(room), []

    def take(tones: int, long: bool = False) -> Take:
        found = good(tones, long)
        taken.append(long)
        if len(taken) == 1:  # the noise at the Mac read with the opposite phase: the anti-tone then adds
            return Take(found.audio, found.rate, found.switches, found.commands, -found.mac)
        return found

    room.session.take_raw = take
    room.session.run()

    assert taken == [False, True, False], (taken, room.said)
    assert min(db for _, _, db in room.checks()) > 10.0, room.checks()


def test_speakers_that_cancel_alike_are_not_taken_for_silence() -> None:
    """As at one spot on the real Macs: each speaker's turn left a third of the noise, and both sounded the same."""
    switches = np.arange(0.0, 9.0, TURN_SEC)
    commands = np.array([0.06 * np.array(TURNS[i % len(TURNS)], dtype=complex) for i in range(len(switches))])
    times = np.arange(int(2.4 * RATE)) / RATE
    noise, path = 1.2e-4, (0.4e-4 - 1.2e-4) / 0.06
    for late in (0.1, 0.45, 0.8, 1.15, 1.5):
        at = np.searchsorted(switches, times + late, side="right") - 1
        tone = (noise + commands[at] @ np.array([path, path])) * np.exp(2j * np.pi * 150.0 * times)
        audio = tone.real + np.random.default_rng(2).normal(scale=3e-5, size=len(times))
        hold = solve_hold(*demodulate(audio, RATE, 150.0), switches, commands, DELAYS, noise)
        assert abs(abs(hold.noise) / noise - 1.0) < 0.15, (late, hold)
        assert np.abs(hold.paths / hold.noise * noise - path).max() < 0.2 * abs(path), (late, hold)


class Streaming:
    """A phone that streams: each ask gives the next tenth of a second."""

    def __init__(self, lose: bool = False) -> None:
        self.sent, self.lose, self.recorded = 500, lose, False

    def stream(self, clock: str, after: int):
        if not clock:
            return "a", 8000.0, 0, np.zeros(self.sent)
        samples = np.arange(after, after + 800, dtype=float)
        return "a", 8000.0, after + (1 if self.lose else 0), samples

    def record(self, label: str, seconds: float):
        self.recorded = True
        return np.zeros(int(seconds * 48000)), 48000


def test_the_streamed_sound_is_taken_and_a_lost_block_falls_back_to_recording() -> None:
    audio, rate = _record(Streaming(), 0.3)
    assert rate == 8000 and np.array_equal(audio, np.arange(500, 2900))
    broken = Streaming(lose=True)
    assert _record(broken, 0.3)[1] == 48000 and broken.recorded


def test_a_tone_whose_anti_tone_does_not_help_is_left_out_and_the_others_go_on() -> None:
    room = Room(["e", "c", "q"], camera=False)
    good = raw_sound(room)

    def take(tones: int, long: bool = False) -> Take:
        found = good(tones, long)
        mac = found.mac.copy()
        mac[:, 1] *= -1  # the second tone's noise at the Mac read upside down, every time: its anti-tone adds
        return Take(found.audio, found.rate, found.switches, found.commands, mac)

    room.session.take_raw = take
    room.session.run()

    assert room.session.left_out == {1}, room.said
    assert any("is left out" in words for words in room.said)
    assert not any(np.any(np.abs(decode(e["commands"])[1]) > 0) for e in room.session.history
                   if e["kind"] == "following"), "something was played on the tone left out"


def test_a_loud_tone_does_not_count_into_the_reading_of_its_neighbour() -> None:
    times = np.arange(int(0.4 * RATE)) / RATE
    audio = np.cos(2 * np.pi * 150.0 * times) + 0.1 * np.cos(2 * np.pi * 300.0 * times + 1.0)

    _, both = demodulate_all(audio, RATE, [150.0, 300.0])

    assert np.abs(both[1] - 0.1 * np.exp(1j)).max() < 0.005, np.abs(both[1])


def test_bursts_of_other_noise_do_not_spoil_a_reading() -> None:
    rng = np.random.default_rng(1)
    t = np.arange(3 * RATE) / RATE
    audio = 2e-5 * np.sin(2 * np.pi * 300 * t) + 1e-6 * rng.standard_normal(t.size)
    for start in range(RATE // 4, t.size - RATE // 4, RATE // 2):
        audio[start : start + RATE // 50] += 1e-4 * rng.standard_normal(RATE // 50)

    _, heard = demodulate_all(audio, RATE, [150.0, 300.0])

    assert np.abs(np.abs(heard[1]) - 2e-5).max() < 2e-6


class Wandering:
    """A camera that sees the head at another still place each time the last one has been measured."""

    def __init__(self, room: Room) -> None:
        self.room, self.looks = room, 0

    def offset(self) -> np.ndarray:
        self.looks += 1
        step = self.looks // 12
        return np.array([0.03 * (step % 7), 0.03 * (step // 7), 0.0])

    def restart(self) -> None:
        pass


def test_many_places_are_measured_and_the_nearest_ones_aim() -> None:
    room = Room(["e", "c", "q"], camera=False)
    session = SpotEars(room.rig, room.desk, room.desk, args=room.session.args, positions=1, head=Wandering(room),
                       max_tones=2, read=room.read, tell=room.tell, clock=room.desk.clock, sleep=room.desk.sleep)
    room.session = session
    session.take_raw = raw_sound(room)
    # While the spots are measured nothing is typed: Enter there means "that is enough".
    session.read = lambda: None if session.references and session.spots is None and not room.answer else room.read()
    session.run()

    assert [len(spots.places) for spots in session.spots] == [SPOTS, SPOTS], room.said
    assert session.spots[0].heard.shape == (SPOTS, 2, 3)
    assert min(db for _, _, db in [(e["aim"], e["side"], e["reduction_db"])
                                    for e in session.history if e["kind"] == "check"]) > 10.0
