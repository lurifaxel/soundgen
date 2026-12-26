"""Cancelling starts no louder than asked, whatever the setup left the Mac at."""

import pytest

from noise_cancelling.ear_session import parse_args
from noise_cancelling.testbed import mac_audio


@pytest.mark.parametrize(("volume", "set_to"), [(100, [40]), (40, []), (20, []), (None, [])])
def test_the_volume_is_only_ever_turned_down(monkeypatch, volume, set_to) -> None:
    asked = []
    monkeypatch.setattr(mac_audio, "get_macos_output_volume", lambda: {"volume": volume})
    monkeypatch.setattr(mac_audio, "ensure_macos_output_volume", lambda to: asked.append(to) or {"ok": True})
    mac_audio.lower_output_volume(parse_args([]).max_volume)
    assert asked == set_to


def test_it_does_not_run_if_the_volume_cannot_be_lowered(monkeypatch) -> None:
    monkeypatch.setattr(mac_audio, "get_macos_output_volume", lambda: {"volume": 100})
    monkeypatch.setattr(mac_audio, "ensure_macos_output_volume", lambda _: {"ok": False})
    with pytest.raises(SystemExit, match="turn it down"):
        mac_audio.lower_output_volume(40)


def test_the_guided_run_turns_a_quiet_mac_up_to_the_limit_and_no_further(monkeypatch) -> None:
    from noise_cancelling.first_run import run as first_run

    volume = [6]
    monkeypatch.setattr(first_run, "lower_output_volume", lambda limit: None)
    monkeypatch.setattr(first_run, "ensure_macos_output_volume", lambda percent: volume.append(percent) or {"ok": True})
    first_run._set_volume(40)
    assert volume[-1] == 40
