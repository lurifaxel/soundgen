"""Ending the sound side for certain: silent at once, then gone. Start at `watch`.

The window can be closed, stopped with Ctrl+C, or die. Each time the speakers go silent straight away and this
process ends within a few seconds, also where closing the sound hangs inside Core Audio.
"""

from __future__ import annotations

import _thread
import os
import signal
import sys
import threading
from collections.abc import Callable

LOOK_SEC = 0.2
END_SEC = 4.0  # for keeping the run and closing, once told to stop. The window waits 5 s before it kills


class Unbroken:
    """Standard output that goes quiet, not wrong, once nothing reads it any more."""

    def __init__(self, stream) -> None:
        self.stream = stream

    def write(self, words: str) -> int:
        try:
            return self.stream.write(words)
        except OSError:
            return len(words)

    def flush(self) -> None:
        try:
            self.stream.flush()
        except OSError:
            pass

    def __getattr__(self, name: str):
        return getattr(self.stream, name)


def watch(hush: Callable[[], object], *, parent: Callable[[], int] = os.getppid,
          leave: Callable[[int], object] = os._exit) -> Callable[[], None]:
    """Hush on Ctrl+C or when the window is gone, and see that the process ends. Returns how to stop watching."""
    born_to, over = parent(), threading.Event()
    deadline = threading.Timer(END_SEC, leave, (0,))
    deadline.daemon = True

    def stop_now() -> None:
        hush()
        if not deadline.is_alive():
            deadline.start()

    def look() -> None:
        while not over.wait(LOOK_SEC):
            if parent() != born_to:
                stop_now()
                _thread.interrupt_main()
                return

    def interrupted(number, frame) -> None:
        stop_now()
        raise KeyboardInterrupt

    before = None
    if threading.current_thread() is threading.main_thread():
        before = signal.signal(signal.SIGINT, interrupted)
    threading.Thread(target=look, daemon=True).start()

    def done() -> None:
        over.set()
        deadline.cancel()
        if before is not None:
            signal.signal(signal.SIGINT, before)

    return done


def end() -> None:
    """Leave without Python's own shutdown: PortAudio's, run then, has deadlocked with streams on the Mac."""
    sys.stdout.flush()
    os._exit(0)
