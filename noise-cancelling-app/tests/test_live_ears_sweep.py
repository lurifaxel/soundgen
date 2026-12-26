"""One sweep of the phone beside each ear measures them, in the made-up room, with a camera that is off."""

from __future__ import annotations

import cmath

import numpy as np

from noise_cancelling.first_run.rehearsal import SimulatedRig
from noise_cancelling.live_ears import LiveEars
from noise_cancelling.room.speaker import best_commands

CAMERA_WRONG = np.array([0.03, -0.02, 0.01])  # the same every time: found by holding the phone at the ear


class SweptRig(SimulatedRig):
    """The phone is where `point` says: at the ear after the prompt, then moving beside it."""

    def __init__(self) -> None:
        super().__init__()
        self.moving = False
        self.point = np.zeros(3)

    def ask(self, prompt: str) -> str:
        self.moving = False
        return super().ask(prompt)

    def phone_tones(self):
        ear = self.scene.head.ears()[self.side]
        outwards = -1.0 if self.side == 0 else 1.0
        away = self.rng.uniform(-1, 1, 3) * (0.0, 0.08, 0.04)
        away[0] = outwards * self.rng.uniform(0.01, 0.08) if self.moving else outwards * 0.01
        self.point = ear + (away if self.moving else (outwards * 0.01, 0.0, 0.0))
        here = self.scene
        heard = []
        for i, frequency in enumerate(self.frequencies):
            sound = self._at(self.point, frequency)
            noise = sound[0] * cmath.exp(1j * (self.drift - self.tuned[i]) * self.now)
            played = self.commands[i] * cmath.exp(1j * self.drifts[i] * self.now)
            error = self.reading_error * abs(sound[0]) * complex(*self.rng.standard_normal(2))
            heard.append(noise + sound[1:] @ played + error)
        assert here is self.scene
        self.now += 1.0
        return np.array(heard) * self._clock(), self.now, 1.0

    def _at(self, point: np.ndarray, frequency: float) -> np.ndarray:
        from noise_cancelling.first_run.rehearsal import NOISE_AT, NOISE_LEVEL
        from noise_cancelling.room.echoes import sound_at

        sources = np.vstack([NOISE_AT, self.scene.speakers])
        sound = sound_at(sources, point[None], self.scene.head, self.scene.room, frequency)[0]
        sound[0] *= NOISE_LEVEL * np.linalg.norm(sources[0] - self.seat)
        sound[1:] *= np.linalg.norm(sources[1:].mean(axis=0) - self.seat) / 2.0
        return sound


class Camera:
    phone_ever_seen = True

    def __init__(self, rig: SweptRig) -> None:
        self.rig = rig

    def phone_from_ear(self, side: int) -> np.ndarray:
        seen = self.rig.point - self.rig.scene.head.ears()[side]
        return seen + CAMERA_WRONG + self.rig.rng.normal(scale=0.004, size=3)

    def phone_to_ear(self, side: int) -> float:
        return float(np.linalg.norm(self.phone_from_ear(side)))

    def offset(self) -> np.ndarray:
        return np.zeros(3)

    def restart(self) -> None:
        pass


def test_a_sweep_measures_the_ears_well_enough_to_cancel_there() -> None:
    rig = SweptRig()
    said: list[str] = []

    def tell(words: str) -> None:
        said.append(words)
        if words.startswith("asked: "):
            rig.ask(words)
        elif words.startswith("now move"):
            rig.moving = True

    session = LiveEars(rig, None, None, head=Camera(rig), max_tones=2, read=lambda: "", tell=tell,
                       clock=lambda: rig.now, sleep=rig.sleep, sweep=True)
    session.calibrate()

    assert len(session.positions) == 5 and any("cm from the ear" in words for words in said)
    assert said.count("that is enough") == 2  # it stopped by itself at both ears
    spread = np.ptp([p.offset for p in session.positions], axis=0)
    assert spread[0] > 0.03 and spread[1] > 0.08
    for tone, frequency in enumerate(rig.frequencies):
        truth = np.array([rig._at(ear, frequency) for ear in rig.scene.head.ears()])
        mac = rig._hear(frequency)[0, 0]
        measured = session.positions[0].tones[tone]
        # Tuned to the noise, `rig.frequencies` and the references' retune carry the same turn for both.
        noise_at_mac = mac * cmath.exp(1j * (rig.drift - rig.tuned[tone]) * rig.now)
        at_ears = truth[:, 0] * cmath.exp(1j * (rig.drift - rig.tuned[tone]) * rig.now)
        aim = best_commands(np.array([ear.paths for ear in measured]),
                            np.array([ear.noise for ear in measured]) * noise_at_mac, 0.06)
        left = np.linalg.norm(at_ears + truth[:, 1:] @ aim) / np.linalg.norm(at_ears)
        assert -20 * np.log10(left) > 12.0, (frequency, -20 * np.log10(left))


def test_nothing_is_pressed_when_the_camera_sees_the_phone_arrive() -> None:
    rig = SweptRig()
    said, spoken = [], []

    def tell(words: str) -> None:
        said.append(words)
        if words.startswith("asked: Hold"):
            rig.ask(words)
        elif words.startswith("asked: Put"):
            rig.point = np.array([0.0, 1.0, -0.5])  # down on the desk
        elif words.startswith("now move"):
            rig.moving = True

    camera = Camera(rig)
    camera.phone_to_ear = lambda side: 0.02 if said[-1].startswith("asked: Hold") else 0.6
    session = LiveEars(rig, None, None, head=camera, max_tones=2, read=lambda: None, tell=tell,
                       clock=lambda: rig.now, sleep=rig.sleep, sweep=True, voice=spoken.append)
    session.calibrate()

    assert len(session.positions) == 5
    assert spoken[1:] == ["Phone at your left ear.", "Now move it about.", "Phone at your right ear.",
                          "Now move it about.", "Done. Put the phone down."]
