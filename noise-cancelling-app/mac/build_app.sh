#!/usr/bin/env bash
# Build Quiet.app, sandboxed and signed for this Mac only. Needs the Command Line Tools or Xcode.
#     mac/build_app.sh && open mac/build/Quiet.app
set -euo pipefail
cd "$(dirname "$0")"
swift build -c release --product Quiet
app=build/Quiet.app
rm -rf "$app"
mkdir -p "$app/Contents/MacOS"
cp app/Info.plist "$app/Contents/Info.plist"
cp "$(swift build -c release --show-bin-path)/Quiet" "$app/Contents/MacOS/Quiet"
codesign --force --sign - --options runtime --entitlements app/Quiet.entitlements "$app"
echo "built $PWD/$app"
