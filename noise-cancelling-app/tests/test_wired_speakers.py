"""Wired speakers become the Mac's output, where the volume limit is, and are tested quietly."""

from argparse import Namespace

import pytest

from noise_cancelling.first_run import run


def test_wired_speakers_are_routed_to_and_start_quietly(monkeypatch, capsys) -> None:
    routed = []
    monkeypatch.setattr(run, "route_macos_output", lambda name: routed.append(name) or {"ok": True})
    settings = Namespace(speakers="External Headphones", probe_amplitude=0.06)

    run._use_wired_speakers(settings)

    assert routed == ["External Headphones"] and settings.probe_amplitude == run.WIRED_PROBE
    assert "volume knob" in capsys.readouterr().out


def test_no_run_when_the_mac_cannot_be_switched_to_them(monkeypatch) -> None:
    monkeypatch.setattr(run, "route_macos_output", lambda name: {"ok": False})

    with pytest.raises(SystemExit, match="set the Mac's sound output"):
        run._use_wired_speakers(Namespace(speakers="External Headphones", probe_amplitude=0.06))
