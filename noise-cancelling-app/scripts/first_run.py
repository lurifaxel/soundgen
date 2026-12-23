"""The guided, recorded first test on the Mac. See noise_cancelling/first_run/run.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.first_run.run import main  # noqa: E402

if __name__ == "__main__":
    main()
