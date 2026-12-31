"""The iPhone as the Mac's microphone: the phone it makes, and the check that judges it, on a made-up one."""

import numpy as np
import pytest

from noise_cancelling.listen.readings import bank_measurements
from noise_cancelling.phone import mic_check
from noise_cancelling.phone.mac_mic import MacMicPhone, PhoneGone, open_phone
from noise_cancelling.phone.mic_check_made_up import MadeUp


def test_reads_tones_streams_and_notices_silence():
    now, heard = [0.0], []
    phone = MacMicPhone(heard.append, clock=lambda: now[0], sleep=lambda s: now.__setitem__(0, now[0] + s))
    with pytest.raises(PhoneGone):
        phone.prepare()
    tone = 0.1 * np.cos(2 * np.pi * 120 * np.arange(48_000) / 48_000)
    heard[0](tone, False)
    phone.listen_for([120.0])
    (reading,), start, end = bank_measurements(phone.tone_bank(), 1)
    assert abs(reading.phasor) == pytest.approx(0.1, rel=0.01) and end - start == pytest.approx(0.4)
    clock, rate, first, samples = phone.stream("", 0)
    heard[0](tone[:480], False)
    assert phone.stream(clock, first + len(samples))[2:][0] == first + len(samples)
    heard[0](tone[:480], True)  # lost sound starts a new clock
    assert phone.stream("", 0)[0] != clock
    now[0] += 2.0
    assert phone.tone_bank() is None and not phone.mic_meter()["is_streaming"]


def test_without_a_name_the_phone_is_the_one_behind_the_server(tmp_path):
    assert type(open_phone("", "http://127.0.0.1:1", tmp_path)).__name__ == "Phone"


def test_a_good_microphone_passes_every_question():
    report = mic_check.run(MadeUp(say=lambda words: None).bench)
    assert report["passed"], report
    assert report["clock"]["drift_ppm"] == pytest.approx(-40, abs=3)
    assert report["delay"]["iphone_sec"] == pytest.approx(0.17, abs=0.05)


@pytest.mark.parametrize(("fault", "question"), [("fade", "level"), ("drop", "at_ear"), ("slow", "delay")])
def test_a_fault_fails_its_question(fault, question):
    report = mic_check.run(MadeUp(fault, say=lambda words: None).bench)
    assert not report["passed"] and not report[question]["passed"], report
