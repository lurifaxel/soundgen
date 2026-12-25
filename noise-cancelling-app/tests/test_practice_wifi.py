from noise_cancelling.practice.phone_app import CLOCK_START, PHONE_RATE
from noise_cancelling.practice.wifi import Link, WirelessPhone
from noise_cancelling.practice.world import Noise, World


def phone_over(link, tmp_path):
    import numpy as np

    world = World([Noise(100.0, 1e-3, np.random.default_rng(1))])
    phone = WirelessPhone(world, tmp_path, link)
    phone.command({"kind": "enable_mic_meter", "target_tone_frequencies_hz": [100.0]})
    return world, phone


def test_a_delayed_reading_arrives_late_with_its_own_sample_count(tmp_path):
    world, phone = phone_over(Link(delay_sec=0.5), tmp_path)
    world.advance(1.0)
    assert phone.bank is None  # the command took 0.65 s to take up, the reading is still on its way
    world.advance(1.0)
    heard_to = phone.bank["window_start_sample"] / phone.bank["window_sample_rate_hz"] + phone.bank["window_sec"] - CLOCK_START / PHONE_RATE
    assert 0.4 < world.now - heard_to < 0.7


def test_lost_readings_never_arrive(tmp_path):
    world, phone = phone_over(Link(lost=1.0), tmp_path)
    world.advance(2.0)
    assert phone.bank is None
