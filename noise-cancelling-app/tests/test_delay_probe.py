import numpy as np

from scripts import delay_probe


def test_finds_the_delay_of_each_sweep_and_says_when_there_is_none():
    out, starts = delay_probe.signal_to_play()
    late = np.concatenate([np.zeros(960), out])[: out.size]  # 20 ms
    rng = np.random.default_rng(0)
    heard = 0.1 * late + rng.normal(scale=1e-4, size=out.size)
    assert np.allclose(delay_probe.delays_ms(heard, starts), 20.0, atol=0.1)
    assert np.all(np.isnan(delay_probe.delays_ms(rng.normal(scale=1e-4, size=out.size), starts)))
