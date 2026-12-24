"""Measure the speakers and the phone in a quiet room. See docs/quiet-test.md."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.quiet_test.run import main  # noqa: E402

if __name__ == "__main__":
    main()
