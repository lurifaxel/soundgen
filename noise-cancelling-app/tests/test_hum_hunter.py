import base64
import json
import ssl
import urllib.error
import urllib.request

import numpy as np
import pytest

from noise_cancelling.hunt.hums import judge, look
from noise_cancelling.hunt.preview import preview
from noise_cancelling.hunt.serve import serve
from noise_cancelling.hunt.spots import Hunt

RATE = 48000


def sound(hum: float, hz: float = 120.0, hiss: float = 0.001, seconds: float = 8.0) -> np.ndarray:
    t = np.arange(int(seconds * RATE)) / RATE
    noise = hiss * np.random.default_rng(1).standard_normal(t.size)
    return (hum * np.sin(2 * np.pi * hz * t) + noise).astype(np.float32)


def wandering(hum: float, hiss: float = 0.008) -> np.ndarray:
    """A hum whose pitch jumps every two seconds."""
    return np.concatenate([sound(hum, hz, hiss, 2.0) for hz in (200.0, 207.0, 214.0, 221.0)])


@pytest.mark.parametrize("samples, level", [
    (sound(0.02), "clearly"),
    (sound(0.02, hiss=0.004), "partly"),
    (sound(0.002, hiss=0.008), "try"),
    (wandering(0.005), "maybe"),
    (sound(0.02, hz=700.0), "maybe"),
    (sound(0.02, hz=2000.0), "no"),
    (sound(0.02, hz=65.0), "no"),
    (sound(0.0, hiss=0.008), "no"),
])
def test_verdict_says_what_a_listener_might_notice(samples, level):
    assert judge(samples, RATE)["level"] == level


def test_talk_over_a_hum_gets_no_verdict():
    talk = sound(0.0, hiss=0.01) * (np.sin(2 * np.pi * 1.5 * np.arange(8 * RATE) / RATE) > 0.3)  # in bursts
    assert judge(sound(0.02) + talk.astype(np.float32), RATE)["level"] == "talk"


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
    (spot,) = shown["spots"]
    assert (spot["name"], spot["level"]) == ("Fridge / kitchen", "clearly")
    (wav,) = tmp_path.glob("*/fridge-kitchen.wav")
    assert wav.stat().st_size > 10 * RATE * 4


def clips(made: dict) -> list[np.ndarray]:
    return [np.frombuffer(base64.b64decode(made[name]), dtype="<i2") / 32767 for name in ("before", "after")]


def level(samples: np.ndarray, hz: float) -> float:
    return 20 * np.log10(abs(np.mean(samples * np.exp(-2j * np.pi * hz * np.arange(samples.size) / RATE))))


def test_the_preview_of_a_hum_has_it_fainter():
    made = preview(sound(0.002, hiss=0.0002, seconds=10.0), RATE)
    before, after = clips(made)
    assert level(before, 120.0) - level(after, 120.0) > 10.0 and "120 Hz hum" in made["words"]
    assert np.sqrt(np.mean(before**2)) == pytest.approx(0.1, rel=0.05)  # turned up, and not past the limit
    assert max(np.abs(before).max(), np.abs(after).max()) <= 0.7


def test_the_preview_leaves_a_hum_too_deep_for_the_speakers():
    before, after = clips(preview(sound(0.02, hz=70.0, seconds=10.0), RATE))
    assert np.array_equal(before, after)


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
