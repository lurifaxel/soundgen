#!/bin/sh
# Double-click in Finder to check the iPhone as the Mac's microphone: about 4 minutes, quiet hums.
cd "$(dirname "$0")" && exec ./.venv/bin/python scripts/iphone_mic_check.py "$@"
