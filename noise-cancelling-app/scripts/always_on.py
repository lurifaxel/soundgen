#!/usr/bin/env python3
"""Quiet low hums around the Mac by itself, with nothing measured at your ears. See noise_cancelling/always_on.

    python scripts/always_on.py

y: it got quieter (keep it, at full strength)   n: not quieter (one hum at a time)   o: off / on   q: stop
What the sliders found is kept for that pitch and `--place`, and used at the next start.
Each run leaves `runs/always-on/<time>/report.json`, second by second, and ends with a RESULT: PASS or FAIL line.
Unattended: `--seconds 60 --expect 150`. `--ui` is for a window over it: see `always_on/ui.py`, which also has the
sliders that fine-tune while it goes on cancelling.
"""

from __future__ import annotations

import argparse
import functools
import queue
import sys
import threading
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling import ear_session  # noqa: E402
from noise_cancelling.always_on.buffers import Buffers  # noqa: E402
from noise_cancelling.always_on.chair import Chair  # noqa: E402
from noise_cancelling.always_on.decide import Context  # noqa: E402
from noise_cancelling.always_on.live import SLOTS, Live  # noqa: E402
from noise_cancelling.always_on.tune import Store, Tuning  # noqa: E402
from noise_cancelling.always_on.ui import Report  # noqa: E402
from noise_cancelling.always_on.verdict import verdict  # noqa: E402
from noise_cancelling.ear_rig import Rig  # noqa: E402
from noise_cancelling.first_run.session_log import SessionLog, encode  # noqa: E402
from noise_cancelling.paths import APP_ROOT  # noqa: E402
from noise_cancelling.play.closing import close_or_exit  # noqa: E402
from noise_cancelling.play.devices import resolve_input_device, resolve_output_device  # noqa: E402
from noise_cancelling.play.keys import TOGGLE, single_keys  # noqa: E402
from noise_cancelling.play.mac_audio import SAMPLE_RATE, MacAudio  # noqa: E402
from noise_cancelling.play.players import ToneSet  # noqa: E402
from noise_cancelling.see.apart import WatchApart  # noqa: E402
from noise_cancelling.solve.start_guess import mac_model, profile  # noqa: E402
from noise_cancelling.testbed.mac_audio import (  # noqa: E402
    ensure_macos_output_volume,
    lower_output_volume,
    route_macos_output,
)
from noise_cancelling.user_mode import leaving  # noqa: E402

CAMERA_EVERY_SEC = 0.2  # whether anyone is there needs no more
HISTORY_MOST = 40_000  # entries of the report kept, some hours
HELP = "y: that got quieter   n: it did not: try one hum at a time, or the next setting   o: off / on   q: stop"


def open_camera(folder: Path) -> Chair:
    """The camera, to go quiet when the chair is empty. Without it everything else works."""
    try:
        chair = Chair(WatchApart(folder, every_sec=CAMERA_EVERY_SEC))
    except Exception as problem:  # whatever is wrong with the camera, the hum is still quieted
        print(f"no camera ({problem}): it will not go quiet when you leave", flush=True)
        return Chair()
    print("the camera is on: quiet after 10 s with nobody in view, back when you are", flush=True)
    return chair


class Keys:
    """What was typed or slid since last looked: the sliders answer at once, the rest at the next step."""

    def __init__(self, read, tuning: Tuning | None, report: Report | None = None) -> None:
        self.read, self.tuning, self.report = read, tuning, report
        self.off = self.quit = self.quieter = self.worse = False

    def take(self) -> None:
        self._take()
        if self.report:
            self.report.send(self.off)

    def _take(self) -> None:
        for _ in range(200):  # a moving slider says many lines
            if (key := self.read()) is None:
                return
            if self.tuning and self.tuning.line(key):
                continue
            if key in ("q", "y", "n"):
                print(f"{key} pressed", flush=True)  # what comes of it is said at the next step
                self.quit, self.quieter, self.worse = key == "q", key == "y", key == "n"
                return
            if key in ("o", TOGGLE):
                self.off = not self.off
                print("switched OFF" if self.off else "on again", flush=True)
            else:
                print(HELP, flush=True)


def run(live: Live, read, seconds: float, chair: Chair | None = None, tuning: Tuning | None = None,
        report: Report | None = None, sound: Buffers | None = None) -> None:
    chair, keys = chair or Chair(), Keys(read, tuning, report)
    if tuning:
        live.between = keys.take
    while not live.stopped and live.at < seconds * SAMPLE_RATE:
        keys.take()
        if keys.quit:
            return
        context = Context(face=chair.face(), off=keys.off, quieter=keys.quieter, worse=keys.worse)
        keys.quieter = keys.worse = False  # before the step: a key pressed during it is for the next
        live.step(context)
        if sound:
            sound.watch(live)
        if len(live.history) > HISTORY_MOST:  # the window runs for days
            del live.history[: HISTORY_MOST // 2]


def window_lines(stream) -> queue.Queue:
    """The window's lines as they come. A slider sends many at once, which `select` on a buffered stream misses."""
    lines: queue.Queue = queue.Queue()

    def collect() -> None:
        for line in stream:
            lines.put(line.strip().lower())
        lines.put("q")  # the input is gone: stop

    threading.Thread(target=collect, daemon=True).start()
    return lines


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--volume", type=int, default=70, choices=range(76), metavar="0-75", help="the Mac's volume")
    parser.add_argument("--minutes", type=float, default=60.0)
    parser.add_argument("--seconds", type=float, help="stop after this long, for a run nobody watches")
    parser.add_argument("--expect", type=float, metavar="HZ", help="the pitch played, for the pass or fail at the end")
    parser.add_argument("--speakers", default="MacBook Pro Speakers")
    parser.add_argument("--microphone", default="MacBook Pro Microphone")
    parser.add_argument("--no-camera", action="store_true", help="do not go quiet when the chair is empty")
    parser.add_argument("--place", default="desk", help="where the Mac stands: saved settings are kept apart")
    parser.add_argument("--ui", action="store_true", help="print lines for a window: see always_on/ui.py")
    parser.add_argument("--big-buffer", action=argparse.BooleanOptionalAction, default=True,
                        help="keep much sound in hand against stalls (the default), or try the Mac's own little")
    args = parser.parse_args(argv)
    if not route_macos_output(args.speakers)["ok"]:
        print(f"warning: check that the Mac's sound output is {args.speakers}", flush=True)
    lower_output_volume(args.volume)  # first: this stops the run if a louder Mac cannot be turned down
    ensure_macos_output_volume(args.volume)

    log = SessionLog.new(APP_ROOT / "runs" / "always-on")
    mac = MacAudio(ToneSet(SAMPLE_RATE, SLOTS))
    watched = lambda: None  # noqa: E731
    report = None
    if args.ui:
        sys.stdout = leaving.Unbroken(sys.stdout)  # the window that reads it may go first
        watched = leaving.watch(mac.hush)
        report = Report(None, None, args.place)
        report.send(state="starting")
    open_stream = functools.partial(mac.open, resolve_input_device(args.microphone),
                                    resolve_output_device(args.speakers, role="anti")[0])
    sound = Buffers(mac, open_stream, args.big_buffer)
    live, chair = None, Chair()
    try:
        chair = chair if args.no_camera else open_camera(log.folder / "camera")  # before the sound starts
        sound.start()
        live = Live(Rig(mac, None), ear_session.parse_args([]), mac_model(), say=lambda words: print(words, flush=True))
        live.delay_sec = sound.delay_sec
        print(f"sound delay {live.delay_sec:.2f} s", flush=True)
        print(f"profile: {profile()} ({mac_model() or 'unknown Mac'}). Listening; a new hum takes about 20 s.\n{HELP}",
              flush=True)
        typed = window_lines(sys.stdin) if args.ui else None
        with single_keys() as keys_pressed:
            read = keys_pressed if typed is None else (lambda: None if typed.empty() else typed.get())
            store = Store(APP_ROOT / "runs" / "always-on" / "settings.json", args.place, mac_model())
            live.known, tuning = store.speakers_at, Tuning(live.app, store)
            if report:
                report.live, report.tuning = live, tuning
            run(live, read, args.seconds or args.minutes * 60.0, chair, tuning, report, sound)
    except KeyboardInterrupt:
        pass
    finally:
        history = live.history if live else []
        line, summary = verdict(history, args.expect, live.stopped if live else "it did not start")
        log.write("report.json", encode({"started_utc": datetime.now(UTC).isoformat(), "volume": args.volume,
                                         "model": mac_model(), "summary": summary, "blocks": mac.timings,
                                         "history": history}))
        print("saved", log.folder / "report.json", flush=True)
        print(line, flush=True)
        close_or_exit(sound.close, chair.close, log.close)
        watched()
        if args.ui:
            leaving.end()


if __name__ == "__main__":
    main()
