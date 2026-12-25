"""Put the practice desk where the Mac's sound, volume, clock and phone are, for one process.

It replaces module attributes and `time`'s functions for good, so a practice run has its own process.
"""

from __future__ import annotations

import re
import time
from types import SimpleNamespace

from noise_cancelling.first_run import ear_check, guide, recording
from noise_cancelling.first_run import run as first_run
from noise_cancelling.phone import client
from noise_cancelling.play import devices, mac_audio
from noise_cancelling.practice.phone_app import PhoneApp
from noise_cancelling.practice.world import EPOCH, World
from noise_cancelling.testbed import mac_audio as mac_volume

DEVICES = ({"name": "MacBook Pro Microphone", "max_input_channels": 1, "max_output_channels": 0},
           {"name": "MacBook Pro Speakers", "max_input_channels": 0, "max_output_channels": 2})


class _Stream:
    latency = (0.12, 0.138)
    samplerate = 48_000

    def __init__(self, world: World, callback) -> None:
        self.world, self.callback = world, callback

    def start(self) -> None:
        self.world.callback = self.callback

    def stop(self) -> None:
        self.world.callback = None

    def close(self) -> None:
        pass


def _camera(world: World):
    """A camera that sees the head exactly, unless the face is hidden."""
    start = [world.head.copy()]

    def offset():
        return None if world.face_hidden else world.head - start[0]

    def head():
        return None if world.face_hidden else float(((world.head - start[0]) ** 2).sum() ** 0.5)

    head.offset, head.restart, head.use_distance = offset, lambda: start.__setitem__(0, world.head.copy()), str
    head.setup = {"practice": True}
    return head


def install(world: World, phone: PhoneApp) -> None:
    sound = SimpleNamespace(
        query_devices=lambda index=None: list(DEVICES) if index is None else DEVICES[index],
        Stream=lambda *, callback, **how: _Stream(world, callback))
    devices.sd = mac_audio.sd = sound

    time.sleep = world.advance
    time.monotonic = time.perf_counter = lambda: world.now
    time.time = lambda: EPOCH + world.now

    def osascript(words: str) -> str:
        asked = re.search(r"set volume output volume (\d+)", words)
        if asked:
            world.volume = int(asked[1])
        return str(world.volume)

    def run(command, **how):
        return SimpleNamespace(stdout=osascript(command[-1]), stderr="", returncode=0)

    def attempt(command, **details):
        osascript(command[-1])
        return {"ok": True, "detail": "", **details}

    mac_volume.shutil = SimpleNamespace(which=lambda name: name)
    mac_volume.run, mac_volume.attempt = run, attempt
    first_run.mac_volume = lambda: world.volume
    first_run.warn_if_busy = lambda: None
    first_run._camera = lambda args, *others: _camera(world) if not args.no_camera else (lambda: None)

    def post(server_url, payload, timeout_sec=10.0):
        return phone.command(payload)

    client.post_phone_command = recording.post_phone_command = post
    client.Phone._get = lambda self, path, *, timeout: phone.get(path)

    follow = guide.follow

    def scored(*args, **kwargs):
        """The truth at the ears is counted while the session is cancelling, not while it tests."""
        world.score(True)
        try:
            return follow(*args, **kwargs)
        finally:
            world.score(False)

    guide.follow = ear_check.follow = scored
