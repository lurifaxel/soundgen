"""Listen for a hum the app could reduce. See noise_cancelling/listen/hum_check.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.listen.hum_check import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
