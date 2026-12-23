"""Tone finding, the multi-tone player, the phone's tone bank and the multi-tone loop."""

import cmath
import json
import math
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from noise_cancelling.check.levels import analyse, locked_after
from noise_cancelling.listen.readings import demodulate
from noise_cancelling.listen.tones import find_tones
from noise_cancelling.play.players import LoopSource, ToneSet
from noise_cancelling.play.test_noise import change_source
from noise_cancelling.solve.controller import AntiToneCommand, PhasorController
from noise_cancelling.track.anti_tones import is_gone
from noise_cancelling.track.follow import control_tones
from noise_cancelling.track.watch import new_tones

MODULE = Path(__file__).resolve().parents[1] / "mobile" / "phone-noise-source" / "src" / "mic" / "tone_clock.js"
NODE = shutil.which("node")


def _noise(rate, seconds, tones, noise=0.0005):
    n = np.arange(int(rate * seconds))
    rng = np.random.default_rng(1)
    signal = rng.normal(0, noise, n.size)
    for f, a in tones:
        signal += a * np.cos(2 * math.pi * f * n / rate + f)
    return signal


def test_find_tones_gets_frequencies_within_the_controller_tolerance() -> None:
    wanted = [(119.93, 0.02), (180.37, 0.01), (311.11, 0.005)]
    found = find_tones(_noise(48000, 8, wanted), 48000)
    assert [round(t["frequency_hz"], 1) for t in found] == [119.9, 180.4, 311.1]
    assert all(abs(t["frequency_hz"] - f) < 0.03 for t, (f, _) in zip(found, wanted, strict=False))


def test_find_tones_ignores_plain_noise() -> None:
    assert find_tones(_noise(48000, 8, []), 48000) == []


def test_tone_set_keeps_phase_across_blocks() -> None:
    whole, split = ToneSet(48000, 2), ToneSet(48000, 2)
    for player in (whole, split):
        player.set(0, 180.0, 0.1)
        player.set(1, 251.3, 0.05, 1.0)
    assert np.allclose(whole.render(2000), np.concatenate([split.render(517), split.render(1483)]))


def test_tone_set_can_drive_the_speakers_apart() -> None:
    player = ToneSet(48000, 2)
    player.set(0, 200.0, 0.2)
    player.set(1, 310.0, 0.1)
    player.set_balance(0, 1.0, -0.5j)
    time = np.arange(1000) / 48000
    other = 0.1 * np.sin(2 * math.pi * 310.0 * time)  # not rebalanced: the same on both
    left = 0.2 * np.sin(2 * math.pi * 200.0 * time)
    right = 0.1 * np.sin(2 * math.pi * 200.0 * time - math.pi / 2)  # half as loud, a quarter turn late
    assert np.allclose(player.render(1000), np.column_stack([left + other, right + other]))


def test_analyse_reports_tone_and_band_levels() -> None:
    result = analyse(_noise(48000, 3, [(200.0, 0.1)], noise=0.0), 48000, [200.0])
    assert result["tone_dbfs"][0] == pytest.approx(-20.0, abs=0.1)
    assert result["band_dbfs"] == pytest.approx(-23.0, abs=0.2)  # RMS of the sine


@pytest.mark.skipif(NODE is None, reason="Node is not installed")
def test_phone_tone_bank_matches_python() -> None:
    samples = _noise(8000, 1, [(180.0, 0.02), (251.3, 0.001)])
    script = f"import {{ toneBank }} from {json.dumps(MODULE.as_uri())};\n"
    script += f"console.log(JSON.stringify(toneBank({samples.tolist()}, 8000, [180, 251.3], 4321)));"
    done = subprocess.run([NODE, "--input-type=module"], input=script, capture_output=True, text=True, check=True, timeout=30)
    for tone in json.loads(done.stdout):
        expected = demodulate(samples, 8000, tone["target_frequency_hz"], 4321)
        got = cmath.rect(10 ** (tone["magnitude_dbfs"] / 20), math.radians(tone["reference_phase_deg"]))
        assert abs(got - expected) < 0.01 * abs(expected)


def test_new_tones_skips_covered_frequencies_and_respects_the_limit() -> None:
    found = [{"frequency_hz": f} for f in (181.0, 240.0, 330.0, 420.0)]
    assert new_tones(found, [180.0, 250.0], limit=8) == [240.0, 330.0, 420.0]
    assert new_tones(found, [180.0, 250.0], limit=3) == [240.0]


def test_loop_cancels_two_tones_with_slightly_wrong_frequencies() -> None:
    sources = [cmath.rect(0.02, 1.0), cmath.rect(0.01, -2.0)]
    paths = [cmath.rect(0.5, 2.4), cmath.rect(0.3, 0.4)]
    errors = [0.05, -0.03]  # source frequency minus the estimate the anti-tone starts from
    state = {"now": 10.0, "commands": [AntiToneCommand(), AntiToneCommand()], "since": 10.0, "rotation": [0.0, 0.0]}

    def anti_rotation(i, t):
        return state["rotation"][i] + 2 * math.pi * state["commands"][i].frequency_offset_hz * (t - state["since"])

    def read_telemetry():
        t = state["now"] - 0.5
        tones = []
        for i in range(2):
            command = state["commands"][i]
            phasor = sources[i] * cmath.exp(2j * math.pi * errors[i] * t) + paths[i] * cmath.rect(
                command.amplitude, command.phase_rad + anti_rotation(i, t))
            tones.append({"reference_phase_deg": math.degrees(cmath.phase(phasor)),
                          "magnitude_dbfs": 20 * math.log10(max(abs(phasor), 1e-9))})
        return {"tones": tones, "window_start_sample": round((t - 0.5) * 8000),
                "window_sample_rate_hz": 8000, "window_sec": 1.0, "sample_clock_id": "a"}

    def apply_command(i, command):
        state["rotation"][i] = anti_rotation(i, state["now"])
        state["commands"][i] = command
        if i == 1:
            state["since"] = state["now"]

    history = control_tones(
        [PhasorController(), PhasorController()], read_telemetry, apply_command,
        duration_sec=120, clock=lambda: state["now"], sleep=lambda s: state.__setitem__("now", state["now"] + s),
    )
    for tone in history[-1]["tones"]:
        assert tone["reduction_db"] > 30


def test_change_source_scales_and_shifts_the_test_noise() -> None:
    player = ToneSet(48000, 1)
    player.set(0, 100.0, 0.1)
    change_source(player, 2.0, 0.0025)  # a quarter period at 100 Hz
    assert player.tones[0] == pytest.approx((100.0, 0.2, math.pi / 2))
    loop = LoopSource(np.zeros(100), 1000)
    change_source(loop, 0.5, 0.01)
    assert (loop.gain, loop.position) == (0.5, 10)


def test_locked_after_needs_every_tone() -> None:
    history = [{"t": 1.0, "reason": "stale"},
               {"t": 2.0, "tones": [{"reduction_db": 20.0}, {"reduction_db": None}]},
               {"t": 3.0, "tones": [{"reduction_db": 20.0}, {"reduction_db": 16.0}]}]
    assert locked_after(history, 2) == 3.0
    assert locked_after(history[:2], 2) is None


def test_a_vanished_tone_is_recognised_as_gone() -> None:
    controller = PhasorController()
    controller.state, controller.solved_amplitude, controller.knob = "track", 0.1, 0.09 + 0j
    assert not is_gone(controller)
    controller.knob = 0.01 + 0j
    assert is_gone(controller)
