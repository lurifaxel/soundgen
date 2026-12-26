"""What the live views are drawn from, without a screen."""

import json
import time

import numpy as np

from noise_cancelling.first_run.recording import AUDIO_FILE
from noise_cancelling.first_run.session_log import encode
from noise_cancelling.phone.web.serve import serve
from noise_cancelling.see.debug_view import DebugView
from noise_cancelling.window.live import Live


def event(kind: str, **values) -> dict:
    return json.loads(json.dumps({"kind": kind, **encode(values)}))


def test_speaker_levels_come_from_the_sound_played(tmp_path):
    live = Live(server=None)
    (tmp_path / "session.json").write_text(json.dumps({"ear_settings": {"max_anti_amplitude": 0.5}}))
    np.tile(np.array([0.9, 0.25, 0.1], dtype=np.float32), (4800, 1)).tofile(tmp_path / AUDIO_FILE)
    live.follow(tmp_path)
    now = live.sample(True, now=100.0)
    assert (round(now.left, 2), round(now.right, 2), now.hum_db, now.cancelling) == (0.5, 0.2, None, True)


def test_without_sound_they_come_from_what_was_asked_and_the_hum_from_the_events():
    live = Live(server=None)
    live.event(event("play", commands=np.array([[0.05, 0.1j]])))
    live.event(event("phone_tones", phasors=np.array([0.001 + 0j]), time_sec=1.0))
    now = live.sample(False)
    assert (round(now.left, 2), round(now.right, 2), round(now.hum_db)) == (0.2, 0.4, -60)
    live.sample(False, now=now.at + 120.0)
    assert len(live.history) == 1  # only the last minute is kept
    assert live.history[0].hum_db is None  # and an old reading is not shown as current


def test_the_camera_pictures_arrive_from_its_page():
    view = DebugView(open_page=False)
    live = Live(server=None)
    jpeg = b"\xff\xd8picture\xff\xd9"
    view._latest = jpeg
    live.line(f"what the system sees and hears: {view.url}")
    deadline = time.monotonic() + 10.0
    while live.picture is None and time.monotonic() < deadline:
        time.sleep(0.05)
    live.close()
    view.close()
    assert live.picture == jpeg


def test_the_hum_comes_from_the_phones_latest_reading_on_its_server(tmp_path):
    server, page, _ = serve(tmp_path, "127.0.0.1", port=0, page_port=0)
    url = f"http://127.0.0.1:{server.server_address[1]}"
    server.tone_bank = {"tones": [{"magnitude_dbfs": -72.0}], "window_start_sample": 1}
    live = Live(server=url)
    deadline = time.monotonic() + 10.0
    while live.sample(False).hum_db is None and time.monotonic() < deadline:
        time.sleep(0.05)
    live.close()
    for one in (server, page):
        one.shutdown()
        one.server_close()
    assert live.history[-1].hum_db == -72.0
