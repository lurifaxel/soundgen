#!/usr/bin/env bash
# Build Quiet.app, sandboxed and signed for this Mac only. Needs the Command Line Tools or Xcode.
#     mac/build_app.sh && open mac/build/Quiet.app
set -euo pipefail
cd "$(dirname "$0")"
swift build -c release --product Quiet
app=build/Quiet.app
rm -rf "$app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources" build/Quiet.iconset
for size in 16 32 128 256 512; do
    sips -z $size $size app/icon.png --out "build/Quiet.iconset/icon_${size}x${size}.png" >/dev/null
    sips -z $((2 * size)) $((2 * size)) app/icon.png --out "build/Quiet.iconset/icon_${size}x${size}@2x.png" >/dev/null
done
iconutil -c icns build/Quiet.iconset -o "$app/Contents/Resources/Quiet.icns"
cp app/PrivacyInfo.xcprivacy "$app/Contents/Resources/"
cp -R app/FaceMesh.mlpackage app/FaceMesh.LICENSE.txt "$app/Contents/Resources/"
cp app/Info.plist "$app/Contents/Info.plist"
cp "$(swift build -c release --show-bin-path)/Quiet" "$app/Contents/MacOS/Quiet"
codesign --force --sign - --options runtime --entitlements app/Quiet.entitlements "$app"
echo "built $PWD/$app"
