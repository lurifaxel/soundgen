# Current Goal: LG PCM capture reliability

## Snapshot
- Status: `blocked`
- Last updated: `2026-06-18 08:20 UTC`
- Scope: make LG H870 PCM capture trustworthy and repeatable so later cancellation work rests on real, non-silent audio.

## Previous Goal
- The previous active goal was the Pixel PCM harness fix.
- Outcome: `blocked`
- Status: Pixel setup passed, but PCM capture still returned silence or zero samples.

## Active Goal
1. Make LG H870 PCM capture trustworthy and repeatable.
2. Prove the running app matches the patched JS and native markers.
3. Keep the mic meter mounted across raw-capture changes.
4. Re-run the LG single-source smoke before widening scope.
5. Only return to source comparison after one source is clearly usable.

## Current Success Criterion
- The heartbeat reports the exact app marker for the running build.
- The heartbeat reports the expected JS marker.
- The heartbeat reports the expected native PCM marker.
- The LG uploads at least one WAV with nonzero samples and RMS above the floor.
- The single-source smoke repeats cleanly across multiple runs.
- The note records phone model, commit, marker, APK type, command, artifacts, and outcome.

## Abort Criterion
- The LG cannot report a fresh heartbeat.
- The app marker cannot prove the patched code is loaded.
- Android denies or silences `RECORD_AUDIO`.
- A clean reinstall plus the lifecycle fix still produces zeros or silent WAVs.
- The same source stays inconsistent across three clean runs without useful logs.
- The fix would require a native audio redesign beyond the current PCM module.
- Hardware is unavailable or too unstable for a repeatable run.
- The LG is not visible to `adb` after restart or reconnect attempts.
