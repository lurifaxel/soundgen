# Current Understanding: Phone Mic Mode Explorer

## Snapshot
- Status: `active`
- Last updated: `2026-06-09 19:45 UTC`
- Scope: what the mic mode explorer has established about Android mic-source selection, app readiness, tone scoring, the push-based harness, and the limitation of `useAudioStream` on this version of `expo-audio`.

## What We Know
- The mic mode explorer can preserve `mic_config.audio_source` through the server path.
- The explorer tone probe uses the exact requested tone frequency.
- The probe defaults to `MacBook Pro Speakers` for tone generation.
- The prep path waits for `screen=phone-noise-source`, `connection_state=connected`, `audio_primed=true`, and mic-meter readiness.
- The tone phase waits for the requested mic source before scoring.
- SSE push now drives the harness in both directions. The phone app's `EventSource` against `/api/state-stream` updates `currentState` in roughly 1 second. The Mac explorer's `_iter_state_snapshots` consumes the same stream with a polling fallback.
- The server increments its revision on phone heartbeats as well as on command changes, so every phone status update produces an SSE push.
- `_band_levels_in_range` reads `raw_low_frequency_telemetry` for broadband scoring, so the broadband path is wired correctly.
- A hand-paced 5-source switch (and a 15-switch back-to-back stress test) both confirm via SSE in 2-3 seconds per switch.

## What Is No Longer True
- **The phone can hot-swap Android `MediaRecorder.AudioSource` at runtime via the live PCM meter.** It cannot. On this version of `expo-audio`, `useAudioStream` does not accept an `audioSource` option. The `audioSource` field is only on `useAudioRecorder`'s `RecordingOptions`. The native `AudioStream.kt` hardcodes `MediaRecorder.AudioSource.MIC` when constructing the `AudioRecord`. The `audioSource: micConfig?.audio_source` we pass into the hook is silently ignored.
- The previous "recorder stuck on last source" diagnosis was wrong. The recorder was never switching; the `active_mic_config` we were publishing was just React state, not the real recorder source. The 5x3x2 matrix numbers from 2026-06-09 19:08 all came from the same source and cannot produce a per-source ranking.

## What Seems Non-Viable
- Scoring a mic source before the requested source is confirmed.
- Treating a stale heartbeat as proof that the app is ready.
- Running the 5x3x2 matrix with `useAudioStream` and expecting per-source data; the source is fixed at the OS default regardless of what we request.
- Patching a ranking from the data we have; every cell was the same source.

## What Still Looks Plausible
- `default` remains the safest current choice for tone pickup in this room, on the only source we can actually exercise.
- Tone-delta ranking is more informative than ambient RMS alone, but only once the recorder can actually change source.
- The OOM suspicion is real. Each `MicRecorderHost` remount tears down and recreates an `AudioRecord`, and the native buffers are not always fully released. After 15 remounts the app is at 314 MB PSS on a phone with 1.45 GB available memory.

## Current Constraint
The phone's live PCM meter (`useAudioStream`) cannot be told which `MediaRecorder.AudioSource` to use on this version of `expo-audio`. The whole mic-source comparison thread cannot be answered with the current phone-side code path. There are two ways forward:

1. Port the phone app from `useAudioStream` to `useAudioRecorder` for the matrix. The file-recording API supports `audioSource` properly. The matrix script would need to fetch the recorded file via `expo-file-system` and score it offline instead of using the live meter. This is the right path if we want the source-ranking question answered.
2. Drop the source-exploration thread entirely. Treat the Android `MediaRecorder.AudioSource` as fixed at the OS default for our purposes. The matrix question becomes "is the current setup good enough?" instead of "which of the 5 sources is best?".

## Algorithm Overview
- The explorer prepares the phone, enables the mic meter, waits for app readiness, "confirms" the requested audio source (in practice this is just checking the React-side `active_mic_config`, not the real recorder source), then scores ambient and tone windows.
- The push harness is: phone heartbeats -> server `_notify_subscribers` -> SSE stream -> Mac iterator yields -> waiter returns. The polling fallback is the original `fetch_json(/api/phone-heartbeat)` loop.

## Domain Terms
- `audio_primed`: the phone app has prepared its audio session.
- `mic_config.audio_source`: the Android mic source requested by the explorer. With `useAudioStream` this is only metadata, not a real source selection.
- `tone delta`: the tone magnitude difference between ambient and tone windows.
- `MicRecorderHost`: the inner React component that owns `useAudioStream` + the start/stop effect, keyed by `micConfig.audio_source` so a source change forces a remount.

## Most Useful Next Experiments
- Pick a path: port to `useAudioRecorder` to get real per-source data, or close the source-exploration thread and move on.
- If porting: replace `useAudioStream` with `useAudioRecorder` in `MicRecorderHost`, keep the `key={audio_source}` remount, expose a way to retrieve the recorded file URI, and have the explorer fetch and score the file offline.
- If closing: leave the source as the OS default and focus on room / placement / volume questions.

## What To Change
- Do not run another matrix under the current `useAudioStream` setup.
- Keep the SSE push path, the `--skip-prep` flag, the broadband `band_levels` fix, and the `time.monotonic()` deadlines; they are correct and will be needed regardless of the path forward.
- Keep the recorder-stuck debugging out of the queue; the wedge was a symptom, not the cause.

## What Not To Spend Time On
- Ambient-only rankings without a tone source.
- Any more source-switch smoke tests under the current setup.
- Chasing `unprocessed` or `mic` as a universal improvement over `default`; with `useAudioStream` the answer is that they are not exercised.
- Another full matrix run until the recorder path is changed.

## Evidence Links
- [2026-06-09_19-45_phone_audio_stream_no_source_switch.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-09_19-45_phone_audio_stream_no_source_switch.md) (root cause)
- [2026-06-09_09-24_phone_mic_mode_matrix_sweep.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-09_09-24_phone_mic_mode_matrix_sweep.md) (matrix sweep timeline)
- [2026-06-09_08-01_current_goal_phone_mic_mode_explorer.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-09_08-01_current_goal_phone_mic_mode_explorer.md) (pre-SSE goal)
- [2026-06-08_20-51_phone_mic_mode_tone_probe.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-08_20-51_phone_mic_mode_tone_probe.md)

## Notes
- The 500ms polling was the cause of the original matrix lag; replacing it with SSE on both sides moved the latency to ~1 second end-to-end. The harness itself is solid; the recorder is the limitation.
- The OOM suspicion is real but is a downstream effect of the recorder remount, not an independent cause. The 314 MB PSS after 15 remounts is consistent with `AudioRecord` instances not being fully released on stop.
- The matrix numbers from 2026-06-09 19:08 are valid for the single source the recorder was actually on, but they cannot produce a per-source ranking. Do not use them.
