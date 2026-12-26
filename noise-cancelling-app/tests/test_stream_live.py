import json
import sys
import threading
import urllib.request
from functools import partial
from types import SimpleNamespace

import numpy as np

from noise_cancelling import simulate_stream as made_up
from noise_cancelling.paths import APP_ROOT
from noise_cancelling.phone.client import Phone
from noise_cancelling.phone.server.app import PhoneNoiseLabServer
from noise_cancelling.phone.server.handler import PhoneNoiseLabHandler
from noise_cancelling.phone.server.state import PhoneNoiseLabState

sys.path.insert(0, str(APP_ROOT / "scripts"))
import live_cancel  # noqa: E402

RATE = 8_000


def hum(seconds: float = 40.0) -> np.ndarray:
    t = np.arange(int(seconds * RATE)) / RATE
    return np.sin(2 * np.pi * 195.3 * t) + 0.4 * np.sin(2 * np.pi * 393.1 * t + 1.0)


def test_a_steady_hum_gets_much_quieter_and_stays_so() -> None:
    got = made_up.run(hum(), RATE, seconds=30.0, settle=10.0)
    assert got["quieter_dba"] > 20.0 and not got["learned_again"], got


def test_it_still_works_when_the_loop_is_long() -> None:
    got = made_up.run(hum(), RATE, seconds=20.0, settle=10.0, loop_sec=0.4)
    assert got["quieter_dba"] > 15.0, got


def test_a_lost_piece_of_sound_is_noticed_and_it_stays_quiet() -> None:
    got = made_up.run(hum(), RATE, seconds=30.0, settle=20.0, jumps=((12.0, 0.003),))
    assert got["quieter_dba"] > 20.0 and not got["learned_again"], got


def test_enter_switches_off_and_on_and_q_leaves_silence() -> None:
    desk = made_up.Desk(hum(), RATE, 2, 30.0, 0.1)
    said: list[str] = []
    session = made_up.StreamLive(desk, desk.player, max_tones=2, tell=said.append, clock=desk.clock)
    desk.pass_time(1.0)
    session.listen()
    began = desk.now
    presses = [(began + 6.0, ""), (began + 10.0, ""), (began + 16.0, "q")]
    session.run(60.0, lambda: presses.pop(0)[1] if desk.now >= presses[0][0] else None)

    def quieter(first: float, last: float) -> float:
        start, end = int((began + first) * RATE), int((began + last) * RATE)
        return made_up._decibels(desk.noise[start:end], desk.heard(start, end))

    assert "cancelling OFF" in said and "cancelling ON" in said
    assert abs(quieter(7.0, 9.5)) < 1.0 and quieter(12.0, 14.0) > 20.0
    assert all(amplitude == 0 for _, amplitude, _ in desk.player.tones)


def test_the_command_runs_it_and_saves_a_report(tmp_path, monkeypatch) -> None:
    desk = made_up.Desk(hum(), RATE, 2, 30.0, 0.1)
    desk.pass_time(1.0)
    stream = SimpleNamespace(start=lambda: None, stop=lambda: None, close=lambda: None)
    monkeypatch.setattr(live_cancel, "ToneSet", lambda rate, count: desk.player)
    monkeypatch.setattr(live_cancel, "Phone", lambda *how: desk)
    monkeypatch.setattr(live_cancel, "StreamLive", partial(made_up.StreamLive, clock=desk.clock))
    monkeypatch.setattr(live_cancel, "open_output", lambda *how: stream)
    monkeypatch.setattr(live_cancel, "resolve_output_device", lambda *how, **more: (0, "speakers"))
    monkeypatch.setattr(live_cancel, "DebugView", lambda **how: SimpleNamespace(close=lambda: None))
    monkeypatch.setattr(live_cancel, "typed", lambda: None)
    monkeypatch.setattr(live_cancel, "route_macos_output", lambda name: {"ok": True})
    monkeypatch.setattr(live_cancel, "lower_output_volume", lambda volume: None)
    monkeypatch.setattr(live_cancel, "ensure_macos_output_volume", lambda volume: None)
    monkeypatch.setattr(live_cancel, "APP_ROOT", tmp_path)

    live_cancel.main(["--seconds", "12", "--max-tones", "2"])

    [report] = (tmp_path / "runs" / "live").glob("*/report.json")
    last = json.loads(report.read_text())["history"][-1]["tones"][0]
    assert last["reduction_db"] > 10.0, last


def test_the_phones_sound_travels_through_the_server(tmp_path) -> None:
    state = PhoneNoiseLabState(tmp_path, "http://127.0.0.1:0", 48_000)
    server = PhoneNoiseLabServer(("127.0.0.1", 0), PhoneNoiseLabHandler, state)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = "http://{}:{}".format(*server.server_address)
    try:
        for start in (0, 160):
            sound = np.arange(start, start + 160, dtype="<f4")
            request = urllib.request.Request(f"{url}/api/stream?clock=a&rate=8000&start={start}", sound.tobytes())
            urllib.request.urlopen(request, timeout=2).close()
        clock, rate, first, got = Phone(url, tmp_path).stream("a", 100)
    finally:
        server.shutdown()
        server.server_close()
    assert (clock, rate, first) == ("a", 8000.0, 100) and list(got) == list(range(100, 320))
