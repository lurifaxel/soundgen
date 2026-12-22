"""Shared pytest configuration."""

import socket
import sys
from types import ModuleType

import pytest

# No test plays or records. On a machine without working audio, such as CI,
# importing sounddevice fails, so stand in for it.
try:
    import sounddevice  # noqa: F401
except Exception:
    stand_in = ModuleType("sounddevice")

    def unavailable(*args, **kwargs):
        raise RuntimeError("no audio in this environment")

    for name in ("InputStream", "OutputStream", "Stream", "playrec", "rec", "play", "wait", "stop",
                 "sleep", "query_devices", "query_hostapis", "check_output_settings", "check_input_settings"):
        setattr(stand_in, name, unavailable)
    for name in ("CallbackFlags", "CallbackStop", "PortAudioError"):
        setattr(stand_in, name, type(name, (Exception,), {}))
    stand_in.default = type("Default", (), {"device": (None, None), "samplerate": None})()
    sys.modules["sounddevice"] = stand_in

@pytest.fixture(autouse=True)
def no_live_phone_server(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep tests away from a phone server that may be running an experiment."""
    connect = socket.socket.connect

    def guarded(self, address):
        if isinstance(address, tuple) and address[1] == 8765:
            raise ConnectionRefusedError("tests may not use the live phone server")
        return connect(self, address)

    monkeypatch.setattr(socket.socket, "connect", guarded)
