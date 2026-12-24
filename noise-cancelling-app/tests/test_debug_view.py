"""The browser page that shows what the camera code sees, fed with made-up face points."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.spatial.transform import Rotation

cv2 = pytest.importorskip("cv2")

from noise_cancelling.play.mac_audio import SAMPLE_RATE, MacAudio  # noqa: E402
from noise_cancelling.play.players import ToneSet  # noqa: E402
from noise_cancelling.see import face  # noqa: E402
from noise_cancelling.see.debug_view import DebugView, draw, hidden_ears, sound_levels  # noqa: E402
from noise_cancelling.see.pose import FACING_THE_CAMERA, Viewer  # noqa: E402
from noise_cancelling.see.ruler_check import ask_while_showing  # noqa: E402

BLANK = np.zeros((720, 1280, 3), dtype=np.uint8)


def _face_points(viewer: Viewer) -> np.ndarray:
    return viewer.camera.pixels(face.POINTS @ FACING_THE_CAMERA.T + (0.0, 0.0, 0.6))


def test_the_face_ears_and_numbers_are_drawn_on_the_picture():
    viewer = Viewer()

    seen = draw(BLANK, _face_points(viewer), viewer, moved=np.array((0.05, 0.0, 0.0)))
    nothing = draw(BLANK, None, viewer)

    assert seen.shape == BLANK.shape and (seen > 0).sum() > (nothing > 0).sum() > 0
    assert not BLANK.any()  # the frame itself is left as it was


def test_the_page_serves_the_latest_picture_to_this_computer_only():
    view = DebugView(open_page=False)
    try:
        view.update(BLANK, None, Viewer())
        assert b"<img" in urllib.request.urlopen(view.url, timeout=5).read()
        with urllib.request.urlopen(view.url + "stream", timeout=5) as stream:
            assert stream.readline() == b"--picture\r\n"
        foreign = urllib.request.Request(view.url, headers={"Host": "example.com"})
        with pytest.raises(urllib.error.HTTPError, match="403"):
            urllib.request.urlopen(foreign, timeout=5)
    finally:
        view.close()


def test_the_view_stays_live_while_waiting_for_enter():
    looked = []

    ask_while_showing("press", lambda: looked.append(1), ask=lambda words: time.sleep(0.05))

    assert looked


def test_the_page_gives_the_sound_levels():
    mac = MacAudio(ToneSet(SAMPLE_RATE, 1))
    mac.player.set(0, 200.0, 0.1)
    microphone = np.full((4800, 1), 0.01, dtype=np.float32)
    mac(microphone, np.zeros((4800, 2), dtype=np.float32), 4800, None, None)
    phone = SimpleNamespace(mic_meter=lambda: {"ok": True, "rms_dbfs": -33.0})
    view = DebugView(open_page=False, sound=lambda: sound_levels(mac, phone))
    try:
        levels = json.load(urllib.request.urlopen(view.url + "levels", timeout=5))
    finally:
        view.close()

    assert levels["MacBook microphone"] == pytest.approx(-40.0, abs=0.1)
    assert levels["left speaker"] > -30.0 and levels["phone microphone"] == -33.0


def test_a_phone_that_does_not_answer_has_no_reading():
    def silent() -> dict:
        raise OSError("no server")

    assert sound_levels(phone=SimpleNamespace(mic_meter=silent)) == {"phone microphone": None}


@pytest.mark.parametrize("yaw_deg, hidden", [(0, [False, False]), (40, [False, True]), (-40, [True, False])])
def test_the_ear_turned_away_is_marked_as_unseen(yaw_deg, hidden):
    viewer = Viewer()
    turn = Rotation.from_euler("y", yaw_deg, degrees=True).as_matrix() @ FACING_THE_CAMERA
    pixels = viewer.camera.pixels(face.POINTS @ turn.T + (0.0, 0.0, 0.6))

    assert hidden_ears(pixels, viewer) == hidden
