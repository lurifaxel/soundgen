"""Live ear mode with a third speaker, rehearsed on a made-up desk (`extra_desk.py`)."""

from types import SimpleNamespace

import pytest
from extra_desk import DeskRig

from noise_cancelling import ear_session, live_ears_run
from noise_cancelling.extra_speaker import JUMPING, NOT_AS_MEASURED, NOT_HEARD, ExtraRig
from noise_cancelling.live_ears import LiveEars
from noise_cancelling.play import devices


class Run:
    """Cancels for `seconds` after the measuring, with `events` done to the desk at their times."""

    def __init__(self, seconds: float = 45.0, ppm: float = 20.0, events: dict | None = None,
                 extra: bool = True, prepare=None, keys: tuple = ()) -> None:
        self.desk = DeskRig(ppm)
        if prepare:
            prepare(self.desk)
        self.rig = ExtraRig(self.desk, self.desk.extra) if extra else self.desk
        self.seconds, self.events = seconds, dict(events or {})
        self.said, self.answers, self.began, self.db = [], 0, None, {}
        self.keys = list(keys)  # typed one after another, 8 s apart
        args = ear_session.parse_args([])
        self.session = LiveEars(self.rig, None, self, args=args, max_tones=2, read=self.read, tell=self.tell,
                                clock=self.clock, sleep=self.desk.sleep, start="ears")
        self.session.extra = self.rig if extra else None
        self.session.run()

    def set_balance(self, *how) -> None:
        pass

    def set(self, *how) -> None:
        pass

    def clock(self) -> float:
        return self.desk.mac.heard_samples / 48_000

    def tell(self, words: str) -> None:
        self.said.append(words)
        if words.startswith("asked: "):
            self.desk.side = "right" if "RIGHT" in words else "left"
            self.answers += 1
        if words.startswith("now: at the ears") and self.began is None:
            self.began = self.clock()

    def read(self) -> str | None:
        if self.answers:
            self.answers -= 1
            return ""
        if self.began is None:
            return None
        for after in [t for t in self.events if self.clock() - self.began >= t]:
            self.events.pop(after)(self.desk)
        if self.keys and self.clock() - self.began >= 8.0:
            self.began = self.clock()
            return self.keys.pop(0)
        if self.clock() - self.began < self.seconds:
            return None
        self.db = {side: self.desk.quieter_db(side) for side in ("left", "right")}
        return "q"

    def notes(self, kind: str) -> list[dict]:
        return [note for note in self.session.history if note["kind"] == kind]


@pytest.mark.parametrize("ppm", [3.0, 20.0, -150.0])
def test_a_drifting_speaker_is_followed_and_the_ears_stay_quiet(ppm) -> None:
    run = Run(ppm=ppm)

    assert not run.rig.dropped, run.said
    assert abs(run.rig.pilot.rate * 1e6 - ppm) < 1.0
    assert min(run.db.values()) > 15.0, run.db
    proofs = [note["off"] for note in run.notes("extra proof") if note["off"] is not None]
    assert proofs and max(proofs) < 0.2, proofs


def test_without_following_its_clock_the_same_drift_spoils_it(monkeypatch) -> None:
    monkeypatch.setattr("noise_cancelling.extra_speaker.ExtraPlayer.steer", lambda *how: None)

    run = Run(ppm=20.0)

    assert run.rig.dropped or min(run.db.values()) < 10.0, run.db


def _skip(seconds: float):
    def apply(desk) -> None:
        desk.skipped += seconds

    return apply


@pytest.mark.parametrize("skip_sec", [20e-6, 0.0008, -0.0021])
def test_a_skip_in_its_sound_is_made_up_for(skip_sec) -> None:
    run = Run(events={8.0: _skip(skip_sec)})

    assert not run.rig.dropped, run.said
    assert min(run.db.values()) > 15.0, run.db


def test_a_speaker_that_keeps_skipping_is_dropped_and_the_macs_go_on() -> None:
    run = Run(seconds=50.0, events={t: _skip(0.0007 * (-1) ** t) for t in (6, 9, 12, 15, 18)})

    assert run.rig.dropped == JUMPING, run.said
    assert [note["why"] for note in run.notes("extra dropped")] == [JUMPING]
    assert min(run.db.values()) > 10.0, run.db
    assert not run.desk.extra.tones  # silent


def test_a_speaker_that_was_moved_is_found_out_and_dropped() -> None:
    def move(desk) -> None:
        desk.gain = -1.0

    run = Run(seconds=80.0, events={15.0: move})

    assert run.rig.dropped == NOT_AS_MEASURED, run.said
    assert min(run.db.values()) > 10.0, run.db


def test_a_speaker_whose_pilot_is_not_heard_is_left_out_from_the_start() -> None:
    def off(desk) -> None:
        desk.gain = 0.0

    run = Run(prepare=off)

    assert run.rig.dropped == NOT_HEARD and run.rig.speakers == 2
    assert any("going on without the extra speaker" in words for words in run.said)
    assert min(run.db.values()) > 10.0, run.db


def test_without_one_the_desk_cancels_as_before() -> None:
    run = Run(extra=False)

    assert min(run.db.values()) > 15.0, run.db


def test_checking_an_ear_and_aiming_again_work_with_three_speakers() -> None:
    run = Run(seconds=15.0, keys=("c", "a"))

    assert not run.rig.dropped, run.said
    checks = run.notes("check")
    assert len(checks) == 2 and min(note["reduction_db"] for note in checks) > 10.0, checks
    assert run.notes("realigned")


def test_the_command_opens_the_named_speaker_and_keeps_the_mac_only_ways_out(monkeypatch, tmp_path) -> None:
    opened = []
    stream = SimpleNamespace(start=lambda: opened.append("started"))
    monkeypatch.setattr(live_ears_run.sd, "OutputStream", lambda **how: opened.append(how["device"]) or stream)
    monkeypatch.setattr(devices, "resolve_output_device", lambda name, role: (7, name))
    args = SimpleNamespace(holds=False, sweep=True, unattended=0.0, pause=2.4)

    rig, more = live_ears_run._with_extra("rig", "JBL Flip")
    how = live_ears_run._how_to_measure(args, bool(more), rig, None, None)

    assert isinstance(rig, ExtraRig) and more == [stream] and opened == [7, "started"]
    assert how == {"sweep": False, "take_raw": None, "store": None}
    assert live_ears_run._with_extra("rig", "") == ("rig", [])
