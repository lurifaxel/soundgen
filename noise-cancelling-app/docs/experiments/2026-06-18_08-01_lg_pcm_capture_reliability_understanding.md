# Current Understanding: LG PCM capture reliability

## Snapshot
- Status: `active`
- Last updated: `2026-06-18 08:29 UTC`
- Scope: what the LG H870 PCM capture work has established about the phone-side measurement harness and its limits.

## What We Know
- The LG H870 can pass prep: `adb reverse`, phone server, Metro, foreground, heartbeat, and mic meter.
- The recent JS and native marker work can now verify whether the running app matches the expected bundle.
- Keeping the mic meter mounted across raw-capture changes is the right shape for avoiding remount artifacts.
- The smoke harness now waits for markers and uploaded artifacts, not just a status flag.
- The release APK improved first-buffer behavior on the LG, but most sources still returned zeros or no WAV.
- `default` and `voice_recognition` now produce non-silent audio on the LG in the current prep flow.
- `voice_recognition` repeated above the silence floor across two clean runs.
- `unprocessed` is below the silence floor in the current full smoke.
- `voice_communication` and `voice_performance` are still silent in the current full smoke.
- The Pixel comparison did not complete, so it should not be used as evidence.
- The current shell now sees the LG over `adb`, and prep completed cleanly.

## What Seems Non-Viable
- Treating `voice_communication` or `voice_performance` as usable sources on this LG.
- Using source metadata alone as proof that the capture path is working.
- Continuing cancellation tuning before the LG source choice is stable enough to trust.

## What Still Looks Plausible
- Using `voice_recognition` as the repeatable LG source for now.
- Running a few more clean repeats to confirm whether `default` is also stable enough.
- Using the markers to separate stale bundle problems from audio path problems.

## Current Constraint
- The LG H870 now yields real audio for some sources, but the source choice is not yet settled enough to treat the harness as fully trustworthy.
- `voice_recognition` is the current best repeatable source, while `unprocessed`, `voice_communication`, and `voice_performance` are not usable at this stage.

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
- Repeat `voice_recognition` a few more times to confirm stability.
- Repeat `default` to compare whether it is as stable or better.
- If both stay above the floor, use the steadier one for the later cancellation path.

## What To Change
- Keep the marker gate and non-remount meter path.
- Keep the experiment surface small until one source is proven.
- Only move back to cancellation scoring after the LG source choice is stable.

## What Not To Spend Time On
- Further five-source ranking on the LG before one source is clean.
- More cancellation tuning on data that may still be stale or silent.
- Device comparisons until the LG source choice is stable.

## Evidence Links
- [2026-06-17_15-43_phone_pcm_lifecycle_harness_fix.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-17_15-43_phone_pcm_lifecycle_harness_fix.md)
- [2026-06-18_08-26_lg_pcm_reprep_setup_report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/lg_pcm_reprep/20260618-082656_phone_testbed_setup/setup_report.json)
- [2026-06-18_08-27_lg_pcm_voice_communication_smoke_report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/lg_pcm_voice_communication_smoke/20260618T082730Z/report.json)
- [2026-06-18_08-28_lg_pcm_full_smoke_report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/lg_pcm_full_smoke/20260618T082809Z/report.json)
- [2026-06-18_08-28_lg_pcm_voice_recognition_repeat_report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/lg_pcm_voice_recognition_repeat/20260618T082857Z/report.json)
- [2026-06-17_14-48_pixel10_pcm_mic_source_probe.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-17_14-48_pixel10_pcm_mic_source_probe.md)
- [2026-06-11_11-39_release_apk_pcm_mic_source_probe.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-11_11-39_release_apk_pcm_mic_source_probe.md)
- [2026-06-09_19-45_phone_audio_stream_no_source_switch.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-09_19-45_phone_audio_stream_no_source_switch.md)

## Notes
- The current blocker has shifted from device connectivity to source choice and repeatability.
- `voice_recognition` is the strongest current candidate.
