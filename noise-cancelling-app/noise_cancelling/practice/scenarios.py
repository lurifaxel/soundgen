"""What is tried: tonight's two runs as they went, then one thing going wrong at a time."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from noise_cancelling.practice import measured
from noise_cancelling.practice.person import Event

SPEAKER_TEST = "each speaker plays"
LEFT = "LEFT ear, microphone"
RIGHT = "RIGHT ear, microphone"
CANCEL = "Put the phone down"


@dataclass(frozen=True)
class Scenario:
    about: str
    events: Callable[[], list[Event]] = list
    ears: str = "quarter"  # see `World`
    noise: str = "hum"  # or "fan"
    options: tuple[str, ...] = ("--max-tones", "1")  # as typed after first_run.py tonight
    retries: int = 2
    quits: bool = False  # see `Person`
    right_ear_db: float = 0.0
    speakers_db: float = 0.0  # how much weaker or stronger both ears hear the speakers
    camera: bool = False  # follows the head; without it the run has `--no-camera`
    presses: tuple[tuple[float, str], ...] = ()  # keys typed while listening: seconds into it, and the line


def stall(world, phone):
    world.stall_due = True


def volume(percent: int):
    def turn(world, phone):
        world.volume = percent

    return turn


def phone_moves(side: str, speakers: complex = 0.6 + 0.4j, noise: complex = 1.1 - 0.2j):
    """The phone slides away from the ear: what it hears of the speakers and the noise changes."""

    def move(world, phone):
        world.gain[side] *= speakers
        world.noise_gain[side] *= noise

    return move


def phone_back(side: str, speakers: complex = 0.6 + 0.4j, noise: complex = 1.1 - 0.2j):
    return phone_moves(side, 1 / speakers, 1 / noise)


def faint_right(factor: float):
    """The right ear's first reading tonight came out fainter and unsteadier than the desk alone explains."""

    def change(world, phone):
        world.gain["right"] *= factor
        world.unsteady = 0.1 if factor < 1 else 0.03

    return change


def lock(world, phone):
    phone.locked = True


def unlock(world, phone):
    phone.locked = False


def left_retry(world, phone):
    world.left_override = measured.LEFT_RETRY


def face(hidden: bool):
    def turn(world, phone):
        world.face_hidden = hidden

    return turn


def head_goes(metres_right: float):
    def move(world, phone):
        world.head = np.array((metres_right, 0.0, 0.0))

    return move


FOLLOW = {"camera": True, "options": ("--max-tones", "1", "--positions", "4")}


LISTEN = {"options": ("--max-tones", "1", "--listen")}
LISTENING = ((15.0, ""), (25.0, ""), (35.0, "q"))  # off, on again, then on to the blind rounds


def noise_turned(side: str):
    def turn(world, phone):
        world.noise_gain[side] = -1.0 + 0j

    return turn


def unsteady(share: float):
    """The noise at the ears differs this much from one second to the next, as some of tonight's holds did."""

    def shake(world, phone):
        world.unsteady = share

    return shake


SCENARIOS = {
    "hum-run-22-05": Scenario(
        "tonight's first hum run: a stall in the left hold, then the volume turned up with the keys", ears="tonight",
        events=lambda: [Event(LEFT, stall, 20.0, words="the sound stalls"),
                        Event("Problem with", volume(100), words="you turn the volume up with the keys")],
        retries=3),
    "bathroom-run-22-36": Scenario(
        "tonight's second hum run: a stall in the speaker test, a quiet left ear, turned up, still quiet",
        ears="tonight", retries=2, quits=True, options=("--max-tones", "1", "--max-volume", "75"),
        events=lambda: [Event(SPEAKER_TEST, stall, 5.0, words="the sound stalls"), Event(RIGHT, faint_right(0.6)),
                        Event(RIGHT, faint_right(1 / 0.6), nth=2), Event(LEFT, unsteady(0.12), nth=2),
                        Event(LEFT, left_retry, nth=3)]),
    "baseline": Scenario("nothing goes wrong, ears that hear the speakers well enough"),
    "speakers-as-tonight": Scenario("nothing goes wrong, the speakers as tonight's ears heard them", ears="tonight",
                                    retries=3),
    "stall-in-hold": Scenario("the sound stalls in the middle of the left hold",
                              events=lambda: [Event(LEFT, stall, 20.0, words="the sound stalls")]),
    "stall-while-cancelling": Scenario("the sound stalls while cancelling",
                                       events=lambda: [Event(CANCEL, stall, 20.0, words="the sound stalls")]),
    "volume-up-in-hold": Scenario("you turn the volume up during the right hold",
                                  events=lambda: [Event(RIGHT, volume(70), 15.0, words="you press volume up")]),
    "volume-up-while-cancelling": Scenario(
        "you turn the volume up while cancelling",
        events=lambda: [Event(CANCEL, volume(55), 20.0, words="you press volume up")]),
    "phone-moves-in-hold": Scenario("the phone moves in the middle of the left hold",
                                    events=lambda: [Event(LEFT, phone_moves("left"), 18.0, words="the phone moves"),
                                                    Event(LEFT, phone_back("left"), nth=2)]),
    "phone-slips-a-little": Scenario(
        "the phone slips a little in the left hold: the speakers sound a quarter different to it",
        events=lambda: [Event(LEFT, phone_moves("left", 0.85 + 0.2j, 1.0), 18.0, words="the phone slips"),
                        Event(LEFT, phone_back("left", 0.85 + 0.2j, 1.0), nth=2),
                        Event(RIGHT, phone_back("left", 0.85 + 0.2j, 1.0))]),
    "phone-locked": Scenario(
        "the phone locks during the right hold and is unlocked half a minute later",
        events=lambda: [Event(RIGHT, lock, 15.0, words="the phone locks"),
                        Event(RIGHT, unlock, 45.0, words="you unlock the phone")]),
    "phone-stays-locked": Scenario("the phone is locked from the left hold on",
                                   events=lambda: [Event(LEFT, lock, 1.0, words="the phone locks")]),
    "right-ear-weaker": Scenario("the right ear hears the speakers 14 dB weaker than the left", right_ear_db=-14.0),
    "quiet-speakers": Scenario("both ears hear the speakers 10 dB weaker", speakers_db=-10.0, retries=3),
    "listen": Scenario("you listen, switch it off and on, and then guess blind", presses=LISTENING, **LISTEN),
    "listen-stall": Scenario(
        "the sound stalls in a blind round", presses=LISTENING, **LISTEN,
        events=lambda: [Event("on or off?", stall, 6.0, nth=2, words="the sound stalls")]),
    "quick": Scenario("the quick mode: one hold beside your left ear",
                      options=("--max-tones", "1", "--quick", "left")),
    "quick-near-only": Scenario("the quick mode, caring only about the left ear",
                                options=("--max-tones", "1", "--quick", "left", "--near-only")),
    "quick-stall": Scenario(
        "the quick mode, with a sound stall during the hold",
        options=("--max-tones", "1", "--quick", "left"),
        events=lambda: [Event("cm out from your", stall, 15.0, words="the sound stalls")]),
    "quick-far-ear-louder": Scenario(
        "the quick mode, with the noise the other way round at your right ear",
        options=("--max-tones", "1", "--quick", "left"),
        events=lambda: [Event("cm out from your", noise_turned("right"), words="the right ear differs")]),
    "follow": Scenario("the camera follows your head from four places", **FOLLOW),
    "follow-face-hidden-at-check": Scenario(
        "the phone hides your face from the camera while you check an ear", **FOLLOW,
        events=lambda: [Event("Hold the phone at your LEFT ear again", face(True), words="your face is hidden"),
                        Event("Move your head about 5 cm", face(False))]),
    "follow-face-lost-a-while": Scenario(
        "you look away for ten seconds while cancelling", **FOLLOW,
        events=lambda: [Event(CANCEL, face(True), 10.0, words="you look away"),
                        Event(CANCEL, face(False), 20.0, words="you look back")]),
    "follow-head-leaves": Scenario(
        "you lean 25 cm to the side while cancelling, and come back", **FOLLOW,
        events=lambda: [Event(CANCEL, head_goes(0.25), 10.0, words="you lean away"),
                        Event(CANCEL, head_goes(0.0), 20.0, words="you sit back")]),
    "follow-no-face": Scenario("the camera never sees your face", **FOLLOW,
                               events=lambda: [Event("Start the noise", face(True), words="too dark to see you")]),
    "fan": Scenario("the fan instead of the hum, with its own tones, up to five", noise="fan", options=()),
}
