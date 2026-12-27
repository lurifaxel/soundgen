import numpy as np

import scripts.always_on as script
from noise_cancelling.always_on.chair import Chair
from noise_cancelling.always_on.rehearse_live import at_ears_db, made_up


class Camera:
    """A made-up `WatchApart`: who is in the chair follows the sound's clock."""

    def __init__(self, live) -> None:
        self.live, self.there, self.working = live, True, True

    def seeing(self) -> bool:
        return self.working

    def middle(self):
        return np.zeros(3) if self.there else None


def test_quiet_on_an_empty_chair_and_back_with_the_face() -> None:
    live = made_up({100.0: 0.01}, dead_hz=None)
    camera = Camera(live)
    chair = Chair(camera)

    def run(seconds: int) -> None:
        began = live.at
        script.run(live, lambda: None, began / 48_000 + seconds, chair)

    run(45)
    assert at_ears_db(live, 100.0) < -3
    camera.there = False
    run(7)
    assert at_ears_db(live, 100.0) < -3  # a face lost for a few seconds changes nothing
    run(10)
    assert at_ears_db(live, 100.0) == 0.0
    camera.there = True
    run(8)
    assert at_ears_db(live, 100.0) < -3


def test_a_camera_that_cannot_tell_leaves_the_sound_on() -> None:
    camera = Camera(None)
    camera.there = False
    assert Chair(camera).face()  # never saw anyone: dark, or the lid turned away
    chair = Chair(camera)
    camera.there = True
    assert chair.face()
    camera.there = False
    assert not chair.face()
    camera.working = False
    assert chair.face()
    assert Chair().face()
