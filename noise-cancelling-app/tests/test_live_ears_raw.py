"""A pause of under two seconds at each ear is enough to start cancelling, in the made-up room."""

from __future__ import annotations

import numpy as np
from test_live_ears import Room

from noise_cancelling.ear_session import _probe
from noise_cancelling.live_ears_raw import Take
from noise_cancelling.solve.raw_hold import TURN_SEC, TURNS

RATE = 4000


def raw_sound(room: Room):
    """What the phone would record at the ear asked for, while the speakers take turns."""

    def take(tones: int) -> Take:
        rig = room.rig
        noise_mac = rig.mac_tones(0.25)[0]
        times = np.arange(int(1.9 * RATE)) / RATE
        switches = np.arange(-1.0, 3.0, TURN_SEC)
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
    assert sum("Hold the phone at your" in words and "two seconds" in words for words in room.asked) == 2
    assert min(db for _, _, db in room.checks()) > 10.0, room.checks()
