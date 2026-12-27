"""A made-up listener who hears both ears of the made-up room finds an anti-tone that quiets them."""

from __future__ import annotations

from collections import deque

import numpy as np
import pytest

from noise_cancelling import ear_session
from noise_cancelling.by_ear import ByEar
from noise_cancelling.first_run.rehearsal import SimulatedRig
from noise_cancelling.listen.tones import a_weighting_db, heard_tones
from noise_cancelling.solve import start_guess
from noise_cancelling.solve.by_ear_search import KnobSearch
from noise_cancelling.solve.by_ear_slide import Slides
from noise_cancelling.solve.ear_aim import Reference
from noise_cancelling.solve.steady_follow import SteadyFollower
from noise_cancelling.user_mode import by_ear_screens
from noise_cancelling.user_mode.by_ear_screens import QuietByEar


class Listener:
    """Hears the new setting, switches back to the old one, and says which was quieter."""

    def __init__(self, rig: SimulatedRig, answers: int) -> None:
        self.rig, self.left, self.heard, self.keys = rig, answers, [], ["n"]
        self.waits = 0
        self.at_end, self.idle, self.idle_levels = np.ones(2), 300, []

    def level(self) -> np.ndarray:
        """What is left at each ear, as a share of the noise there."""
        noise, paths = self.rig.ears(0)[:, 0], self.rig.ears(0)[:, 1:]
        playing = self.rig.commands[0] * np.exp(1j * self.rig.drifts[0] * self.rig.now)
        return np.abs(noise * self.turn() + paths @ playing) / np.abs(noise)

    def turn(self) -> complex:
        """The noise as it stands now against the Mac, read off the made-up room's Mac microphone."""
        heard = self.rig._heard(0)[0] - self.rig._paths[0][0, 1:] @ (
            self.rig.commands[0] * np.exp(1j * self.rig.drifts[0] * self.rig.now))
        return complex(heard / self.rig._paths[0][0, 0])

    def read(self) -> str | None:
        self.waits += 1
        if self.waits % 3:  # listen for a few readings
            return None
        if self.left == 0:  # go back to the setting before, which is the best, and stop
            self.left = -1
            return "t"
        if self.left < 0:
            self.at_end = self.level()
            self.idle -= 1
            if self.idle > 0:  # nobody presses anything for a while: what was found has to stay
                self.idle_levels.append(float(np.linalg.norm(self.at_end)))
                return None
            return "q"
        self.heard.append(self.level())
        if len(self.heard) == 1:
            return "t"  # hear the old one
        self.left -= 1
        new, old = self.heard
        self.heard = []
        return "y" if np.linalg.norm(new) < 0.97 * np.linalg.norm(old) else "n"


def test_the_made_up_listener_gets_both_ears_quieter() -> None:
    rig = SimulatedRig()
    listener = Listener(rig, answers=15)
    session = ByEar(rig, ear_session.parse_args([]), read=listener.read, say=lambda words: None,
                    clock=lambda: rig.now)
    session.run()
    gained = -20.0 * np.log10(listener.at_end)
    assert not session.followers[0].lost
    assert min(gained) > 6.0, gained
    assert max(listener.idle_levels) < 1.0  # left alone, it is never louder than the noise
    assert np.abs(rig.commands).max() == 0.0  # silent at the end


def test_a_second_tone_is_tuned_without_losing_the_first() -> None:
    rig = SimulatedRig()
    keys = [None] * 5 + ["y"] + [None] * 5 + ["s"] + [None] * 5 + ["y", "o", "y", "o"] + [None] * 5 + ["q"]
    session = ByEar(rig, ear_session.parse_args([]), tones=2, read=lambda: keys.pop(0), say=lambda words: None,
                    clock=lambda: rig.now)
    session.run()
    first, second = session.searches
    assert abs(first.best[0]) > 0.0 and abs(second.best[0]) > 0.0
    assert [one["kind"] for one in session.history] == ["start", "answer", "answer", "off", "on"]


def test_what_was_found_is_offered_first_the_next_time(tmp_path) -> None:
    store = tmp_path / "saved.json"

    def run(keys: list) -> ByEar:
        rig = SimulatedRig()
        session = ByEar(rig, ear_session.parse_args([]), read=lambda: keys.pop(0), say=lambda words: None,
                        clock=lambda: rig.now, store=store)
        session.run()
        return session

    first = run([None, None, *["y", None, "n", None] * 3, "q"])
    later = run([None, None, "q"])
    found, offered = first.searches[0], later.searches[0]
    again = offered.candidate()[0] / later._at_mac(0)
    assert again == pytest.approx(found.best[0] / first._at_mac(0), rel=0.05)


def test_the_search_stays_within_its_largest_setting() -> None:
    search = KnobSearch(scale=1.0, largest=1.5)
    for i in range(10):
        search.answer(i % 2 == 0)
        assert abs(search.candidate()[0]) <= 1.5 + 1e-9
        assert abs(search.best[0]) <= 1.5 + 1e-9


def test_it_silences_everything_if_the_noise_seems_to_grow() -> None:
    rig = SimulatedRig()
    reads: list = []

    def read() -> str | None:
        reads.append(None)
        if len(reads) == 20:
            rig._paths[0][0, 0] *= 3.0  # the noise at the Mac, three times as loud
        return "q" if len(reads) > 400 else None

    session = ByEar(rig, ear_session.parse_args([]), read=read, say=lambda words: None, clock=lambda: rig.now)
    session.run()
    assert session.history[-1]["kind"] == "lost" and len(reads) < 100, session.history
    assert np.abs(rig.commands).max() == 0.0


def test_a_listener_who_slides_gets_both_ears_quieter() -> None:
    rig = SimulatedRig()
    ears, lines, seen = Listener(rig, 0), [], []

    def read() -> str | None:
        """Every few readings: move the slider on, or stop where it was quietest and confirm."""
        reads.append(None)
        session_slides = session.searches[0]
        if session.asking:  # "Is it quieter?": no, so that the sliders are tried
            return "n"
        if session_slides.over:
            seen.append(ears.level())
            return "q" if len(seen) > 60 else None
        if len(reads) % 4:
            return None
        if lines:
            return lines.pop(0)
        if tried:
            loud.append((float(np.sum(ears.level() ** 0.6)), tried[-1]))  # as loudness adds up over two ears
        if len(loud) < len(places):
            tried.append(places[len(loud)])
            return f"v {tried[-1]}"
        lines.append("y")
        best = min(loud)[1]
        loud.clear()
        tried.clear()
        return f"v {best}"

    places, tried, loud, reads = [i / 40 for i in range(41)], [], [], []  # a real slider has a thousand places
    session = QuietByEar(rig, ear_session.parse_args([]), read=read, say=lambda words: None,
                         show=lambda screen: None, clock=lambda: rig.now)
    session.run()
    assert not session.why, session.history
    gained = -20.0 * np.log10(seen[-1])  # one knob for two ears: what sounds least leaves one ear less quiet
    assert min(gained) > 5.0 and np.mean(gained) > 9.0, gained


def test_the_start_can_be_heard_off_and_on_and_then_kept() -> None:
    rig = SimulatedRig()
    quiet = [None] * 100  # it is read twelve times a reading
    keys = [*quiet, "t", *quiet, "t", *quiet, "y", *quiet, "q"]
    screens, playing = [], []

    def read() -> str | None:
        playing.append(float(np.abs(rig.commands).max()))
        return keys.pop(0) if keys else "q"

    session = QuietByEar(rig, ear_session.parse_args([]), read=read, say=lambda words: None, show=screens.append,
                         clock=lambda: rig.now)
    session.run()
    assert [one["title"] for one in screens if one["screen"] == "ask"] == [
        "Is it quieter?", "This is without", "Is it quieter?"]
    assert min(playing) == 0.0 and max(playing) > 0.0 and screens[-1]["title"] == "It's quiet now"
    assert session.searches[0].worth_keeping and screens[-1]["screen"] == "quiet"


def test_the_strength_slider_of_a_loud_hum_ends_at_the_limit() -> None:
    slides = Slides(1 + 0j, 1.5)  # the likely strength, 1.8, is past the limit
    assert slides.too_loud and slides.at_limit
    slides.confirm()  # the timing
    assert slides.position == 1.0
    slides.confirm()
    assert slides.over and abs(slides.best[0]) == pytest.approx(1.5)


def test_the_start_guess_goes_by_pitch_and_model(monkeypatch) -> None:
    monkeypatch.setattr(start_guess, "_profiles", lambda: {"general": [[100, 0, 0], [200, 20, 90]],
                                                           "Mac9,9": [[100, 6, 10]]})
    between = start_guess.start_guess(2 ** 0.5 * 100, "unknown")
    assert abs(between) == pytest.approx(10 ** 0.5) and np.angle(between, deg=True) == pytest.approx(45.0)
    assert abs(start_guess.start_guess(400, "Mac9,9")) == pytest.approx(10 ** 0.3)  # its own, held outside


def test_the_timing_goes_all_round_and_the_strength_from_nothing_to_the_limit() -> None:
    slides = Slides(1 + 0j, 100.0)
    assert abs(slides.best[0]) == pytest.approx(10 ** 0.25) and np.angle(slides.best[0], deg=True) == pytest.approx(42.0)
    slides.position = 0.75  # half way to the end turns far less than half way round: the middle is stretched out
    assert np.angle(slides.candidate()[0], deg=True) == pytest.approx(42.0 + 180 * 0.25625)
    slides.position = 0.5
    slides.confirm()
    assert slides.candidate()[0] == pytest.approx(slides.best[0])  # the strength slider starts where it was
    slides.position = 0.0
    assert abs(slides.candidate()[0]) == pytest.approx(100.0 * 10 ** -2.5)
    slides.position = 1.0
    slides.confirm()
    assert abs(slides.best[0]) == pytest.approx(100.0) and slides.done == 4 - 2  # not put up again
    assert len(slides.slides) == 4  # but so far off that both come once more


def test_one_speaker_at_a_time_helps_ears_that_need_different_settings(monkeypatch) -> None:
    rig = SimulatedRig()
    hear = rig._hear

    # Measured at axel's ears at 200 Hz, 2026-12-27: the noise and the two speakers at each ear, and the speakers
    # at the Mac. One setting for both gives 2 dB there.
    noise_at_ears = np.array([0.000908 + 0.060326j, 0.03293 + 0.024516j])
    at_ears = np.array([[-0.000484 + 0.000577j, -0.00027 + 0.000219j], [-0.000297 + 0.000223j, -0.000293 - 0.00021j]])
    at_mac = np.array([-0.027901 - 0.016408j, -0.006548 + 0.001251j])

    def apart(frequency: float) -> np.ndarray:
        sound = hear(frequency)
        sound[1:3, 0] = noise_at_ears * sound[0, 0]
        sound[1:3, 1:] = at_ears * (sound[0, 1:].sum() / at_mac.sum())
        return sound

    rig._hear = apart
    monkeypatch.setattr(by_ear_screens, "EARS_DIFFER_HZ", 100.0)  # the made-up hum is 150 Hz
    ears = Listener(rig, 0)
    screens, tried, loud, lines, reads, together, apart_ = [], [], [], [], [], [], []

    def read() -> str | None:
        reads.append(None)
        if len(reads) % 24:
            return None
        if lines:
            return lines.pop(0)
        slides = session.searches[0]
        if session.asking:
            return "n"
        if slides.over:
            (together if session.sides is None else apart_).append(float(np.sum(ears.level() ** 2)))
            if session.sides is None:
                return "1" if len(together) > 20 else None
            return "q" if len(apart_) > 20 else None
        if tried:
            loud.append((float(np.sum(ears.level() ** 2)), tried[-1]))
        if len(loud) < 21:
            tried.append(len(loud) / 20)
            return f"v {tried[-1]}"
        lines.append("y")
        best = min(loud)[1]
        loud.clear()
        tried.clear()
        return f"v {best}"

    session = QuietByEar(rig, ear_session.parse_args([]), read=read, say=lambda words: None, show=screens.append,
                         clock=lambda: rig.now)
    session.run()
    assert not session.why, session.history
    assert any("Left speaker" in one["text"] for one in screens)
    assert 10.0 * np.log10(together[-1] / apart_[-1]) > 3.0, (together[-1], apart_[-1])


def test_hearing_the_hum_again_corrects_a_pitch_read_wrong() -> None:
    follower = SteadyFollower.__new__(SteadyFollower)
    follower.reference, follower.drift, follower._loudness = Reference(np.ones(2), 0.0), 0.0, deque()
    wrong = 2.0 * np.pi * 0.004  # rad/s that the hum turns, which the first listen did not see
    early, late = np.arange(0.0, 11.0, 0.5), np.arange(40.0, 43.0, 0.5)
    follower.hold_from(early, np.ones(len(early), dtype=complex))
    slipped = follower.hear_again(late, np.exp(1j * wrong * (late - 10.0)))
    assert slipped == pytest.approx(wrong * 31.25)
    assert follower.followed_phase(60.0) == pytest.approx(wrong * 50.0, abs=0.4)


@pytest.mark.parametrize("off_pitch_hz", [0.0, 0.05])  # how wrong the speaker test left the pitch
def test_in_a_dip_the_hum_is_found_by_level_first_and_quietens(off_pitch_hz: float) -> None:
    """The MacBook hears the hum 30 dB weaker than the ears do, so what cancels there is next to nothing."""
    rig = SimulatedRig()
    hear = rig._hear

    def in_a_dip(frequency: float) -> np.ndarray:
        sound = hear(frequency)
        sound[0, 0] *= 0.03  # the noise at the MacBook microphone, not at the ears
        return sound

    rig._hear = in_a_dip
    ears = Listener(rig, 0)
    screens, tried, seen = [], [], []
    session_class = QuietByEar

    test_speakers = session_class._test_speakers

    def mistuned(self) -> tuple[list, list]:
        found = test_speakers(self)
        rig.drift += 2.0 * np.pi * off_pitch_hz
        return found

    def read() -> str | None:
        reads.append(None)
        slides = session.searches[0]
        if slides.over:
            seen.append(ears.level())
            return "q" if len(seen) > 200 else None
        if len(reads) % 24:
            return None
        if lines:
            return lines.pop(0)
        what = slides.slides[slides.done][0]
        if tried:
            left = ears.level() ** 0.6
            loud.append((float(np.sum(left)), tried[-1]))
        if len(loud) < 41:
            tried.append(len(loud) / 40)
            return f"v {tried[-1]}"
        # The level is left where the hum first changes by a good deal; the others where it is quietest.
        best = next((at for heard, at in loud if abs(heard - loud[0][0]) > 0.3), 1.0) if what == "level" else min(loud)[1]
        lines.append("y")
        loud.clear()
        tried.clear()
        return f"v {best}"

    lines, loud, reads = [], [], []
    session_class._test_speakers = mistuned
    session = QuietByEar(rig, ear_session.parse_args([]), read=read, say=lambda words: None, show=screens.append,
                         clock=lambda: rig.now)
    try:
        session.run()
    finally:
        session_class._test_speakers = test_speakers
    assert session.faint and not session.why, session.history
    checked = [event for event in session.history if event["kind"] == "checked"]
    assert checked and max(abs(event["slipped_deg"]) for event in checked) < 30.0
    assert sum(line["kind"] == "followed" for line in session.history) > 10
    first = next(one for one in screens if one["screen"] == "slide")
    assert first["title"] == "Slide right until the hum changes" and "move it about" in first["text"]
    assert [label for label, _ in first["buttons"]] == ["I hear a change"]
    assert np.mean(-20.0 * np.log10(seen[-1])) > 6.0, -20.0 * np.log10(seen[-1])


@pytest.mark.parametrize("times_the_noise, steady", [(1.5, False), (16.0, True)])
def test_a_loud_anti_tone_is_not_retimed_on_what_is_left_of_itself(times_the_noise: float, steady: bool) -> None:
    """axel, 100 Hz: 16 times the hum at the Mac, the speakers heard a little unlike at the test, timing jumping."""
    paths = np.array([0.11, 0.10], dtype=complex)
    follower = SteadyFollower(Reference(paths, 0.0), np.zeros(2, dtype=complex), 0.06)
    early = np.arange(0.0, 11.0, 0.5)
    follower.hold_from(early, np.full(len(early), 4e-4 + 0j))
    follower.aim_to(np.full(2, times_the_noise / abs(paths.sum()), dtype=complex))
    follower.holding = follower.drowns()
    assert follower.holding == steady
    if steady:
        for at in np.arange(11.0, 40.0, 0.6):
            follower.update(at, 4e-4 + follower.commands(at) @ paths * 1.2 * np.exp(0.3j))
        assert follower.followed_phase(40.0) == pytest.approx(0.0, abs=1e-6) and not follower.why


def test_a_correction_heard_in_silence_is_taken_up_gently() -> None:
    follower = SteadyFollower(Reference(np.ones(2), 0.0), np.ones(2, dtype=complex) * 0.1, 0.06)
    early = np.arange(0.0, 11.0, 0.5)
    follower.hold_from(early, np.full(len(early), 4e-4 + 0j))
    follower.slew = np.radians(8.0)
    follower.update(11.0, 4e-4 + 0j)
    follower._lock = (11.0, np.radians(40.0))  # as a check would find it
    follower.update(12.0, 4e-4 + 0j)
    assert np.angle(follower.previous[1], deg=True) == pytest.approx(8.0)


def test_tones_are_weighed_as_ears_hear_them() -> None:
    """axel, 105 Hz from a phone's speaker: the overtones are what one hears."""
    tones = [{"frequency_hz": hz, "magnitude_dbfs": db} for hz, db in ((105.0, -73.0), (210.0, -74.0), (315.0, -76.0))]
    weighed, share_left = heard_tones(tones, 260.0)
    assert [one["frequency_hz"] for one in weighed] == [210.0, 105.0, 315.0] and share_left > 0.5
    assert a_weighting_db(1000.0) == pytest.approx(0.0, abs=0.1) and a_weighting_db(100.0) == pytest.approx(-19.1, abs=0.2)


@pytest.mark.parametrize("loudest_hz, tested_again", [(150.0, False), (210.0, True)])
def test_a_speaker_test_at_another_tone_than_the_loudest_is_not_reused(monkeypatch, loudest_hz, tested_again) -> None:
    class Rig:
        frequencies = [150.0]

        def find_tones(self, listen_sec: float, max_tones: int) -> list[float]:
            self.frequencies = [loudest_hz]
            return self.frequencies

    reused = []
    monkeypatch.setattr(ByEar, "_test_speakers", lambda self: reused.append(self.references) or ([], []))
    session = QuietByEar(Rig(), ear_session.parse_args([]), read=lambda: None, show=lambda screen: None,
                         references=["measured"])
    session._test_speakers()
    assert reused == [None if tested_again else ["measured"]]
