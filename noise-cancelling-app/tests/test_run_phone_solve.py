import cmath
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import scripts.run_phone_solve as phone_solve
from scripts.run_phone_solve import control_loop
from src.phasor_control import AntiToneCommand, PhasorController


def _fake_rig():
    """A noiseless rig that speaks the phone's telemetry format."""
    source = cmath.rect(0.02, 1.0)
    path = cmath.rect(0.5, 2.4)
    state = {"command": AntiToneCommand(), "now": 0.0}

    def read_telemetry():
        command = state["command"]
        phasor = source + path * cmath.rect(command.amplitude, command.phase_rad)
        return {
            "reference_phase_deg": math.degrees(cmath.phase(phasor)),
            "magnitude_dbfs": 20 * math.log10(max(abs(phasor), 1e-9)),
            "window_start_sample": round((state["now"] - 1.0) * 8000),
            "window_sample_rate_hz": 8000,
            "window_sec": 1.0,
            "sample_clock_id": "a",
        }

    def apply_command(command):
        state["command"] = command

    def sleep(seconds):
        state["now"] += seconds

    return read_telemetry, apply_command, sleep


def test_control_loop_cancels_through_the_telemetry_format() -> None:
    read_telemetry, apply_command, sleep = _fake_rig()

    history = control_loop(
        PhasorController(), read_telemetry, apply_command, steps=20, settle_sec=1.8, sleep=sleep
    )

    assert history[-1]["state"] == "track"
    assert history[-1]["reduction_db"] > 30.0


def test_control_loop_does_nothing_without_a_shared_clock() -> None:
    applied = []

    history = control_loop(
        PhasorController(), lambda: {"phase_deg": 1.0}, applied.append, steps=3, settle_sec=0.0, sleep=lambda _: None
    )

    assert applied == []
    assert {h["reason"] for h in history} == {"no_shared_clock_telemetry"}


def test_rejects_source_and_anti_on_the_same_output(monkeypatch) -> None:
    monkeypatch.setattr(phone_solve, "resolve_sounddevice_output_device_spec", lambda spec, role: (3, "JBL Flip 5"))

    with pytest.raises(RuntimeError, match="same physical output"):
        phone_solve.resolve_output_devices("JBL Flip 5", "3")
