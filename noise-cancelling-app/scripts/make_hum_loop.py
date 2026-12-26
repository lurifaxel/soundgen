"""Turn a recording into a loop to play as the noise. See noise_cancelling/play/loop.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.play.loop import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
