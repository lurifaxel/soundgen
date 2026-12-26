"""The test-day command as it runs on the Mac, with a fake desk for the hardware.

Everything above the sound devices and the phone app is the real code: the audio stream, the phone
server, the recordings and the replay. It runs in real time, so it takes a minute or two.
The camera has its own test in `test_head_watch.py`.
"""

from __future__ import annotations

import json
import threading

from fake_desk import Desk, FakePhone, SoundDevices

from noise_cancelling.first_run.replay import replay
from noise_cancelling.first_run.run import main
from noise_cancelling.first_run.session_log import read_events
from noise_cancelling.phone.server.app import PhoneNoiseLabServer
from noise_cancelling.phone.server.handler import PhoneNoiseLabHandler
from noise_cancelling.phone.server.state import PhoneNoiseLabState
from noise_cancelling.play import devices, mac_audio


def test_the_guided_run_works_from_the_sound_devices_to_the_replay(tmp_path, monkeypatch):
    desk = Desk()
    monkeypatch.setattr(devices, "sd", SoundDevices(desk))
    monkeypatch.setattr(mac_audio, "sd", SoundDevices(desk))
    (tmp_path / "server").mkdir()
    state = PhoneNoiseLabState(tmp_path / "server", "http://127.0.0.1:0", 48_000)
    server = PhoneNoiseLabServer(("127.0.0.1", 0), PhoneNoiseLabHandler, state)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = "http://{}:{}".format(*server.server_address)
    phone = FakePhone(desk, url)
    try:
        folder = main(["--no-camera", "--sessions", str(tmp_path / "sessions"), "--server-url", url,
                       "--server-root", str(tmp_path), "--listen-sec", "2", "--hold-sec", "3", "--max-tones", "2"],
                      ask=desk.ask)
    finally:
        phone.close()
        server.shutdown()
        server.server_close()

    report = json.loads((folder / "report.json").read_text())
    events = list(read_events(folder))
    kinds = [e["kind"] for e in events]
    assert "stopped" not in report, [e.get("problem") for e in events if e["kind"] == "problem"]
    assert sorted(round(f) for f in report["frequencies_hz"]) == [150, 300]
    print([(ear["side"], round(ear["reduction_db"], 1)) for ear in report["ears"]])
    assert min(ear["reduction_db"] for ear in report["ears"]) > 10.0, report["ears"]
    assert "phone_audio" not in kinds  # raw phone sound takes about 3 s a reading, so only with --phone-audio
    again = replay(folder)
    assert again["different_plays"] == 0 and again["calls_left"] == 0
    assert again["audio_windows"] > 10 and again["audio_worst_difference"] < 1e-3
