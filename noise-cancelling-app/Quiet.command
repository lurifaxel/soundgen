#!/bin/sh
# Double-click in Finder to open the app as a user would get it.
cd "$(dirname "$0")" && exec ./.venv/bin/python scripts/quiet.py "$@"
