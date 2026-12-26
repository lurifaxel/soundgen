"""Keys are read one press at a time."""

from __future__ import annotations

import os
import pty

from noise_cancelling.play.keys import single_keys


def test_one_press_is_enough_in_a_terminal() -> None:
    ours, theirs = pty.openpty()
    with os.fdopen(theirs) as terminal, single_keys(terminal) as read:
        assert read() is None
        for sent, meant in ((b" ", "t"), (b"E", "e"), (b"\n", ""), (b"q", "q")):
            os.write(ours, sent)
            assert read() == meant
        os.write(ours, b"\x1b[A")
        assert read() is None and read() is None
    os.close(ours)
