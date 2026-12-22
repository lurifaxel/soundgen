"""Run one session in the background until asked to stop, and report as it goes.

Events are put on a queue as (kind, value): "log" text, "tones" table rows, and "done".
"""

from __future__ import annotations

import contextlib
import queue
import threading
import time

from noise_cancelling.gui.rows import tone_rows
from noise_cancelling.gui.settings import Settings
from noise_cancelling.phone.client import Phone
from noise_cancelling.play.devices import open_output, resolve_output_device
from noise_cancelling.play.players import ToneSet
from noise_cancelling.play.test_noise import TestNoise
from noise_cancelling.session import ANTI_SAMPLE_RATE, listen_for_tones, measure_speaker_path
from noise_cancelling.track.anti_tones import AntiTones
from noise_cancelling.track.watch import watch


class Runner:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.events: queue.Queue = queue.Queue()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def running(self) -> bool:
        return self._thread.is_alive()

    def wait(self, timeout_sec: float) -> None:
        self._thread.join(timeout_sec)

    def _run(self) -> None:
        with contextlib.redirect_stdout(_Log(self.events)):
            try:
                self._cancel()
            except (Exception, SystemExit) as error:  # show it in the window instead of dying silently
                print(f"stopped: {error}")
        self.events.put(("done", None))

    def _cancel(self) -> None:
        args = self.settings.session_args()
        phone = Phone(args.server_url, args.server_root)
        anti_device, _ = resolve_output_device(args.anti_output_device, role="anti")
        noise = TestNoise(args, anti_device) if args.source_tones else None
        anti = ToneSet(ANTI_SAMPLE_RATE, max(args.max_tones, 8))
        streams = [open_output(anti_device, ANTI_SAMPLE_RATE, anti), *([noise.stream] if noise else [])]
        try:
            streams[0].start()
            model = measure_speaker_path(phone, anti, {}) if args.mode == "reuse" else None
            if noise:
                noise.stream.start()
            anti_tones = AntiTones(anti, model, probe_amplitude=args.probe_amplitude,
                                   max_amplitude=args.max_anti_amplitude)
            if not self._stop.is_set():
                self._follow(args, phone, anti_tones)
        finally:
            for stream in streams:
                stream.stop()
                stream.close()
            print("speakers off")

    def _follow(self, args, phone: Phone, anti_tones: AntiTones) -> None:
        listen_for_tones(args, phone, anti_tones, {})

        def show(tones: list[dict]) -> None:
            self.events.put(("tones", tone_rows(anti_tones.frequencies, tones)))

        watch(phone, anti_tones, args, time.monotonic(), [], stop=self._stop.is_set, on_step=show)


class _Log:
    """Stands in for standard output, so the session's messages reach the window."""

    def __init__(self, events: queue.Queue) -> None:
        self.events = events

    def write(self, text: str) -> int:
        if text.strip():
            self.events.put(("log", text.rstrip()))
        return len(text)

    def flush(self) -> None:
        pass
