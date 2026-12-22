"""Shared pytest configuration.

Some tests replay measurements captured on the real hardware rig. Those files live
under ``runs/``. That directory is ignored by Git, so the few files the tests need
were added with ``git add -f``. Tests are marked ``recordings`` and skip if a file
is missing.
"""

from pathlib import Path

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

ROOT = Path(__file__).resolve().parents[1]


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers", "recordings(*paths): needs hardware recordings, given relative to the project root"
    )


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        missing = [
            path
            for marker in item.iter_markers("recordings")
            for path in marker.args
            if not (ROOT / path).exists()
        ]
        if missing:
            item.add_marker(pytest.mark.skip(reason=f"hardware recording not available: {missing[0]}"))


@pytest.fixture(autouse=True)
def no_live_phone_server(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep tests away from a phone server that may be running an experiment."""
    connect = socket.socket.connect

    def guarded(self, address):
        if isinstance(address, tuple) and address[1] == 8765:
            raise ConnectionRefusedError("tests may not use the live phone server")
        return connect(self, address)

    monkeypatch.setattr(socket.socket, "connect", guarded)
