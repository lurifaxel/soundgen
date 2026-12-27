import sys
import types

import numpy as np

from scripts import delay_probe


def test_finds_the_delay_of_each_sweep_and_says_when_there_is_none():
    out, starts = delay_probe.signal_to_play()
    late = np.concatenate([np.zeros(960), out])[: out.size]  # 20 ms
    rng = np.random.default_rng(0)
    heard = 0.1 * late + rng.normal(scale=1e-4, size=out.size)
    assert np.allclose(delay_probe.delays_ms(heard, starts), 20.0, atol=0.1)
    assert np.all(np.isnan(delay_probe.delays_ms(rng.normal(scale=1e-4, size=out.size), starts)))


def test_saves_the_table_and_closes_each_stream(tmp_path, monkeypatch, capsys):
    closed = []

    class Stream:
        def __init__(self, callback, finished_callback, blocksize, **_):
            self.callback, self.done, self.block = callback, finished_callback, blocksize

        def __enter__(self):
            late = np.zeros(960)  # 20 ms
            while True:
                played = np.zeros((self.block, 1), dtype="float32")
                heard = late[: self.block].reshape(-1, 1)
                try:
                    self.callback(heard, played, self.block, None, None)
                except StopIteration:
                    break
                late = np.concatenate([late[self.block :], played[:, 0]])
            self.done()

        def __exit__(self, *_):
            closed.append(self.block)

    sounds = types.SimpleNamespace(Stream=Stream, CallbackStop=StopIteration, query_devices=lambda _: {"name": "mic"})
    devices = types.SimpleNamespace(resolve_input_device=lambda _: 0, resolve_output_device=lambda *_, **__: (1, "out"))
    monkeypatch.setitem(sys.modules, "sounddevice", sounds)
    monkeypatch.setitem(sys.modules, "noise_cancelling.play.devices", devices)
    monkeypatch.setattr(delay_probe, "APP_ROOT", tmp_path)
    delay_probe.main([])
    assert closed == list(delay_probe.BLOCKS)
    [saved] = (tmp_path / "runs" / "delay_probe").iterdir()
    assert "20.0     20.0     20.0" in saved.read_text()
