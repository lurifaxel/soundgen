"""The window's background session, against a phone and speakers that are not there."""

import cmath
import math
import time

import numpy as np

from noise_cancelling.gui import runner as runner_module
from noise_cancelling.gui.rows import tone_rows
from noise_cancelling.gui.settings import Settings


class _Stream:
    def __init__(self):
        self.closed = False

    def start(self):
        pass

    def stop(self):
        pass

    def close(self):
        self.closed = True


class _Phone:
    """A room with one steady 200 Hz tone that the speakers cannot touch."""

    def __init__(self, *_):
        self.frequencies = []

    def listen_for(self, frequencies):
        self.frequencies = list(frequencies)

    def record(self, label, seconds):
        time.sleep(1.5)  # a real recording takes a while, and tracking happens meanwhile
        n = np.arange(int(seconds * 8000))
        return 0.02 * np.cos(2 * math.pi * 200 * n / 8000), 8000

    def tone_bank(self):
        tone = {"reference_phase_deg": math.degrees(cmath.phase(1j)), "magnitude_dbfs": -34.0}
        return {"tones": [tone for _ in self.frequencies], "window_start_sample": int(time.monotonic() * 8000),
                "window_sample_rate_hz": 8000, "window_sec": 0.01, "sample_clock_id": "a"}


def test_runner_reports_tones_and_switches_off_when_stopped(monkeypatch) -> None:
    streams = []
    monkeypatch.setattr(runner_module, "Phone", _Phone)
    monkeypatch.setattr(runner_module, "resolve_output_device", lambda spec, role: (0, spec))
    monkeypatch.setattr(runner_module, "open_output", lambda *_: streams.append(_Stream()) or streams[-1])
    runner = runner_module.Runner(Settings())
    runner.start()

    seen = []
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline and not any(kind == "tones" for kind, _ in seen):
        seen.append(runner.events.get(timeout=20))
    runner.stop()
    runner.wait(20)

    assert not runner.running()
    assert next(value for kind, value in seen if kind == "tones")[0][0] == "200 Hz"
    assert streams and all(stream.closed for stream in streams)


def test_settings_become_session_options() -> None:
    quiet_room = Settings(mode="reuse").session_args()
    assert (quiet_room.mode, quiet_room.source_tones, quiet_room.watch_sec) == ("reuse", "", math.inf)
    practice = Settings(test_tones="180:0.03", test_speaker="Speaker").session_args()
    assert (practice.source_tones, practice.source_output_device) == ("180:0.03", "Speaker")


def test_rows_show_the_level_before_and_after() -> None:
    tone = {"reason": "tracking", "tone_dbfs": -60.0, "reduction_db": 25.0}
    assert tone_rows([180.2], [tone]) == [("180 Hz", "-35 dBFS", "-60 dBFS", "25 dB", "cancelling")]
