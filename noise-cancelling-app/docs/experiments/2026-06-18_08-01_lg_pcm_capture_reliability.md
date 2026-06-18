# Current Goal: LG PCM capture reliability

## Snapshot
- Status: `completed`
- Last updated: `2026-06-18 08:31 UTC`
- Scope: make LG H870 PCM capture trustworthy and repeatable so later cancellation work rests on real, non-silent audio.

## Previous Goal
- The previous active goal was the Pixel PCM harness fix.
- Outcome: `blocked`
- Status: Pixel setup passed, but PCM capture still returned silence or zero samples.

## Active Goal
1. LG H870 PCM capture is trustworthy and repeatable.
2. The running app matches the patched JS and native markers.
3. The mic meter stays mounted across raw-capture changes.
4. At least one LG source is repeatable above the silence floor.
5. The LG capture path is now suitable for later cancellation work.

## Current Success Criterion
- The heartbeat reports the exact app marker for the running build.
- The heartbeat reports the expected JS marker.
- The heartbeat reports the expected native PCM marker.
- The LG uploads at least one WAV with nonzero samples and RMS above the floor.
- One source repeats cleanly across multiple runs with RMS above the floor.
- The repeatable source is recorded with its exact command, artifacts, and outcome.
- The note records phone model, commit, marker, APK type, command, artifacts, and outcome.

## Abort Criterion
- The LG cannot report a fresh heartbeat.
- The app marker cannot prove the patched code is loaded.
- Android denies or silences `RECORD_AUDIO`.
- A clean reinstall plus the lifecycle fix produces only silent WAVs.
- The same source stays inconsistent across three clean runs without useful logs.
- The fix would require a native audio redesign beyond the current PCM module.
- Hardware is unavailable or too unstable for a repeatable run.
