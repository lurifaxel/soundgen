# Current Goal: Phone Mic Mode Explorer

## Snapshot
- Status: `active`
- Last updated: `2026-06-09 19:45 UTC`
- Scope: decide whether to (a) port the phone app to `useAudioRecorder` so the source-ranking question can be answered, or (b) close the source-exploration thread and move on to room / placement / volume questions.

## Current Goal
Get a decision from the user on which path to take, then act on it. Do not run another matrix under the current `useAudioStream` setup.

## Previous Goal
Diagnose and fix the recorder-stuck bug in `MicRecorderHost`, then re-run the 5x3x2 matrix to produce a defensible per-source ranking.

## Previous Goal Status
`aborted`

The investigation showed the recorder was never actually switching sources. `useAudioStream` on this version of `expo-audio` does not accept an `audioSource` option, and the native `AudioStream.kt` hardcodes `MediaRecorder.AudioSource.MIC`. The "recorder stuck" symptom was a downstream effect of an unrelated remount bug, not a source-switch bug. The matrix numbers we have all came from the same source and cannot rank sources. See [2026-06-09_19-45_phone_audio_stream_no_source_switch.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-09_19-45_phone_audio_stream_no_source_switch.md).

## Notes
- The OOM suspicion is real: each `MicRecorderHost` remount tears down and recreates an `AudioRecord`. The 314 MB PSS after 15 remounts is consistent with native buffers not being fully released.
- The push harness (SSE, `--skip-prep`, broadband `band_levels` fix, monotonic deadlines) is correct and is needed regardless of which path is taken.
- The matrix report JSONs from 2026-06-09 should not be cited as per-source evidence. They are valid for the one source the recorder was actually on, but not as a source ranking.
