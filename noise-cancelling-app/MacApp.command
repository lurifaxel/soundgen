#!/bin/sh
# Double-click in Finder to build the native Mac app and open it. See mac/README.md.
cd "$(dirname "$0")" && mac/build_app.sh && exec open mac/build/Quiet.app
