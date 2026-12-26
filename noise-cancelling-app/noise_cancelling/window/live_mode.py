"""The window's side of `scripts/live_cancel.py`: get the phone, run it, and report how hard the speakers play.

The script runs here unchanged. The window reads what it prints and types Enter and q to it. The one
thing it does not print is how loud it plays, so its tones are watched and that is printed too.
"""

from __future__ import annotations

import sys

from noise_cancelling.paths import APP_ROOT
from noise_cancelling.window.start import CABLE_FREE, live_run, server_state, web_phone_problem

SPEAKERS_LINE = "window-speakers "  # then the loudest tone's share of its limit
LIMIT = 0.12  # as `noise_cancelling.live.Live` has it, of full scale


def watched(tones: type, say=print) -> type:
    """`tones`, saying how hard it plays each time that changes by a hundredth."""

    class Watched(tones):
        def __init__(self, *args, **kwargs) -> None:
            super().__init__(*args, **kwargs)
            self._levels: dict[int, float] = {}
            self._said = -1.0
            self._balance: dict[int, float] = {}  # how hard the harder speaker plays a tone, per unit

        def set_balance(self, index, left, right) -> None:
            super().set_balance(index, left, right)
            self._balance[index] = max(abs(left), abs(right))

        def set(self, index, frequency_hz, amplitude, *args, **kwargs) -> None:
            super().set(index, frequency_hz, amplitude, *args, **kwargs)
            self._levels[index] = abs(amplitude)
            loudness = sum(level * self._balance.get(i, 1.0) for i, level in self._levels.items())
            share = round(min(1.0, loudness / LIMIT), 2)
            if share != self._said:
                self._said = share
                say(f"{SPEAKERS_LINE}{share}", flush=True)

    return Watched


def main(options: list[str]) -> int:
    live_run.update()
    live_run.install(camera="--ears" in options and "--no-camera" not in options)
    problem = web_phone_problem(server_state())
    if problem is None:
        problem = live_run.set_up_phone()
        problem = f"{problem} {CABLE_FREE}" if problem else ""
    if problem:
        return live_run.stop(problem)
    sys.path.insert(0, str(APP_ROOT / "scripts"))
    import live_cancel  # after the update, so that it is the new one

    live_cancel.ToneSet = watched(live_cancel.ToneSet)
    live_cancel.live_ears_run.ToneSet = watched(live_cancel.live_ears_run.ToneSet)
    live_cancel.main(options)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
