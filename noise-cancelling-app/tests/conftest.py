"""Shared pytest configuration."""

import socket
import subprocess
import sys
from types import ModuleType

import pytest

# Programs that change the machine or the phone an experiment may be running on.
OFF_LIMITS = ("osascript", "SwitchAudioSource", "adb", "afplay")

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


@pytest.fixture(autouse=True)
def no_real_sound_or_phone(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep tests from changing the volume, the output device, the phone, or playing and recording.

    A test that stands in for one of these replaces it again itself.
    """
    start = subprocess.Popen.__init__

    def guarded(self, args, *rest, **kwargs):
        program = str(args if isinstance(args, str) else args[0]).split(" ")[0].rsplit("/", 1)[-1]
        if program in OFF_LIMITS:
            raise FileNotFoundError(f"tests may not run {program}")
        start(self, args, *rest, **kwargs)

    def silent(*_args, **_kwargs):
        raise RuntimeError("tests may not use the real speakers or microphone")

    monkeypatch.setattr(subprocess.Popen, "__init__", guarded)
    for name in ("InputStream", "OutputStream", "Stream", "playrec", "rec", "play"):
        monkeypatch.setattr(sys.modules["sounddevice"], name, silent, raising=False)
