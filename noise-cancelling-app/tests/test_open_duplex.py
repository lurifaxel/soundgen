"""`play/mac_audio.open_duplex`: the Mac's streams are opened so that Python can keep up."""

import sys

from noise_cancelling.play import mac_audio
from noise_cancelling.play.players import ToneSet
from noise_cancelling.play.predict_stream import PredictStream


def test_no_low_latency_is_asked_for_and_python_hands_over_quickly(monkeypatch):
    opened = []
    monkeypatch.setattr(mac_audio.sd, "Stream", lambda **how: opened.append(how))
    before = sys.getswitchinterval()
    try:
        sys.setswitchinterval(0.005)
        mac_audio.MacAudio(ToneSet(mac_audio.SAMPLE_RATE, 1)).open(0, 1)
        PredictStream(None).open(0, 1)
        assert sys.getswitchinterval() < 0.001
    finally:
        sys.setswitchinterval(before)
    assert len(opened) == 2 and not any("latency" in how for how in opened)
