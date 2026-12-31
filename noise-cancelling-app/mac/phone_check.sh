#!/usr/bin/env bash
# The app linked to a made-up phone, both on this Mac, with the hosted page served here. No sound.
#     mac/build_app.sh && mac/phone_check.sh      # needs node; installs playwright into mac/build
set -euo pipefail
cd "$(dirname "$0")/.."
bash noise_cancelling/phone/hosted/build.sh
npm --prefix noise_cancelling/phone/hosted install --silent
npm --prefix mac/build install --silent playwright@1
(cd mac/build && npx playwright install chromium)
log=mac/build/phone_check.log
node tests/hosted_site.mjs > mac/build/site.log & site=$!
trap 'kill $site 2>/dev/null || true' EXIT
sleep 2
app=mac/build/Quiet.app/Contents/MacOS/Quiet
"$app" --link-check "$(head -1 mac/build/site.log)" > "$log" 2>&1 & check=$!
for _ in $(seq 100); do grep -q '^address ' "$log" && break; sleep 0.2; done
NODE_PATH=mac/build/node_modules node mac/phone_check.cjs "$(sed -n 's/^address //p' "$log")" 30 || true
status=0
wait $check || status=$?
grep -v '^address ' "$log"
exit $status
