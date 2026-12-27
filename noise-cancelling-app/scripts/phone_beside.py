#!/usr/bin/env python3
"""Quiet one steady tone with the phone put down once beside your head. See noise_cancelling/live_ears_beside.py.

    python scripts/phone_beside.py

One command: it starts the phone's page (and shows its address the first time), waits for the tone, and says to put
the phone down about 20 cm beside your head and press Enter. Then space switches the anti-tone off and on; q stops.
Further arguments go to `live_cancel.py`.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import live_cancel  # noqa: E402

if __name__ == "__main__":
    live_cancel.main(["--ears", "--beside", "--max-tones", "1", *sys.argv[1:]])
