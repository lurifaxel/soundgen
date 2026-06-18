# Current Understanding: LG PCM capture reliability

## Snapshot
- Status: `blocked`
- Last updated: `2026-06-18 08:20 UTC`
- Scope: what the LG H870 PCM capture work has established about the phone-side measurement harness and its limits.

## What We Know
- The LG H870 can pass prep: `adb reverse`, phone server, Metro, foreground, heartbeat, and mic meter.
- The recent JS and native marker work can now verify whether the running app matches the expected bundle.
- Keeping the mic meter mounted across raw-capture changes is the right shape for avoiding remount artifacts.
- The smoke harness now waits for markers and uploaded artifacts, not just a status flag.
- The release APK improved first-buffer behavior on the LG, but most sources still returned zeros or no WAV.
- `unprocessed` is the only source that ever produced a short buffer in the release-build session.
- The Pixel comparison did not complete, so it should not be used as evidence.
- The current shell sees no attached `adb` device, so the LG cannot be exercised in this workspace right now.
- An `adb start-server` retry did not change device visibility.

## What Seems Non-Viable
- Treating the LG H870 as a reliable per-source comparison device.
- Running the five-source matrix before one source yields non-silent audio.
- Using source metadata alone as proof that the capture path is working.
- Continuing cancellation tuning before phone-side measurement is trustworthy.

## What Still Looks Plausible
- A narrow LG-only smoke that proves one clean non-silent source capture and repeats.
- Using the markers to separate stale bundle problems from audio path problems.
- If the LG stays silent after the marker and lifecycle fixes, the remaining issue is probably harness or device limitation.

## Current Constraint
- The LG H870 capture path still does not reliably deliver non-silent WAVs, so the measurement harness cannot yet support meaningful source ranking or cancellation optimization.
- The phone is also currently disconnected, so the next run cannot begin until the LG is reattached and visible to `adb`.
- A server reset did not surface the LG, so the remaining blocker is still device connectivity or USB debugging authorization.

## Algorithm Overview
- Prep the LG, verify the app markers and heartbeat, keep the mic meter mounted, then arm a short raw capture and wait for a WAV upload.
- The smoke is designed to catch stale bundles and remount artifacts before treating a run as valid.

## Domain Terms
- `heartbeat`: the phone app status published to the Mac server.
- `app marker`: the runtime string that proves the app bundle matches the expected build.
- `JS marker` and `native marker`: version tags from the JS and native PCM code paths.
- `mic meter`: the live PCM capture panel used by the phone harness.
- `raw capture`: the short WAV upload used for smoke validation.

## Most Useful Next Experiments
- Reconnect the LG H870 and rerun `prepare_phone_testbed.py` plus the LG single-source smoke.
- Run the LG single-source smoke with the marker gates and a clean reinstall.
- If that passes, repeat it three times and then widen back to the five-source smoke.
- If it still returns zeros, stop source exploration and decide whether to change device or change the capture API.

## What To Change
- Keep the marker gate and non-remount meter path.
- Keep the experiment surface small until one source is proven.
- Only move back to cancellation scoring after the smoke is stable.

## What Not To Spend Time On
- Further five-source ranking on the LG before one source is clean.
- More cancellation tuning on data that may still be stale or silent.
- Device comparisons until the LG path is either stable or clearly impossible.

## Evidence Links
- [2026-06-17_15-43_phone_pcm_lifecycle_harness_fix.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-17_15-43_phone_pcm_lifecycle_harness_fix.md)
- [2026-06-17_14-48_pixel10_pcm_mic_source_probe.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-17_14-48_pixel10_pcm_mic_source_probe.md)
- [2026-06-11_11-39_release_apk_pcm_mic_source_probe.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-11_11-39_release_apk_pcm_mic_source_probe.md)
- [2026-06-09_19-45_phone_audio_stream_no_source_switch.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-09_19-45_phone_audio_stream_no_source_switch.md)

## Notes
- The current blocker is measurement fidelity on the LG, not cancellation tuning.
- Keep the scope narrow until one source produces repeatable non-silent audio.
- No ADB device is attached in the current shell session.
- A manual restart of the adb server still showed no attached device.
