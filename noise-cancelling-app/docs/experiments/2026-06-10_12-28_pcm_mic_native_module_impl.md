# Implementation: native Android PCM mic source module (ADR 0001)

## Status
- `in_progress`
- Started: 2026-06-10 12:28 UTC
- ADR: `docs/adrs/0001-android-mic-source-native-module.md`

## Purpose
Land ADR 0001: a thin Kotlin `expo-module` that owns an `AudioRecord` with a configurable `MediaRecorder.AudioSource`, exposes PCM buffers to JS via the same event shape `useAudioStream` already uses, and replace `useAudioStream` in `MicRecorderHost` with it. This is the structural fix for the "all matrix cells used the same source" finding and for the OOM-on-remount suspicion.

## Plan
1. New standalone local Expo module at `mobile/phone-noise-source/modules/expo-pcm-mic-source/` with its own `expo-module.config.json`, `package.json`, `android/` (Kotlin), and JS entry. The Kotlin class extends `SharedObject` and uses `AudioRecord` directly with the requested `MediaRecorder.AudioSource` value.
2. JS surface: a `usePcmMicStream({sampleRate, channels, encoding, audioSource, onBuffer})` hook that mirrors `useAudioStream` (`{stream, isStreaming}`) so `MicRecorderHost` changes are local. The `audioSource` option is honored end to end.
3. In-place source reconfiguration: when `audioSource` changes, the hook calls a `setAudioSource` method on the same `AudioRecord` instance (stop, reconfigure, start) instead of recreating the shared object. This is the OOM fix the ADR calls out.
4. Wire it into `App.js`: drop the `useAudioStream` import, swap `MicRecorderHost` to the new hook, drop the `key={audioSource}` remount on `MicRecorderHost`. `setAudioModeAsync` and `requestRecordingPermissionsAsync` are unchanged.
5. Verify: repo test suite `./.venv/bin/python -m pytest tests/`. Dev-client rebuild + 1x5x1 LG H870 smoke test is the operational confirmation; that needs the phone on the desk, which I cannot run from this session.

## Recorder-port removal (ADR consequence)
The ADR's "Bad" consequence says: "the recorder port's offline scorer is no longer needed and should be removed". I grepped the active code: there is no `useAudioRecorder` import, no `ffmpeg` decode, no `m4a` offline scorer in the phone app or the server today. The recorder port was either never added or was already pulled. Nothing to remove on that front; the ADR consequence is already satisfied.

## iOS twin (ADR consequence)
Out of scope per ADR. iOS `useAudioStream` is not on the critical path for this experiment.

## Confirmation checklist (per ADR)
- [ ] `./.venv/bin/python -m pytest tests/` passes
- [ ] Dev-client rebuild succeeds (`npx expo run:android` or `npm run android` against the LG H870)
- [ ] 1x5x1 smoke test: five sources produce five distinct files; `MediaRecorder.AudioSource` on the WAV matches the requested source; `default` vs `voice_communication` decodes show the expected AGC/NS spectral signature difference
- [ ] Existing 5x3x2 matrix run on the live device still works and `active_mic_config.audio_source` matches the per-cell WAV's measured source
- [ ] Live-controller path (predictive SPSA, speaker probe, quiet-spot learning) still works on `default`

## Out of scope
- AGC/NS/AEC per-source toggles (future work; the module can be extended).
- iOS twin.

## Update 2026-06-10
- Landed the module at `mobile/phone-noise-source/modules/expo-pcm-mic-source/`.
  - `package.json`, `expo-module.config.json`, `android/src/main/AndroidManifest.xml`.
  - `android/src/main/java/expo/modules/pcm_mic_source/PcmMicSource.kt`: `SharedObject` wrapping a single `AudioRecord`, with `setAudioSource` doing stop + reconfigure + start in place.
  - `android/src/main/java/expo/modules/pcm_mic_source/PcmMicSourceModule.kt`: `ModuleDefinition` exposing the `PcmMicSource` shared object plus start/stop/setAudioSource.
  - `src/index.js`: `usePcmMicStream` hook mirroring `useAudioStream`'s surface.
- App wired: `App.js` imports `usePcmMicStream`, `MicRecorderHost` uses it, `key={audioSource}` removed, new effect re-runs `setAudioSource` on the same instance when the source changes.
- `package.json` adds the local `file:./modules/expo-pcm-mic-source` dep; `npm install` symlinked it into `node_modules`.
- `./.venv/bin/python -m pytest tests/` -> 193 passed, 1 skipped. The one server-side SSE test that flaked on the first run is pre-existing (it passes in isolation and on rerun) and unrelated to this change.
- `node --check` clean for both `App.js` and `modules/expo-pcm-mic-source/src/index.js`.

## Open (requires the phone + dev-client rebuild)
- `npx expo run:android` (or `npm run android`) against the LG H870 to rebuild the dev client.
- 1x5x1 smoke test per ADR confirmation checklist.
