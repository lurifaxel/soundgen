---
status: accepted
date: 2026-06-10
---

# Use a thin native Android `AudioRecord` module to expose configurable `MediaRecorder.AudioSource` to the phone app

## Context and Problem Statement

The phone app needs to capture mic audio on a configurable Android `MediaRecorder.AudioSource` so the noise-cancelling work can (a) rank the supported sources honestly and (b) drive a live controller from the same PCM stream. On the current version of `expo-audio` (~56.0.10), `useAudioStream` ignores the `audioSource` option and the native `AudioStream.kt:142` hardcodes `MediaRecorder.AudioSource.MIC`, so every "source switch" since the start of the matrix work has been the same source. `useAudioRecorder`'s `RecordingOptions.android.audioSource` is the only field on this version that actually changes the source, but `MediaRecorder` produces a compressed file with no live PCM tap, so it can rank sources but cannot steer a controller. How do we get a live, configurable-source PCM path with the smallest change that we own?

## Decision Drivers

* Must be live: PCM samples must be available per-buffer so the existing FFT, `low_frequency_estimate`, predictive controller, and the UI meter all share one data path.
* Must actually switch the Android `MediaRecorder.AudioSource` (status quo does not).
* Must work on the LG H870 (Android 8, API 26).
* Must keep the existing 48 kHz / mono / int16 PCM contract that the server expects, so the `phone_raw_audio` upload path stays unchanged.
* Must stay inside this repo. We do not want to block on an upstream `expo-audio` PR or own a long-lived fork.
* Should be small enough to land in a focused day, including a dev-client rebuild and a 1-source smoke test.
* Should not regress the OOM behaviour the current `useAudioStream` path already shows on repeated remounts.

## Considered Options

* Status quo: keep `useAudioStream` and accept that the source cannot be changed.
* Recorder port: add `useAudioRecorder` alongside the live meter, decode the m4a with `ffmpeg` on the server, score offline.
* Fork / patch `expo-audio` upstream: add `audioSource` to `AudioStreamOptions` and the `AudioStream` constructor, swap `MediaRecorder.AudioSource.MIC` for the requested value, rebuild the dev client.
* Thin native module in the phone app: write a small Kotlin `expo-module` that owns an `AudioRecord` with a configurable `MediaRecorder.AudioSource`, exposes PCM buffers to JS via the same event shape `useAudioStream` already uses, and replace `useAudioStream` in `MicRecorderHost` with it.

## Decision Outcome

Chosen option: "Thin native module in the phone app", because it is the only option that satisfies all three of the must-haves (live, configurable source, owned by this repo) and the must-be-small enough driver, without taking on an upstream dependency. The recorder port satisfies the ranking question but not the live one, so it would leave the live controller blocked. The fork satisfies live and source-switch but blocks on an external release. Status quo answers none of the questions.

### Consequences

* Good, because the same PCM path serves the ranking run, the FFT, the `low_frequency_estimate` UI, the predictive controller, and the raw-capture upload, so there is one data path to reason about.
* Good, because we own the module. A future AGC/NS/AEC toggle, sample-rate negotiation, or per-source pre-processing can land without an upstream round-trip.
* Good, because it removes the OOM-causing remount of `MicRecorderHost` on source change. The new module can take a new source on the same `AudioRecord` (stop, reconfigure, start) without recreating the instance, which is the change the 314 MB PSS observation was hinting at.
* Good, because the dev-client rebuild is bounded. The Kotlin module sits inside the existing Expo dev client; we do not have to wait on a published `expo-audio` release.
* Bad, because we now own an Android-specific module. iOS is unaffected and the module will need an iOS twin (or a `#ifdef`) if we ever target iOS for the same work.
* Bad, because we are on the `expo-modules` lifecycle: a future Expo SDK bump could require a small module-side migration. This is a known cost of every in-repo native module, not a new one.
* Bad, because the recorder port's offline scorer is no longer needed and should be removed to avoid two capture paths drifting apart.

### Confirmation

* A 1x5x1 smoke test on the LG H870 with the five supported sources (`default`, `unprocessed`, `voice_recognition`, `voice_communication`, `voice_performance`) must produce five distinct files whose on-disk `MediaRecorder.AudioSource` matches the requested source. The cross-check is: take two captures from sources that the OS treats differently (e.g. `default` vs `voice_communication`), decode both, and confirm the spectral signature differs in the expected way (AGC, NS).
* The existing test suite (`./.venv/bin/python -m pytest tests/`) must still pass.
* The 5x3x2 matrix run on the live device must produce a ranking in `summary.json` whose per-cell `active_mic_config.audio_source` matches the per-cell WAV's measured source. A passing run here is the operational confirmation.
* The live-controller path (predictive SPSA, the speaker probe, the quiet-spot learning trial) must continue to work on `default` while the new module is rolled out, so a regression in the existing data path is caught early.

## Pros and Cons of the Options

### Status quo: keep `useAudioStream`

* Good, because it is zero new code and the live meter keeps working.
* Good, because every existing test and every existing run keeps working unchanged.
* Neutral, because the matrix we already ran is reproducible.
* Bad, because the `audioSource` field is silently dropped, so the source-ranking question is unanswerable.
* Bad, because the OOM-on-remount pattern stays.
* Bad, because the predictive controller can never use a non-default source, which caps the SNR we can cancel.

### Recorder port: add `useAudioRecorder`, decode m4a server-side

* Good, because it is the smallest change that produces a real per-source ranking, and it does not require a dev-client rebuild.
* Good, because `ffmpeg` is already on the Mac and the existing `record_raw_audio_capture` server endpoint already takes float samples.
* Good, because the existing live `useAudioStream` meter is untouched, so warmup and UI behaviour stay the same.
* Neutral, because the recorder and the live meter can coexist on Android (one uses `MediaRecorder`, the other `AudioRecord`), so the port is additive.
* Bad, because the recorder produces a compressed file with no live PCM tap, so the data only exists after `recorder.stop()`. This rules out live controller use.
* Bad, because every captured file has to be decoded before scoring, which adds a per-cell `ffmpeg` step to the matrix. Cheap but real.
* Bad, because it is a one-way door to a batch-only path. If we later want a live controller we still need a native module, so the recorder port is then throwaway work.

### Fork / patch `expo-audio` upstream

* Good, because it is a one-line change in `AudioStream.kt:142` and a small type change, and it benefits every other `expo-audio` user with the same need.
* Good, because the existing `useAudioStream` consumer code in `MicRecorderHost` does not change at all.
* Neutral, because the dev-client rebuild is a one-off cost we already pay.
* Bad, because the change is gated on a published `expo-audio` release (or a long-lived fork we maintain). Today we cannot ship the fix.
* Bad, because the same OOM-on-remount pattern stays, since the underlying `AudioRecord` lifecycle in `AudioStream.kt` is unchanged.
* Bad, because the project's relationship to `expo-audio` becomes "we ship a fork", which is the worst kind of dependency to own.

### Thin native module in the phone app

* Good, because it gives us a live, configurable-source PCM path that we own outright.
* Good, because the JS-side consumer (`MicRecorderHost`) can keep the same `onBuffer(buffer)` shape, so the FFT, the `low_frequency_estimate`, the predictive controller, the UI, and the raw-capture upload all keep working with minimal changes.
* Good, because we control the `AudioRecord` lifecycle. Stop, reconfigure, start on the same instance when the source changes, instead of remounting `MicRecorderHost`. This is the structural fix for the OOM observation.
* Good, because it is small. One Kotlin class, one JS wrapper, one replacement in `MicRecorderHost`. Dev-client rebuild is bounded.
* Neutral, because the module is Android-only today. iOS would need a twin (or a `#ifdef`) if the project ever targets iOS for the same work, but the iOS `useAudioStream` path is not on the critical path for this experiment.
* Bad, because we now own a native module, with all the lifecycle and SDK-bump costs that implies.
* Bad, because the recorder port's offline scorer is dead code once this lands and should be removed to keep one capture path.

## More Information

* Evidence for the `useAudioStream` limitation: `mobile/phone-noise-source/node_modules/expo-audio/build/AudioStream.js`, `AudioStream.types.d.ts`, `Audio.types.d.ts:494-510` and `:597`, and `mobile/phone-noise-source/node_modules/expo-audio/android/src/main/java/expo/modules/audio/AudioStream.kt:142`.
* Prior notes: `docs/experiments/2026-06-09_19-45_phone_audio_stream_no_source_switch.md`, `docs/experiments/2026-06-09_19-45_current_understanding_phone_mic_mode_explorer.md`, `docs/experiments/2026-06-09_19-45_current_goal_phone_mic_mode_explorer.md`.
* The OOM observation (314 MB PSS after 15 remounts) is in the same prior notes and is the second-order reason to prefer the thin native module over the recorder port: the recorder port would still remount on source change, the native module can reconfigure the same `AudioRecord` in place.
* The recorder port remains a useful intermediate step if the live native module takes longer than expected to land, but it should be removed once the live module is operational to keep one capture path.
