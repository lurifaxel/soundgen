#!/usr/bin/env bash
# Put the hosted page in public/: the Mac's own page, with link.js swapped for the one that uses WebRTC.
set -euo pipefail
cd "$(dirname "$0")"
rm -rf public && mkdir public
cp ../web/index.html ../web/app.js ../web/bank.js ../web/mic-worklet.js public/
cp link.js privacy.html public/
