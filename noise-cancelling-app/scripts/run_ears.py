"""Quiet a tone at both ears after holding the phone at each. See noise_cancelling/ear_session.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.ear_session import main  # noqa: E402

if __name__ == "__main__":
    main()
