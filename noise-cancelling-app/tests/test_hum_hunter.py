import json
import ssl
import urllib.error
import urllib.request

import numpy as np
import pytest

from noise_cancelling.hunt.hums import judge, look
from noise_cancelling.hunt.serve import serve
from noise_cancelling.hunt.spots import Hunt

RATE = 48000


def sound(hum: float, hz: float = 120.0, hiss: float = 0.001, seconds: float = 8.0) -> np.ndarray:
    t = np.arange(int(seconds * RATE)) / RATE
    noise = hiss * np.random.default_rng(1).standard_normal(t.size)
    return (hum * np.sin(2 * np.pi * hz * t) + noise).astype(np.float32)


@pytest.mark.parametrize("samples, level", [
    (sound(0.02), "clearly"),
    (sound(0.02, hiss=0.004), "partly"),
    (sound(0.0005, hiss=0.008), "no"),
    (sound(0.02, hz=800.0), "no"),
    (sound(0.0), "no"),
])
def test_verdict_is_about_the_whole_sound(samples, level):
    assert judge(samples, RATE)["level"] == level


@pytest.mark.parametrize("samples, drone", [(sound(0.002, hiss=0.008), True), (sound(0.0, hiss=0.008), False)])
def test_a_tone_heard_by_itself_gets_a_second_line(samples, drone):
    seen = judge(samples, RATE)
    assert seen["level"] == "no" and bool(seen["drone"]) is drone


def test_louder_hum_shows_higher():
    near, far = (look(sound(level), RATE)["tones"][0] for level in (0.04, 0.01))
    assert abs(near["hz"] - 120.0) < 0.2 and near["db"] - far["db"] == pytest.approx(12.0, abs=0.5)


def test_a_saved_spot_records_the_next_ten_seconds(tmp_path):
    hunt = Hunt(tmp_path)
    assert not list(tmp_path.iterdir())
    hunt.save("Fridge / kitchen")
    blocks = np.split(sound(0.02, seconds=12.0), 24)
    for index, block in enumerate(blocks):
        shown = hunt.hear("a", RATE, index * block.size, block)
    assert shown["said"].startswith("Saved") and shown["recording"] is None
    assert shown["spots"] == [{"name": "Fridge / kitchen", "level": "clearly", "quieter_db": shown["spots"][0]["quieter_db"],
                               "drone": False}]
    (wav,) = tmp_path.glob("*/fridge-kitchen.wav")
    assert wav.stat().st_size > 10 * RATE * 4


def test_the_page_needs_the_key(tmp_path):
    server, address = serve(tmp_path, "127.0.0.1", port=0)
    base, key = address.split("/?k=")
    context = ssl._create_unverified_context()
    try:
        with pytest.raises(urllib.error.HTTPError):
            urllib.request.urlopen(base + "/", context=context)
        assert b"Hum hunter" in urllib.request.urlopen(address, context=context).read()
        request = urllib.request.Request(f"{base}/audio?clock=a&rate={RATE}&start=0", data=sound(0.02, seconds=1.0).tobytes(),
                                         headers={"Cookie": f"phone_key={key}"})
        assert json.load(urllib.request.urlopen(request, context=context))["tones"][0]["hz"] == pytest.approx(120.0, abs=0.5)
    finally:
        server.shutdown()
        server.server_close()
