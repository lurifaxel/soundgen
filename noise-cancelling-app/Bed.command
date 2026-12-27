#!/bin/sh
# Double-click in Finder for bed mode: quiet at your upper ear, with a dark screen.
cd "$(dirname "$0")" && exec ./.venv/bin/python scripts/quiet.py --bed "$@"
