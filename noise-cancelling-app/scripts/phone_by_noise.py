#!/usr/bin/env python3
"""The one real test of following from a phone by the noise, on the main Mac. Start at `main`.

    python scripts/phone_by_noise.py

Play the noise (such as `sounds/machine-hum-120Hz.wav` on the other Mac) and hold the phone where it asks, at your
ears. Then it says to lay the phone by the noise, within a hand's width or two of it and well away from this Mac,
and to press Enter. Sit where you were and press space to switch the anti-tones off and on; q stops.
It starts the phone server if none answers. Further arguments go to `live_cancel.py`.
"""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Callable

from real_tests import ROOT, phone_answers

COMMAND = ["scripts/live_cancel.py", "--ears", "--phone-by-noise", "--positions", "1"]


def main(argv: list[str] | None = None, run: Callable = subprocess.call,
         ready: Callable[[], bool] = phone_answers) -> int:
    more = list(sys.argv[1:] if argv is None else argv)
    if not ready():
        run([sys.executable, "scripts/prepare_phone_testbed.py", "--mac-output-volume", "40"], cwd=ROOT)
    if not ready():
        print("the phone server does not answer, so nothing was started")
        return 1
    return run([sys.executable, *COMMAND, *more], cwd=ROOT)


if __name__ == "__main__":
    sys.exit(main())
