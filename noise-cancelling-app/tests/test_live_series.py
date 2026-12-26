import io
import sys
import threading
import wave
from http.server import ThreadingHTTPServer
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import live_series  # noqa: E402
import noise_player  # noqa: E402


class FakeAfplay:
    def __init__(self, command):
        self.command, self.stopped = command, False

    def terminate(self):
        self.stopped = True

    def wait(self):
        pass

    def poll(self):
        return 0 if self.stopped else None


def test_remote_volume_is_capped_and_odd_commands_refused(tmp_path):
    remote = noise_player.Remote(60, tmp_path, start=FakeAfplay)
    assert remote.ask({"play": 100, "volume": 90})["volume"] == 60
    first = remote.playing
    assert first.command[:3] == ["afplay", "-v", "0.6"]
    for odd in (5000, "../README.md", "no.wav"):
        with pytest.raises(ValueError):
            remote.ask({"play": odd})
    remote.ask({"play": None})
    assert first.stopped and not remote.status()["sounding"]


def test_recording_is_repeated_to_the_playing_time():
    name = next(noise_player.SOUNDS.glob("*.wav")).name
    with wave.open(io.BytesIO(noise_player.long_wav(name))) as made:
        assert 570 <= made.getnframes() / made.getframerate() <= noise_player.PLAY_SEC


def test_player_on_the_other_computer_is_asked_over_the_network(tmp_path):
    remote = noise_player.Remote(60, tmp_path, start=FakeAfplay)
    handler = type("H", (noise_player.Handler,), {"remote": remote})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        assert live_series.Player(f"http://127.0.0.1:{server.server_port}").play("fridge-hum-195Hz.wav", 30) == 30
        assert remote.status()["sounding"]
    finally:
        server.shutdown()
        server.server_close()


def test_reduction_is_off_minus_on_after_settling():
    history = [{"t": t, "on": t < 20, "tones": [{"tone_dbfs": -90 if 8 <= t < 20 else -70}]} for t in range(30)]
    assert live_series.reductions(history) == [20.0]


def test_switches_press_enter_three_times_then_q():
    now = [0.0]
    key = live_series.switches(lambda: now[0])
    pressed = []
    for t in range(60):
        now[0] = t
        line = key()
        if line is not None:
            pressed.append((t, line))
    assert pressed == [(25, ""), (33, ""), (48, ""), (56, "q")]


def test_whole_sound_is_recorded_on_and_off_and_compared():
    class FakePhone:
        def record(self, label, seconds):
            tone = np.sin(2 * np.pi * 200 * np.arange(4800) / 48_000)
            return tone * (0.1 if label == "on" else 1.0), 48_000

    now, recordings = [0.0], live_series.Recordings(FakePhone())
    key = live_series.switches(lambda: now[0], recordings.start)
    for t in range(60):
        now[0] = t
        key()
    assert recordings.quieter_dba() == 20.0
