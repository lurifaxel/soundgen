# Finding: expo-audio useAudioStream does not support audioSource on Android

## Status
- `concluded` (root cause identified)
- Discovered: 2026-06-09 19:45 UTC
- Last updated: 2026-06-09 19:45 UTC

## Purpose
Record the root cause of the "recorder stuck on last source" symptom and the OOM suspicion, so the next session does not have to rediscover it.

## The Finding
On this version of `expo-audio`, `useAudioStream` (the hook the phone app uses for live PCM capture) does not accept an `audioSource` option. The hook signature is:

```ts
export type AudioStreamOptions = {
  sampleRate?: number;
  channels?: number;
  encoding?: AudioStreamEncoding; // 'float32' | 'int16'
  onBuffer?: (buffer: AudioStreamBuffer) => void;
};
```

There is no `audioSource` field. The `audioSource: micConfig?.audio_source` line in `mobile/phone-noise-source/App.js` line 361 is silently ignored. At the native layer, `AudioStream.kt` line 142 hardcodes `MediaRecorder.AudioSource.MIC` when constructing the `AudioRecord`. There is no setter on the `AudioStream` class to change it later.

The `audioSource` option is only supported on `useAudioRecorder` (the file-recording hook), via `RecordingOptions.audioSource`. The phone app does not use that hook for the live meter.

## What This Means
- Every `enable_mic_meter` with a different `mic_config.audio_source` since the start of the matrix work has been recording audio on the same source (`MediaRecorder.AudioSource.MIC`). The `active_mic_config` field in the heartbeat is React state, not the real recorder source. The `MicRecorderHost` remount on `key` change is real, but the underlying recorder does not switch source on remount because the source was never configurable to begin with.
- The 5x3x2 matrix that ran on 2026-06-09 19:08 produced numbers that all came from the same Android source. The ranking in `summary.json` is meaningless. The cells that scored "+15 dB" and "-32 dB" at the same frequency on different "sources" were just different ambient conditions and time samples.
- The "recorder gets stuck on `unprocessed` after 2-3 source changes" was a misdiagnosis. The recorder was always on `MIC`. The reported `active_mic_config` was just React publishing the last commanded source into the warmup status, and that field stopped updating on the third remount because the remount effect was failing somewhere downstream (likely a permission or `setAudioModeAsync` race).
- The 135 MB native heap and the suspicion of OOM crashes is consistent with `AudioRecord` instances being torn down and recreated on each remount, with native buffers not being fully released. Each remount allocates a new `AudioRecord` (~1-2 MB per instance for 48kHz mono int16) and may also leak `setAudioModeAsync` state. After 30 cells in a matrix, the cumulative native memory adds up.

## What Needs To Change Before The Next Matrix
Either of:

1. **Use `useAudioRecorder` instead of `useAudioStream`** for the matrix run. `useAudioRecorder` supports `audioSource: 'default' | 'unprocessed' | 'voice_recognition' | 'voice_communication' | 'voice_performance'`. The trade-off is that we get file-based recording instead of live PCM, and we lose the per-buffer `onBuffer` callback. The matrix script can request a recording, wait for it to be ready, fetch the file via `expo-file-system`, and score it offline. This is the cleanest path and matches what the rest of the project does for raw captures.
2. **Drop the live-meter mic-source exploration entirely** and treat the Android `MediaRecorder.AudioSource` as fixed at `MIC` for our purposes. Then the matrix question is "is the current setup good enough?" not "which of the 5 sources is best?". This is the honest answer for this version of expo-audio.

Path 1 is the right one if we want the original question answered. Path 2 is the right one if we want to move on and stop burning time on a question that the tooling cannot answer.

## Evidence
- `mobile/phone-noise-source/node_modules/expo-audio/build/AudioStream.js` line 6-30: `useAudioStream` reads only `sampleRate, channels, encoding, onBuffer` from options.
- `mobile/phone-noise-source/node_modules/expo-audio/build/AudioStream.types.d.ts` lines 4-31: `AudioStreamOptions` has no `audioSource` field.
- `mobile/phone-noise-source/node_modules/expo-audio/build/Audio.types.d.ts` lines 494-510: `audioSource` is on `RecordingOptions` (file recording), not on `AudioStreamOptions`.
- `mobile/phone-noise-source/node_modules/expo-audio/android/src/main/java/expo/modules/audio/AudioStream.kt` line 142: `AudioRecord(MediaRecorder.AudioSource.MIC, ...)` is hardcoded.
- `mobile/phone-noise-source/App.js` line 361: the app passes `audioSource: micConfig?.audio_source || "default"` to `useAudioStream`, which is silently dropped.

## Conclusion
The "is `default` the best mic source for this room?" question cannot be answered with the current `useAudioStream`-based harness because the underlying Android recorder does not honour the `audioSource` option on this version of expo-audio. The matrix ran on the same source for all cells. The recorded data is valid for the source it was on (which was always `MIC` / system default), but it cannot produce a per-source ranking.

The OOM suspicion is real but secondary. It is caused by `AudioRecord` instances being torn down and re-created on each remount, with native resources not always fully released. A short run of 15 remounts in the stress test left the app at 314 MB PSS. A 30-cell matrix leaves it higher.

## Next Step
Discuss with the user whether to (a) port the phone app to `useAudioRecorder` so the source question can actually be answered, or (b) drop the source-exploration thread and move to other questions about the room and placement. Do not run another matrix under the current setup; it would just produce another meaningless ranking.
