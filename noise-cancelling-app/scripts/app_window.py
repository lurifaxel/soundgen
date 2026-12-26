"""Open the app's window. See noise_cancelling/window/app.py.

    ./.venv/bin/python scripts/app_window.py                 # a normal live run
    ./.venv/bin/python scripts/app_window.py --practice      # on the practice desk: no sound, no phone
    ./.venv/bin/python scripts/app_window.py --ears          # camera on: the ears it tracks show in the window
    ./.venv/bin/python scripts/app_window.py --mac-tone 800  # any first_run.py options on top
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noise_cancelling.window.app import main  # noqa: E402

if __name__ == "__main__":
    main()
