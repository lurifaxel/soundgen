#!/usr/bin/env python3
"""Quiet a noise at your ears by predicting it from the MacBook microphone. See noise_cancelling/predict_ears.py.

    python scripts/web_phone.py          # in one terminal: the phone over Wi-Fi
    python scripts/predict_ears.py       # in another, with the noise on
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.predict_ears import main  # noqa: E402

if __name__ == "__main__":
    main()
