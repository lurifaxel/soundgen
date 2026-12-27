"""`predict_ears.py` rehearsed: the session with a made-up Mac and phone, and the canceller's guard."""

import numpy as np
from scipy import signal

from noise_cancelling import predict_ears
from noise_cancelling import simulate_live_ears as desk
from noise_cancelling import simulate_predict_ears as sim
from noise_cancelling.play.predict_stream import BLOCK, SOUND_RATE, PredictStream
from noise_cancelling.solve import predict

RATE = predict.RATE


class MadeUpMac:
    """Drives a `PredictStream` in made-up time, over the paths of `simulate_predict_ears` at the sound's rate."""

    def __init__(self, stream: PredictStream, seconds: float = 200.0) -> None:
        t = np.arange(int(seconds * RATE)) / RATE
        x = 0.004 * np.cos(2 * np.pi * 120.03 * t) + 0.002 * np.cos(2 * np.pi * 291.7 * t)
        x += 0.0005 * np.random.default_rng(0).standard_normal(t.size)
        noise, speakers = sim.world()
        self.stream = stream
        self.alone = {p: signal.resample_poly(signal.fftconvolve(x, noise[p])[: t.size], 12, 1) for p in sim.PLACES}
        # The paths already hold the whole round trip, so the two resampling filters of the stream come on top.
        self.paths = {key: signal.resample_poly(h, 12, 1) / 12 for key, h in speakers.items()}
        self.anti = {p: np.zeros(self.alone["mac"].size + 20_000) for p in sim.PLACES}
        self.done = 0
        self.off_until = 0

    def wait(self, seconds: float) -> None:
        for _ in range(max(1, int(seconds * SOUND_RATE / BLOCK))):
            here = slice(self.done, self.done + BLOCK)
            out = self.stream.process(self.alone["mac"][here] + self.anti["mac"][here])
            for place in sim.PLACES:
                for s in (0, 1):
                    piece = signal.fftconvolve(out[:, s], self.paths[place, s])
                    self.anti[place][self.done : self.done + piece.size] += piece
            self.done += BLOCK

    def heard(self, place: str, since: int) -> np.ndarray:
        return (self.alone[place][since : self.done] + self.anti[place][since : self.done])


def test_the_session_calibrates_and_quiets_both_ears(tmp_path, monkeypatch):
    stream = PredictStream(predict.Canceller(np.zeros((2, predict.PATH))))
    mac = MadeUpMac(stream)
    at = {"ear": "left"}  # where the phone is held

    def while_recording(phone_, seconds, wait, act):
        since = mac.done
        wait(0.5)
        act()
        wait(1.5)
        return signal.resample_poly(mac.heard(at["ear"], since), 1, 12)

    monkeypatch.setattr(predict_ears, "_while_recording", while_recording)

    def ask(words: str) -> None:
        if "RIGHT" in words:
            at["ear"] = "right"

    said: list[str] = []
    report = predict_ears.session(stream, None, tmp_path, ask, lambda: None, 12.0, predict.CAUTION,
                                  wait=mac.wait, say=said.append)
    assert not report["stops"], said
    assert min(report["promised_db"]) > 6.0
    last = mac.done - 3 * SOUND_RATE - SOUND_RATE // 2  # before it was switched off at the end
    for ear in desk.EARS:
        off = mac.alone[ear][last : last + 3 * SOUND_RATE]
        on = off + mac.anti[ear][last : last + 3 * SOUND_RATE]
        assert 10 * np.log10(np.mean(off**2) / np.mean(on**2)) > 6.0, said


def test_a_louder_microphone_than_expected_mutes():
    canceller = predict.Canceller(np.zeros((2, predict.PATH)))  # it believes it cannot hear itself
    filters = np.zeros((2, predict.TAPS))
    filters[:, 0] = 2.0
    canceller.use(filters, 0.004)
    canceller.switch(True)
    heard = 0.002 * np.random.default_rng(2).standard_normal(20 * RATE)
    loudest = 0.0
    for t in range(0, 10 * RATE, 20):
        out, _ = canceller.step(heard[t : t + 20].copy())
        heard[t + 300 : t + 320] += 3.0 * out.sum(axis=1)  # and yet it can, so a feedback grows
        loudest = max(loudest, float(np.abs(out).max()))
    assert canceller.tripped
    assert loudest <= predict.PEAK
    out, _ = canceller.step(np.zeros(20))
    assert not out.any()


def test_on_off_db_reads_a_recording_that_switched():
    sound = np.random.default_rng(1).standard_normal(int(26 * RATE))
    for turn in range(0, 6, 2):
        start = int((predict_ears.PHONE_LEAD_SEC + turn * predict_ears.CHECK_SEC) * RATE)
        sound[start : start + int(predict_ears.CHECK_SEC * RATE)] *= 0.5
    assert abs(predict_ears.on_off_db(sound) - 6.0) < 0.5
