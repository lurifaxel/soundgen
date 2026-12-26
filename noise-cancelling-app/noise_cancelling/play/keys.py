"""Single key presses from the terminal, with no Enter. Start at `single_keys`.

Space (or t) switches the anti-tone off and on, so it comes through as "t"; Enter comes through as "".
Where the input is not a terminal, as under the window, whole lines are read as before.
"""

from __future__ import annotations

import os
import select
import sys
import termios
import tty
from collections.abc import Callable, Iterator
from contextlib import contextmanager

from noise_cancelling.first_run.listen import typed

TOGGLE = "t"


@contextmanager
def single_keys(stream=None) -> Iterator[Callable[[], str | None]]:
    """Gives `read()`: the key pressed since last asked, or None."""
    stream = stream or sys.stdin
    if not stream.isatty():
        yield typed
        return
    fd = stream.fileno()
    before = termios.tcgetattr(fd)
    tty.setcbreak(fd)
    try:
        yield lambda: pressed(fd)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, before)


def pressed(fd: int) -> str | None:
    if not select.select([fd], [], [], 0)[0]:
        return None
    data = os.read(fd, 1)
    if not data:
        return "q"  # the input is gone: stop
    if data == b"\x1b":  # an arrow or the like: drop the rest of it
        while select.select([fd], [], [], 0.01)[0] and os.read(fd, 16):
            pass
        return None
    key = data.decode(errors="ignore").lower()
    return "" if key in ("\n", "\r") else TOGGLE if key == " " else key
