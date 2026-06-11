# Current Goal: Phone Mic Mode Explorer

## Snapshot
- Status: `blocked`
- Last updated: `2026-06-11 11:39 UTC`
- Scope: get the 1x5x1 PCM mic source integration smoke green on the
  LG H870 so the noise-cancelling matrix can rank the five
  `MediaRecorder.AudioSource` values honestly and the user can iterate
  on "which sound settings are best for noise cancelling".

## Current Goal
Decide with the user which of the three next-step paths to take on the
device-side blocker, then act on it. The release APK is built and
installed; the smoke harness is updated for the release build's
cleanup-triggered upload. The blocker is the LG H870's audio HAL, not
the harness.

## Previous Goal
Decide which of the three next-step paths to take on the device-side
blocker (release build, different device, parallel settings-axis
work).

## Previous Goal Status
`completed` (for the release-build option)

`./gradlew assembleRelease` built a 67.6 MB release APK
(`mobile/phone-noise-source/android/app/build/outputs/apk/release/app-release.apk`).
It was installed on the LG H870 and probed against each of the five
`MediaRecorder.AudioSource` values. The release build is faster and
more predictable than the dev client, but the LG H870's audio HAL
still only delivers `unprocessed` (one short buffer per host lifetime,
and only on a same-source re-arm). See
`docs/experiments/2026-06-11_11-39_release_apk_pcm_mic_source_probe.md`
for the per-source results and the three remaining next-step options.

## Notes
- The release APK is reproducible from the commit. The `android/`
  directory is gitignored, so the APK is not in git, but the source
  and the build steps are.
- The smoke harness now uses the cleanup-triggered upload (kick the
  meter when samples land) and a same-source re-arm preflight. These
  changes are real and useful; they make the smoke reliable on the
  release build for the `unprocessed` source on this device.
- The noise-cancelling *settings* axis (tone frequency × amplitude ×
  anti-noise profile) does not strictly require the per-source matrix
  to be operational. It can be evaluated today on the single
  `unprocessed` source that works on the LG H870 release build.
