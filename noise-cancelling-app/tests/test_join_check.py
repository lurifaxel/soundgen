import numpy as np

from noise_cancelling import join_check as join


def _heard(ppm: float, jump_sec: float = 0.0, tones=join.TONES_HZ, later_ppm: float | None = None) -> np.ndarray:
    """The room, then a device whose clock is off by `ppm`; half way its sound slips `jump_sec` or its rate changes."""
    rng = np.random.default_rng(1)
    played = join.stimulus(tones)[:, 0].astype(float)
    device = np.arange(played.size) / join.RATE
    later = ppm if later_ppm is None else later_ppm
    after = np.maximum(device - join.PLAY_SEC / 2, 0.0)
    seen = device * (1.0 + ppm * 1e-6) + after * (later - ppm) * 1e-6 + np.where(after > 0, jump_sec, 0.0)
    wave = sum(join.LEVEL * 0.05 * np.sin(2 * np.pi * hz * seen) for hz in (*tones, join.PILOT_HZ))
    heard = np.concatenate([np.zeros(int(join.QUIET_SEC * join.RATE)), wave])
    return heard + 1e-5 * rng.standard_normal(heard.size)


def test_a_constant_clock_offset_holds_once_its_rate_is_known() -> None:
    for row in join.analyse(_heard(ppm=20.0), join.TONES_HZ, with_pilot=True):
        assert abs(row["ppm"] - 20.0) < 0.5
        assert row["as_is"] > join.ENOUGH_DEG
        assert row["constant_rate"] < join.ENOUGH_DEG
        assert row["pilot"] < join.ENOUGH_DEG
        assert "holds" in join.said(row)


def test_the_pilot_follows_a_changed_rate_that_a_constant_rate_misses() -> None:
    top = join.analyse(_heard(ppm=10.0, later_ppm=13.0), join.TONES_HZ, with_pilot=True)[-1]
    assert top["constant_rate"] > join.ENOUGH_DEG
    assert top["pilot"] < join.ENOUGH_DEG


def test_a_sudden_slip_is_said_not_to_hold() -> None:
    top = join.analyse(_heard(ppm=10.0, jump_sec=0.0002), join.TONES_HZ, with_pilot=True)[-1]
    assert "DOES NOT HOLD" in join.said(top)


def test_without_a_pilot_a_slip_is_said_not_to_hold(tmp_path) -> None:
    heard = _heard(ppm=0.0, jump_sec=0.0002, tones=(450.0,))
    rows = join.main(["--listen", "--tone", "450", "--out", str(tmp_path)], recorder=lambda *_: heard)
    assert "pilot" not in rows[0] and "DOES NOT HOLD" in join.said(rows[0])
    assert list(tmp_path.glob("*.npz"))
