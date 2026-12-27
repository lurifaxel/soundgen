"""Is anyone at the desk, as far as the camera can tell? See `Chair`.

The chair counts as empty only once a face has been seen: a camera that never finds one (dark room, lid angle),
has stopped or was never there leaves the sound on. `decide.py` waits `AWAY_SEC` without a face before it is quiet.
"""

from __future__ import annotations


class Chair:
    def __init__(self, watch=None) -> None:
        """`watch` is `see/apart.py`'s `WatchApart`, or None without a camera."""
        self.watch, self.seen = watch, False

    def face(self) -> bool:
        if self.watch is None or not self.watch.seeing():
            return True
        here = self.watch.middle() is not None
        self.seen = self.seen or here
        return here or not self.seen

    def close(self) -> None:
        if self.watch is not None:
            self.watch.close()
