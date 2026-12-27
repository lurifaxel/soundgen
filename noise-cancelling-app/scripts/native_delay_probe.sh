#!/bin/sh
# Build the native delay probe with Apple's command line tools and run it; see native_delay_probe.c.
# `--build-only` compiles and stops: it plays and opens nothing.
set -e
cd "$(dirname "$0")/.."
mkdir -p runs/delay_probe
clang -O2 -Wall -Wextra -o runs/delay_probe/native_delay_probe scripts/native_delay_probe.c \
    -framework CoreAudio -framework CoreFoundation
[ "$1" = "--build-only" ] && { echo "built runs/delay_probe/native_delay_probe"; exit 0; }
exec runs/delay_probe/native_delay_probe "$@"
