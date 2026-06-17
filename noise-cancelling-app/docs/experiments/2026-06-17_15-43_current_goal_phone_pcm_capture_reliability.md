# Current Goal: Phone PCM capture reliability

## Previous Goal
- The previous active goal was the Pixel PCM harness fix.
- Outcome: `incomplete`
- Status: Pixel setup worked, but PCM capture returned silence or zero samples.

## Active Goal
1. Make phone PCM capture trustworthy and repeatable.
2. Prove the running app matches the patched code.
3. Keep the mic meter mounted across raw-capture changes.
4. Use `setAudioSource()` for source changes.
5. Record clear per-source smoke results.

## Current Success Criterion
- The heartbeat reports the exact app marker for the running build.
- The heartbeat reports the expected JS marker.
- The heartbeat reports the expected native PCM marker.
- The mic meter stays mounted across raw-capture changes.
- Source changes use `setAudioSource()` without remounting the panel.
- `voice_communication` uploads a WAV with nonzero samples.
- Uploaded WAV RMS is above the configured silence floor.
- The five-source smoke records clear pass or fail for every source.
- The note records phone model, commit, marker, APK type, command, artifacts, and outcome.

## Abort Criterion
- The phone cannot report a fresh heartbeat.
- The app marker cannot prove the patched code is loaded.
- Android denies or silences `RECORD_AUDIO`.
- A single-source smoke still returns zeros after the lifecycle fix and clean reinstall.
- The same source is inconsistent across three clean runs without useful logs.
- The fix needs a native audio redesign beyond the current PCM module.
- Hardware is unavailable or too unstable for a repeatable run.
