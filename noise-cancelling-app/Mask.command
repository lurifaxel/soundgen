#!/bin/sh
# Double-click in Finder to play a soft sound that makes a fan's rush less noticeable.
cd "$(dirname "$0")" && exec ./.venv/bin/python scripts/mask.py "$@"
