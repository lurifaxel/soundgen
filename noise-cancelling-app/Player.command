#!/bin/sh
# Double-click on the OTHER Mac for the real tests: it plays what the main Mac asks for, and stays awake.
cd "$(dirname "$0")" || exit 1
git pull --ff-only --quiet || echo "could not update the code, so running what is here"
exec caffeinate -i python3 scripts/noise_player.py --remote
