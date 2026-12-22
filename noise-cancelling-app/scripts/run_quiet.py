"""Cancel the steady tones the phone hears. See noise_cancelling/session.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.session import main  # noqa: E402

if __name__ == "__main__":
    main()
