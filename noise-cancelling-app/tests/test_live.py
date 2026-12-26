"""The live mode against a made-up desk where the phone moves, in made-up time."""

from __future__ import annotations

import cmath
import contextlib
import json
import math
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from fake_desk import Desk as ToneDesk
from fake_desk import FakePhone, SoundDevices, Stream

from noise_cancelling.live import Live
from noise_cancelling.phone.server.app import PhoneNoiseLabServer
from noise_cancelling.phone.server.handler import PhoneNoiseLabHandler
from noise_cancelling.phone.server.state import PhoneNoiseLabState
from noise_cancelling.play import devices

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import live_cancel  # noqa: E402

HZ, RATE = 100.0, 48_000
WINDOW, DELAY = 0.5, 0.26  # the phone's window, and from a command to its sound
NOISE, PATH = 1e-4, 2e-3  # levels like a room tone on the Mac: at the phone, and per unit of command


class Desk:
    """A phone and a speaker. `move` is when the phone moves, how long it takes and by how many degrees."""

    def __init__(self, move=(math.inf, 1.0, 0.0, 0.0), pitch_off_hz: float = 0.0, noisy: float = 0.0) -> None:
        self.pitch_off, self.noisy = pitch_off_hz, noisy  # of the noise; `noisy` as a share of it in each reading
        self.rng = np.random.default_rng(1)
        self.now = 0.0
        self.commands = [(-1.0, 0j)]
        self.move = move
        self.ratios: list[tuple[float, float]] = []  # time, noise over what is left

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        end = self.now + seconds
        while self.now < end:
            self.now += 0.05
            noise, path = self.places(self.now)
            left = noise + path * self.heard(self.now)
            self.ratios.append((self.now, 20 * math.log10(abs(noise) / max(abs(left), 1e-9))))

    def places(self, at: float) -> tuple[complex, complex]:
        start, took, noise_deg, path_deg = self.move
        share = min(max((at - start) / took, 0.0), 1.0)
        return (cmath.rect(NOISE, math.radians(noise_deg * share) + 2 * math.pi * self.pitch_off * at),
                cmath.rect(PATH, 1.0 + math.radians(path_deg * share)))

    def heard(self, at: float) -> complex:
        return [c for t, c in self.commands if t + DELAY <= at or t < 0][-1]

    def set(self, index: int, frequency: float, amplitude: float, phase: float = 0.0) -> None:
        turning = 2 * math.pi * (frequency - HZ) * self.now
        self.commands.append((self.now, cmath.rect(amplitude, phase + turning)))

    def listen_for(self, frequencies) -> None:
        pass

    def record(self, label: str, seconds: float):
        n = np.arange(int(seconds * RATE))
        return 0.01 * np.cos(2 * math.pi * HZ * n / RATE), RATE

    def tone_bank(self) -> dict:
        start = math.floor((self.now - WINDOW) / 0.1) * 0.1
        times = start + np.linspace(0.0, WINDOW, 11)
        value = np.mean([self.places(t)[0] + self.places(t)[1] * self.heard(t) for t in times])
        value += NOISE * self.noisy * complex(*self.rng.normal(size=2))
        return {"window_sec": WINDOW, "window_start_sample": round((start + 10) * RATE), "window_sample_rate_hz": RATE,
                "sample_clock_id": "a",
                "tones": [{"magnitude_dbfs": 20 * math.log10(max(abs(value), 1e-12)),
                           "reference_phase_deg": math.degrees(cmath.phase(value))}]}

    def between(self, start: float, end: float) -> float:
        return float(np.median([db for t, db in self.ratios if start <= t < end]))


def run(desk: Desk, seconds: float, key=lambda: None) -> tuple[Live, list[str]]:
    said: list[str] = []
    session = Live(desk, desk, tell=said.append, clock=desk.clock, sleep=desk.sleep)
    session.listen()
    session.run(seconds, key)
    return session, said


def test_it_is_quiet_within_seconds_and_stays_so() -> None:
    desk = Desk()
    run(desk, 20.0)
    assert desk.between(5.0, 20.0) > 20.0


def test_it_holds_a_tone_of_slightly_another_pitch_in_noisy_readings() -> None:
    desk = Desk(pitch_off_hz=0.01, noisy=0.03)
    _, said = run(desk, 60.0)
    assert desk.between(10.0, 60.0) > 15.0 and not any("again" in line for line in said), said


def test_it_follows_a_phone_moved_slowly() -> None:
    desk = Desk(move=(8.0, 10.0, 60.0, -90.0))
    run(desk, 30.0)
    assert desk.between(8.0, 18.0) > 6.0 and desk.between(22.0, 30.0) > 20.0


def test_after_a_sudden_large_move_it_learns_again() -> None:
    desk = Desk(move=(8.0, 0.2, 0.0, 180.0))
    _, said = run(desk, 25.0)
    assert any("learned again" in line for line in said), said
    assert desk.between(16.0, 25.0) > 20.0


def test_enter_switches_off_and_on_again() -> None:
    desk = Desk()
    presses = {8.0, 12.0}

    def key():
        due = [at for at in presses if desk.now >= at]
        for at in due:
            presses.discard(at)
        return "" if due else None

    _, said = run(desk, 20.0, key)
    assert "cancelling OFF" in said and "cancelling ON" in said
    assert abs(desk.between(9.0, 12.0)) < 1.0 and desk.between(15.0, 20.0) > 20.0
    assert desk.commands[-1][1] == 0j  # silent at the end


def test_the_command_cancels_on_a_fake_desk_through_the_real_phone_server(tmp_path, monkeypatch) -> None:
    desk = ToneDesk()
    monkeypatch.setattr(devices, "sd", SoundDevices(desk))
    # The desk's sound card both records and plays; this command only plays.
    monkeypatch.setattr(live_cancel, "open_output",
                        lambda device, rate, anti: Stream(desk, lambda heard, out, *rest: anti(out, *rest)))
    monkeypatch.setattr(live_cancel, "DebugView", lambda **how: SimpleNamespace(close=lambda: None))
    monkeypatch.setattr(live_cancel, "single_keys", lambda: contextlib.nullcontext(lambda: None))
    monkeypatch.setattr(live_cancel, "route_macos_output", lambda name: {"ok": True})
    monkeypatch.setattr(live_cancel, "APP_ROOT", tmp_path)
    (tmp_path / "server").mkdir()
    state = PhoneNoiseLabState(tmp_path / "server", "http://127.0.0.1:0", 48_000)
    server = PhoneNoiseLabServer(("127.0.0.1", 0), PhoneNoiseLabHandler, state)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = "http://{}:{}".format(*server.server_address)
    phone = FakePhone(desk, url)
    try:
        live_cancel.main(["--seconds", "12", "--server-url", url, "--server-root", str(tmp_path)])
    finally:
        phone.close()
        server.shutdown()
        server.server_close()

    [report] = (tmp_path / "runs" / "live").glob("*/report.json")
    last = json.loads(report.read_text())["history"][-1]["tones"][0]
    assert last["reduction_db"] > 10.0, last
