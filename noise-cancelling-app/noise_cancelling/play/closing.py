"""Close the sound without ever hanging on it. See `close_or_exit`.

On the Mac, stopping a stream can deadlock inside CoreAudio: the run then sits there until it is killed.
So whatever must be kept is written first, and the closing gets a few seconds.
"""

from __future__ import annotations

import os
import sys
import threading
from collections.abc import Callable

CLOSE_SEC = 4.0


def close_or_exit(*closers: Callable[[], object], seconds: float = CLOSE_SEC,
                  leave: Callable[[int], object] = os._exit) -> None:
    """Call each closer in turn. If they are not done in `seconds`, end the process, which ends its sound."""

    def close() -> None:
        for closer in closers:
            try:
                closer()
            except Exception as problem:  # noqa: BLE001 - the others still have to be closed
                print(f"warning: closing failed: {problem}", flush=True)

    worker = threading.Thread(target=close, daemon=True)
    worker.start()
    worker.join(seconds)
    if worker.is_alive():
        print("warning: the sound did not close, so the program is ended. Everything is saved.", flush=True)
        sys.stdout.flush()
        leave(0)
